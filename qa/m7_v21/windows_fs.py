"""Real Windows filesystem capability probes on a QA-owned temporary root.

These probes demonstrate what the local OS and volume can do. They never touch
an installation state root, an installation key, a device, or system policy.
"""

from __future__ import annotations

import ctypes
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from ctypes import wintypes
from pathlib import Path
from typing import Callable

REPO_ROOT = Path(__file__).resolve().parents[2]
GENERIC_READ = 0x80000000
GENERIC_WRITE = 0x40000000
FILE_SHARE_READ = 0x00000001
FILE_SHARE_WRITE = 0x00000002
FILE_SHARE_DELETE = 0x00000004
OPEN_EXISTING = 3
FILE_FLAG_OPEN_REPARSE_POINT = 0x00200000
FILE_FLAG_BACKUP_SEMANTICS = 0x02000000
INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value


def _kernel32():
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateFileW.argtypes = [
        wintypes.LPCWSTR,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.LPVOID,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.HANDLE,
    ]
    kernel.CreateFileW.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.CloseHandle.restype = wintypes.BOOL
    return kernel


def _current_sid() -> str | None:
    try:
        completed = subprocess.run(
            ["whoami", "/user", "/fo", "csv", "/nh"],
            capture_output=True,
            timeout=10,
            check=False,
        )
    except OSError:
        return None
    text = completed.stdout.decode("utf-8", errors="replace")
    match = re.search(r"S-1-\d+(?:-\d+)+", text)
    return match.group(0) if match else None


def _acl_sddl(path: Path) -> str | None:
    env = os.environ.copy()
    env["QA_ACL_TARGET"] = str(path)
    command = "(Get-Acl -LiteralPath $env:QA_ACL_TARGET).Sddl"
    for executable in ("pwsh", "powershell"):
        try:
            completed = subprocess.run(
                [executable, "-NoProfile", "-NonInteractive", "-Command", command],
                capture_output=True,
                timeout=15,
                env=env,
                check=False,
            )
        except OSError:
            continue
        if completed.returncode != 0:
            continue
        lines = [line.strip() for line in completed.stdout.decode("utf-8", errors="replace").splitlines() if line.strip()]
        if lines and lines[-1].startswith("O:"):
            return lines[-1]
    return None


def _tighten_acl(path: Path, sid: str) -> bool:
    rights = "F" if path.is_file() else "(OI)(CI)F"
    commands = (
        ["icacls", str(path), "/inheritance:r", "/grant:r", f"*{sid}:{rights}", "/Q"],
        ["icacls", str(path), "/setowner", f"*{sid}", "/Q"],
    )
    try:
        for command in commands:
            completed = subprocess.run(command, capture_output=True, timeout=15, check=False)
            if completed.returncode != 0:
                return False
    except OSError:
        return False
    return True


def _acl_is_current_user_only(path: Path, sid: str) -> dict[str, object]:
    sddl = _acl_sddl(path)
    if not sddl:
        return {"ok": False, "sddl_readable": False, "protected": False, "owner_matches": False, "allow_only_current_user": False}
    dacl_at = sddl.find("D:")
    protected = sddl.find("D:P") >= 0
    owner_match = re.search(r"O:(.*?)G:", sddl)
    owner = owner_match.group(1) if owner_match else ""
    owner_matches = owner in {sid, "OW"}
    aces: list[tuple[str, ...]] = []
    if dacl_at >= 0:
        tail = sddl[dacl_at + 2 :]
        for match in re.finditer(r"\(([^()]*)\)", tail):
            aces.append(tuple(match.group(1).split(";")))
    allow_principals = [ace[-1] for ace in aces if ace and ace[0] == "A"]
    non_allow = [ace for ace in aces if ace and ace[0] != "A"]
    ok = owner_matches and allow_principals == [sid] and not non_allow
    return {
        "ok": ok,
        "sddl_readable": True,
        "protected": protected,
        "owner_matches": owner_matches,
        "allow_only_current_user": allow_principals == [sid] and not non_allow,
    }


def _fsync_directory(path: Path) -> tuple[bool, str]:
    kernel = _kernel32()
    handle = kernel.CreateFileW(
        str(path),
        GENERIC_READ | GENERIC_WRITE,
        FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
        None,
        OPEN_EXISTING,
        FILE_FLAG_BACKUP_SEMANTICS,
        None,
    )
    if handle == INVALID_HANDLE_VALUE:
        return False, f"CREATE_FILE_ERROR_{ctypes.get_last_error()}"
    try:
        kernel.FlushFileBuffers.argtypes = [wintypes.HANDLE]
        kernel.FlushFileBuffers.restype = wintypes.BOOL
        if not kernel.FlushFileBuffers(handle):
            return False, f"FLUSH_BUFFERS_ERROR_{ctypes.get_last_error()}"
        return True, "OK"
    finally:
        kernel.CloseHandle(handle)


class _StreamData(ctypes.Structure):
    _fields_ = [("StreamSize", ctypes.c_longlong), ("cStreamName", wintypes.WCHAR * 296)]


def _alternate_stream_count(path: Path) -> tuple[int | None, str]:
    find_first = ctypes.WinDLL("kernel32", use_last_error=True).FindFirstStreamW
    find_next = ctypes.WinDLL("kernel32", use_last_error=True).FindNextStreamW
    find_close = ctypes.WinDLL("kernel32", use_last_error=True).FindClose
    find_first.argtypes = [wintypes.LPCWSTR, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD]
    find_first.restype = wintypes.HANDLE
    find_next.argtypes = [wintypes.HANDLE, wintypes.LPVOID]
    find_next.restype = wintypes.BOOL
    find_close.argtypes = [wintypes.HANDLE]
    find_close.restype = wintypes.BOOL
    data = _StreamData()
    handle = find_first(str(path), 0, ctypes.byref(data), 0)
    if handle == INVALID_HANDLE_VALUE:
        return None, f"FIND_STREAM_ERROR_{ctypes.get_last_error()}"
    names: list[str] = []
    try:
        while True:
            names.append(data.cStreamName)
            if not find_next(handle, ctypes.byref(data)):
                error = ctypes.get_last_error()
                if error not in {18, 38}:
                    return None, f"FIND_NEXT_ERROR_{error}"
                break
    finally:
        find_close(handle)
    return max(0, len(names) - 1), "OK"


def _probe_regular(root: Path) -> tuple[str, str]:
    try:
        first = root / ".m7qa-first.tmp"
        final = root / "regular-final.bin"
        bytes_a = b"m7qa-synthetic-regular-file"
        descriptor = os.open(first, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o600)
        try:
            view = memoryview(bytes_a)
            while view:
                written = os.write(descriptor, view)
                if written <= 0:
                    return "FAIL", "SHORT_WRITE"
                view = view[written:]
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
        os.replace(first, final)
        if final.read_bytes() != bytes_a:
            return "FAIL", "READBACK_MISMATCH"
        return "PASS", "O_EXCL_WRITE_FSYNC_FILE_AND_OS_REPLACE"
    except OSError as exc:
        return "FAIL", f"OS_ERROR_{exc.winerror or exc.errno}"


def _probe_fsync_directory(root: Path) -> tuple[str, str]:
    ok, code = _fsync_directory(root)
    return ("PASS", "FLUSH_FILE_BUFFERS_DIRECTORY_HANDLE") if ok else ("BLOCKED", code)


def _probe_acl(root: Path) -> tuple[str, str]:
    sid = _current_sid()
    if not sid:
        return "BLOCKED", "CURRENT_USER_SID_UNAVAILABLE"
    acl_dir = root / "acl-dir"
    try:
        acl_dir.mkdir()
    except OSError as exc:
        return "FAIL", f"OS_ERROR_{exc.winerror or exc.errno}"
    if not _tighten_acl(acl_dir, sid):
        return "BLOCKED", "ICACLS_CURRENT_USER_GRANT_FAILED"
    child = acl_dir / "inherited.txt"
    try:
        child.write_bytes(b"synthetic-acl-child")
    except OSError as exc:
        return "FAIL", f"CHILD_WRITE_ERROR_{exc.winerror or exc.errno}"
    state = _acl_is_current_user_only(acl_dir, sid)
    child_state = _acl_is_current_user_only(child, sid)
    if state["ok"] and child_state["ok"]:
        return "PASS", "PROTECTED_CURRENT_USER_ONLY_ACL_AND_CHILD_INHERITANCE"
    if not state["sddl_readable"]:
        return "BLOCKED", "ACL_SDDL_READ_UNAVAILABLE"
    return "FAIL", "ACL_POSTURE_MISMATCH"


def _probe_readonly(root: Path) -> tuple[str, str]:
    target = root / "readonly.bin"
    target.write_bytes(b"readonly-probe")
    try:
        os.chmod(target, stat.S_IREAD)
        denied = False
        try:
            with target.open("wb") as handle:
                handle.write(b"must-not-write")
        except PermissionError as exc:
            denied = exc.winerror in {None, 5, 13}
        return ("PASS", "READONLY_WRITE_DENIED") if denied else ("FAIL", "READONLY_WRITE_NOT_DENIED")
    except OSError as exc:
        return "FAIL", f"OS_ERROR_{exc.winerror or exc.errno}"
    finally:
        try:
            os.chmod(target, stat.S_IREAD | stat.S_IWRITE)
        except OSError:
            pass


def _probe_hardlink(root: Path) -> tuple[str, str]:
    original = root / "hardlink-original.bin"
    alias = root / "hardlink-alias.bin"
    original.write_bytes(b"synthetic-hardlink")
    try:
        os.link(original, alias)
        same = os.stat(original).st_ino == os.stat(alias).st_ino
        count = os.stat(original).st_nlink
        alias.unlink()
        return ("PASS", "HARDLINK_IDENTITY_AND_LINK_COUNT_OBSERVED") if same and count >= 2 else ("FAIL", "HARDLINK_IDENTITY_MISMATCH")
    except OSError as exc:
        return "BLOCKED", f"HARDLINK_UNAVAILABLE_{exc.winerror or exc.errno}"


def _probe_symlink(root: Path) -> tuple[str, str, dict[str, object]]:
    target = root / "symlink-target.bin"
    link = root / "symlink-probe.bin"
    target.write_bytes(b"synthetic-symlink")
    try:
        os.symlink(target, link)
    except OSError as exc:
        return "BLOCKED", f"SYMLINK_PRIVILEGE_OR_POLICY_{exc.winerror or exc.errno}", {}
    try:
        state = os.lstat(link)
        reparse = bool(getattr(state, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)
        return ("PASS", "SYMLINK_CREATED_AND_REPARSE_OBSERVED", {"reparse": reparse, "is_symlink": link.is_symlink()}) if reparse and link.is_symlink() else ("FAIL", "SYMLINK_NOT_REPARSE", {})
    finally:
        try:
            link.unlink()
        except OSError:
            pass


def _probe_junction(root: Path) -> tuple[str, str, dict[str, object]]:
    target = root / "junction-target"
    link = root / "junction-probe"
    target.mkdir()
    try:
        completed = subprocess.run(
            ["cmd", "/d", "/c", "mklink", "/J", str(link), str(target)],
            capture_output=True,
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return "BLOCKED", "JUNCTION_CREATE_UNAVAILABLE", {}
    if completed.returncode != 0:
        return "BLOCKED", "JUNCTION_CREATE_COMMAND_FAILED", {}
    try:
        state = os.lstat(link)
        tag = int(getattr(state, "st_reparse_tag", 0))
        return ("PASS", "JUNCTION_CREATED_MOUNT_POINT_TAG_OBSERVED", {"reparse_tag": tag}) if tag == 0xA0000003 else ("FAIL", "JUNCTION_TAG_MISMATCH", {"reparse_tag": tag})
    finally:
        try:
            os.rmdir(link)
        except OSError:
            pass


def _probe_ads(root: Path) -> tuple[str, str, dict[str, object]]:
    target = root / "ads-base.bin"
    stream = str(target) + ":qa_m7_ads_probe"
    target.write_bytes(b"synthetic-ads-base")
    try:
        with open(stream, "wb") as handle:
            handle.write(b"synthetic-alternate-stream")
    except OSError as exc:
        return "BLOCKED", f"ADS_CREATE_UNAVAILABLE_{exc.winerror or exc.errno}", {}
    try:
        count, code = _alternate_stream_count(target)
        if count is None:
            return "FAIL", code, {}
        try:
            stream_bytes = Path(stream).read_bytes()
        except OSError:
            stream_bytes = b""
        ok = count >= 1 and stream_bytes == b"synthetic-alternate-stream"
        return ("PASS", "ADS_CREATED_ENUMERATED_AND_READ", {"alternate_stream_count": count}) if ok else ("FAIL", "ADS_ENUMERATION_MISMATCH", {"alternate_stream_count": count})
    finally:
        try:
            os.remove(stream)
        except OSError:
            pass


def _probe_share_lock(root: Path) -> tuple[str, str, dict[str, object]]:
    target = root / "share-lock.bin"
    ready = root / "share-lock.ready"
    target.write_bytes(b"synthetic-lock-target")
    try:
        child = subprocess.Popen(
            [sys.executable, "-m", "qa.m7_v21.exclusive_holder", str(target), str(ready)],
            cwd=REPO_ROOT,
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except OSError as exc:
        return "FAIL", f"CHILD_START_ERROR_{exc.winerror or exc.errno}", {}
    denied_winerror: int | None = None
    try:
        deadline = time.monotonic() + 8
        while not ready.exists() and time.monotonic() < deadline and child.poll() is None:
            time.sleep(0.02)
        if not ready.exists():
            return "FAIL", "CHILD_EXCLUSIVE_HANDLE_NOT_READY", {}
        kernel = _kernel32()
        handle = kernel.CreateFileW(
            str(target), GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
            None, OPEN_EXISTING, 0, None,
        )
        if handle == INVALID_HANDLE_VALUE:
            denied_winerror = ctypes.get_last_error()
        else:
            kernel.CloseHandle(handle)
        ok = denied_winerror == 32
        return ("PASS", "SECOND_PROCESS_SHARING_VIOLATION_32", {"winerror": 32}) if ok else ("FAIL", "SECOND_ACCESS_NOT_SHARING_VIOLATION", {"winerror": denied_winerror})
    finally:
        if child.stdin:
            try:
                child.stdin.write(b"x")
                child.stdin.flush()
                child.stdin.close()
            except OSError:
                pass
        try:
            child.wait(timeout=5)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait(timeout=5)


def _safe_cleanup(root: Path, parent: Path) -> bool:
    try:
        resolved_root = root.resolve()
        resolved_parent = parent.resolve()
        if not resolved_root.is_relative_to(resolved_parent) or resolved_root == resolved_parent:
            return False
        if resolved_root.name.startswith("m7qa-win-"):
            shutil.rmtree(resolved_root)
        return not resolved_root.exists()
    except OSError:
        return False


def probe_windows_capabilities(parent: Path) -> dict[str, object]:
    """Run small real filesystem probes beneath an explicitly supplied QA root."""
    parent = parent.resolve()
    parent.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix="m7qa-win-", dir=parent))
    checks: list[dict[str, object]] = []

    def add(name: str, outcome: tuple, requirement: str = "") -> None:
        status, detail = outcome[0], outcome[1]
        extra = outcome[2] if len(outcome) > 2 else {}
        entry: dict[str, object] = {
            "test_id": f"ENV-WIN-{name}",
            "capability": name,
            "scope": "HARNESS_ENVIRONMENT_PREFLIGHT",
            "status": status,
            "detail": detail,
        }
        entry.update(extra)
        if requirement:
            entry["minimum_requirement"] = requirement
        checks.append(entry)

    try:
        add("REGULAR_IO_FSYNC_REPLACE", _probe_regular(root))
        add("DIRECTORY_FSYNC", _probe_fsync_directory(root), "Use an authorized local filesystem/kernel that supports directory-handle FlushFileBuffers, or a separately approved crash-consistency harness; never weaken runtime durability.")
        add("CURRENT_USER_ACL", _probe_acl(root), "Use an NTFS-backed QA-owned root where the current user can set and inspect a protected DACL on its own files.")
        add("READONLY_ATTRIBUTE", _probe_readonly(root))
        add("HARDLINK", _probe_hardlink(root), "Use a local volume that permits os.link within the QA-owned root.")
        add("SYMLINK", _probe_symlink(root), "Enable Windows Developer Mode or grant SeCreateSymbolicLinkPrivilege only to the isolated QA runner account.")
        add("JUNCTION", _probe_junction(root), "Use a Windows scripting host that permits directory junction creation inside the QA-owned root.")
        add("ALTERNATE_DATA_STREAM", _probe_ads(root), "Use an NTFS volume that supports creating and enumerating a QA-owned alternate data stream.")
        add("CROSS_PROCESS_NONSHARING_HANDLE", _probe_share_lock(root))
    finally:
        cleaned = _safe_cleanup(root, parent)
    return {
        "schema_version": "1.0",
        "kind": "HARNESS_ENVIRONMENT_PREFLIGHT",
        "product_runtime_tested": False,
        "scope": "Local Windows capability discovery only; never a product runtime verdict.",
        "platform": sys.platform,
        "python_version": sys.version.split()[0],
        "root_label": "QA_OWNED_EPHEMERAL_ROOT",
        "checks": checks,
        "cleanup": {"performed": True, "succeeded": cleaned},
        "limitations": [
            "No power loss or disk-full injection was attempted.",
            "A capability PASS does not prove any candidate runtime uses the capability safely.",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(json.dumps({"error": "USAGE: windows_preflight.py <authorized-qa-parent-root>"}))
        return 64
    report = probe_windows_capabilities(Path(argv[0]))
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if report["cleanup"]["succeeded"] else 2


if __name__ == "__main__":
    raise SystemExit(main())