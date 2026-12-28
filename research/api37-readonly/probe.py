"""Independent, frozen-input, read-only API37 diagnostic research harness.

Running mode is deliberately explicit: ``python probe.py --execute``. The run
mode chooses its own serial from its first ``adb devices -l`` invocation; there
is no serial, binary, state-root, or evidence-path command-line override.
"""

from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import threading
import time

from diagnostic_parser import (
    COMMAND_BASENAMES, OUTPUT_LIMIT_BYTES, PARSER_VERSION, RawCapture, TIMEOUT_SECONDS,
    clean_text, duration_bucket, evidence_safety_violations, parse_command_path,
    parse_connectivity, parse_enforce, parse_global_toggle,
    parse_google_account_checkin, parse_proxy_setting, parse_release, parse_sdk,
    parse_single_package_query, parse_transport_state, parse_uid, parse_wifi_help,
    parse_wifi_status, sanitize_transport_result,
)


RESEARCH_ROOT = Path(__file__).resolve().parent
EVIDENCE_ROOT = RESEARCH_ROOT / "evidence"

FIXED_ADB_PATH = Path(r"C:\Program Files\Adb\platform-tools\adb.exe")
PINNED_ADB_SIZE = 8659608
PINNED_ADB_SHA256 = "bae5ce98846b19caa74a34900850caa8b21d01976932b2ad83baeb5de5651aee"
PINNED_ADB_VERSION = "37.0.3-16887417"
FIXED_CHILD_CWD = Path(r"C:\Windows\System32")
WHOAMI_PATH = Path(r"C:\Windows\System32\whoami.exe")

PROFILE_VERSION = "api37-readonly-v1"
EXPECTED_TARGET_SDK = 37
EXPECTED_SHELL_UID = 2000
MAX_STATE_JSON_BYTES = 131072

ALL_CONTRACT_ACTIONS = frozenset({
    "check", "wifi_status", "wifi_open_apply", "wifi_protected_verify",
    "wifi_recover", "google_guide", "google_verify",
})
READ_ONLY_ACTIONS = frozenset({
    "check", "wifi_status", "wifi_protected_verify", "wifi_recover",
    "google_guide", "google_verify",
})
REQUIRED_READ_ONLY_ACTIONS = frozenset({"check", "wifi_status"})
KNOWN_PURPOSES = frozenset({
    "phase1-readonly", "phase1-open-wifi", "phase1-google-readonly", "phase1-acceptance",
})

SERIAL_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")
ALIAS_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,31}")
SAFE_DESCRIPTOR_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9 ._()+-]{0,63}")
DEVICE_KEY_RE = re.compile(r"[0-9a-f]{64}")
SID_RE = re.compile(r"S-1-[0-9-]+")


class FixedFailure(Exception):
    """Only a fixed code crosses this boundary; filesystem/exception text never does."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def _utc_seconds(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _is_linklike(path: Path) -> bool:
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        return False
    if path.is_symlink():
        return True
    return bool(getattr(info, "st_file_attributes", 0) & 0x0400)


def _known_local_state_root() -> Path:
    if os.name != "nt":
        raise FixedFailure("NON_WINDOWS_HOST_UNSUPPORTED")
    try:
        buffer = ctypes.create_unicode_buffer(32768)
        result = ctypes.windll.shell32.SHGetFolderPathW(None, 0x001C, None, 0, buffer)
        if int(result) != 0 or not buffer.value:
            raise FixedFailure("KNOWN_STATE_FOLDER_UNAVAILABLE")
        return Path(buffer.value) / "AdbFlow" / "phase1"
    except FixedFailure:
        raise
    except Exception as exc:
        raise FixedFailure("KNOWN_STATE_FOLDER_UNAVAILABLE") from exc


def _fixed_system_env() -> dict[str, str]:
    names = (
        "SystemRoot", "SYSTEMROOT", "SystemDrive", "WINDIR", "ComSpec", "TEMP", "TMP",
        "USERPROFILE", "HOMEDRIVE", "HOMEPATH", "APPDATA", "LOCALAPPDATA",
        "NUMBER_OF_PROCESSORS", "OS", "PROCESSOR_ARCHITECTURE", "LANG", "LC_ALL",
    )
    return {name: os.environ[name] for name in names if name in os.environ}


def _current_user_sid() -> str:
    try:
        completed = subprocess.run(
            [str(WHOAMI_PATH), "/user", "/fo", "csv", "/nh"],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            timeout=5.0, check=False, shell=False, cwd=str(FIXED_CHILD_CWD),
            env=_fixed_system_env(),
        )
        if completed.returncode != 0:
            raise FixedFailure("CURRENT_USER_IDENTITY_UNAVAILABLE")
        match = SID_RE.search(completed.stdout.decode("ascii", errors="ignore"))
        if match is None:
            raise FixedFailure("CURRENT_USER_IDENTITY_UNAVAILABLE")
        return match.group(0)
    except FixedFailure:
        raise
    except Exception as exc:
        raise FixedFailure("CURRENT_USER_IDENTITY_UNAVAILABLE") from exc


class _AclSizeInformation(ctypes.Structure):
    _fields_ = (
        ("AceCount", wintypes.DWORD),
        ("AclBytesInUse", wintypes.DWORD),
        ("AclBytesFree", wintypes.DWORD),
    )


def _directory_dacl_is_restricted(path: Path, current_sid: str) -> bool:
    """Inspect DACL bytes through Win32; never sets or writes a security descriptor."""

    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    get_named = advapi32.GetNamedSecurityInfoW
    get_named.argtypes = (
        wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
        ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
        ctypes.POINTER(ctypes.c_void_p),
    )
    get_named.restype = wintypes.DWORD
    get_control = advapi32.GetSecurityDescriptorControl
    get_control.argtypes = (
        ctypes.c_void_p, ctypes.POINTER(wintypes.WORD), ctypes.POINTER(wintypes.DWORD),
    )
    get_control.restype = wintypes.BOOL
    get_dacl = advapi32.GetSecurityDescriptorDacl
    get_dacl.argtypes = (
        ctypes.c_void_p, ctypes.POINTER(wintypes.BOOL),
        ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(wintypes.BOOL),
    )
    get_dacl.restype = wintypes.BOOL
    get_acl_information = advapi32.GetAclInformation
    get_acl_information.argtypes = (ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD)
    get_acl_information.restype = wintypes.BOOL
    get_ace = advapi32.GetAce
    get_ace.argtypes = (ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(ctypes.c_void_p))
    get_ace.restype = wintypes.BOOL
    convert_sid = advapi32.ConvertSidToStringSidW
    convert_sid.argtypes = (ctypes.c_void_p, ctypes.POINTER(wintypes.LPWSTR))
    convert_sid.restype = wintypes.BOOL
    kernel32.LocalFree.argtypes = (ctypes.c_void_p,)
    kernel32.LocalFree.restype = ctypes.c_void_p

    descriptor = ctypes.c_void_p()
    dacl_information = 0x00000004
    result = get_named(
        str(path), 1, dacl_information, None, None, None, None, ctypes.byref(descriptor),
    )
    if result != 0 or not descriptor.value:
        raise FixedFailure("STATE_ACL_READ_FAILED")
    try:
        control = wintypes.WORD()
        revision = wintypes.DWORD()
        if not get_control(descriptor, ctypes.byref(control), ctypes.byref(revision)):
            raise FixedFailure("STATE_ACL_READ_FAILED")
        if revision.value != 1 or not (control.value & 0x0004) or not (control.value & 0x1000):
            return False
        present = wintypes.BOOL()
        defaulted = wintypes.BOOL()
        dacl = ctypes.c_void_p()
        if not get_dacl(descriptor, ctypes.byref(present), ctypes.byref(dacl), ctypes.byref(defaulted)):
            raise FixedFailure("STATE_ACL_READ_FAILED")
        if not present.value or not dacl.value:
            return False
        information = _AclSizeInformation()
        if not get_acl_information(dacl, ctypes.byref(information), ctypes.sizeof(information), 2):
            raise FixedFailure("STATE_ACL_READ_FAILED")
        if information.AceCount == 0 or information.AceCount > 256 or information.AclBytesInUse > 65536:
            return False
        allowed_principals = {"S-1-5-18", "S-1-5-32-544", "S-1-3-4", current_sid}
        seen_principals: set[str] = set()
        for index in range(information.AceCount):
            ace = ctypes.c_void_p()
            if not get_ace(dacl, index, ctypes.byref(ace)) or not ace.value:
                raise FixedFailure("STATE_ACL_READ_FAILED")
            header = ctypes.string_at(ace.value, 12)
            ace_type = header[0]
            ace_flags = header[1]
            ace_size = int.from_bytes(header[2:4], "little")
            access_mask = int.from_bytes(header[4:8], "little")
            if ace_type != 0 or ace_size < 12 or ace_flags != 0x03 or access_mask != 0x001F01FF:
                return False
            sid_text = wintypes.LPWSTR()
            if not convert_sid(ctypes.c_void_p(ace.value + 8), ctypes.byref(sid_text)) or not sid_text.value:
                raise FixedFailure("STATE_ACL_READ_FAILED")
            try:
                principal = str(sid_text.value)
            finally:
                kernel32.LocalFree(sid_text)
            if principal not in allowed_principals:
                return False
            seen_principals.add(principal)
        return current_sid in seen_principals
    finally:
        kernel32.LocalFree(descriptor)


def _restricted_directory_sddl(sddl: str, current_sid: str) -> bool:
    """Accept the exact protected full-control shape produced for AdbFlow state dirs."""

    if not sddl.startswith("D:"):
        return False
    body = sddl[2:]
    start = body.find("(")
    if start < 0 or "P" not in body[:start]:
        return False
    suffix = body[start:]
    ace_matches = list(re.finditer(r"\(([^()]*)\)", suffix))
    if not ace_matches or "".join(match.group(0) for match in ace_matches) != suffix:
        return False
    allowed_principals = {"OW", "SY", "BA", current_sid}
    seen: set[str] = set()
    for match in ace_matches:
        fields = match.group(1).split(";")
        if len(fields) != 6:
            return False
        ace_type, ace_flags, rights, object_guid, inherit_guid, principal = fields
        if ace_type != "A" or rights != "FA" or object_guid or inherit_guid:
            return False
        if "OI" not in ace_flags or "CI" not in ace_flags or principal not in allowed_principals:
            return False
        seen.add(principal)
    return current_sid in seen


def _verify_existing_state_acl() -> dict[str, object]:
    root = _known_local_state_root()
    current_sid = _current_user_sid()
    names = (root, root / "auth", root / "locks", root / "intents", root / "intent-history")
    for path in names:
        if _is_linklike(path):
            raise FixedFailure("STATE_PATH_LINKLIKE")
        try:
            if not path.is_dir():
                raise FixedFailure("STATE_DIRECTORY_MISSING")
        except FixedFailure:
            raise
        except Exception as exc:
            raise FixedFailure("STATE_DIRECTORY_UNAVAILABLE") from exc
        if not _directory_dacl_is_restricted(path, current_sid):
            raise FixedFailure("STATE_ACL_UNVERIFIED")
    return {
        "existing_state_root": True,
        "acl_read_only_check": True,
        "current_user_acl_verified": True,
        "protected_current_user_and_fixed_os_principals_only": True,
        "state_directories_checked": len(names),
        "state_writes_performed": False,
        "authorization_changed": False,
    }


def _read_regular_json(path: Path, *, max_bytes: int = MAX_STATE_JSON_BYTES) -> dict[str, object]:
    if _is_linklike(path):
        raise FixedFailure("STATE_JSON_LINKLIKE")
    try:
        info = os.lstat(path)
        if not stat.S_ISREG(info.st_mode) or info.st_size > max_bytes:
            raise FixedFailure("STATE_JSON_UNSAFE")
        flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(path, flags)
        try:
            with os.fdopen(descriptor, "rb", closefd=True) as stream:
                descriptor = -1
                data = stream.read(max_bytes + 1)
        finally:
            if descriptor >= 0:
                os.close(descriptor)
        if len(data) > max_bytes or _is_linklike(path):
            raise FixedFailure("STATE_JSON_UNSAFE")
        value = json.loads(data.decode("ascii"))
        if not isinstance(value, dict):
            raise FixedFailure("STATE_JSON_UNSAFE")
        return value
    except FixedFailure:
        raise
    except Exception as exc:
        raise FixedFailure("STATE_JSON_UNAVAILABLE") from exc


def _intent_entries(root: Path) -> list[str]:
    folder = root / "intents"
    try:
        if _is_linklike(folder) or not folder.is_dir():
            raise FixedFailure("INTENT_DIRECTORY_UNSAFE")
        return sorted(entry.name for entry in os.scandir(folder))
    except FixedFailure:
        raise
    except Exception as exc:
        raise FixedFailure("INTENT_DIRECTORY_UNAVAILABLE") from exc


def _parse_aware_time(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else None


def _opaque_alias(serial: str) -> str:
    digest = hashlib.sha256(b"adbflow.serial.alias.v1\0" + serial.encode("utf-8")).hexdigest()
    return f"device-{digest[:10]}"


def _masked_serial(serial: str) -> str:
    digest = hashlib.sha256(b"adbflow.serial.mask.v1\0" + serial.encode("utf-8")).hexdigest()
    return f"[REDACTED_SHA256_{digest[:12]}]"


def _canonical_device_key(serial: str) -> str:
    return hashlib.sha256(b"adbflow.lock.v1:usb:" + serial.encode("utf-8")).hexdigest()


def _authorization_preflight(state_root: Path, serial: str, now: datetime) -> tuple[dict[str, object], dict[str, str]]:
    key = _canonical_device_key(serial)
    path = state_root / "auth" / f"{key}.json"
    if not path.exists():
        raise FixedFailure("AUTHORIZATION_MISSING")
    record = _read_regular_json(path)
    base_valid = (
        record.get("schema_version") == "1.0"
        and record.get("namespace") == "adbflow.phase1"
        and record.get("transport") == "usb"
        and record.get("serial") == serial
        and record.get("not_timeprice") is True
    )
    if not base_valid:
        raise FixedFailure("AUTHORIZATION_INVALID")
    created = _parse_aware_time(record.get("created_at"))
    expires = _parse_aware_time(record.get("expires_at"))
    if created is None or expires is None:
        raise FixedFailure("AUTHORIZATION_INVALID")
    if record.get("revoked_at") is not None:
        raise FixedFailure("AUTHORIZATION_REVOKED")
    if now >= expires or now < created - timedelta(seconds=5):
        raise FixedFailure("AUTHORIZATION_EXPIRED_OR_NOT_YET_VALID")
    purpose = record.get("purpose")
    if not isinstance(purpose, str) or purpose not in KNOWN_PURPOSES:
        raise FixedFailure("AUTHORIZATION_PURPOSE_UNVERIFIED")
    actions_value = record.get("actions")
    if not isinstance(actions_value, list) or any(not isinstance(item, str) for item in actions_value):
        raise FixedFailure("AUTHORIZATION_ACTIONS_INVALID")
    actions = set(actions_value)
    if actions - ALL_CONTRACT_ACTIONS:
        raise FixedFailure("AUTHORIZATION_ACTIONS_INVALID")
    if not REQUIRED_READ_ONLY_ACTIONS.issubset(actions):
        raise FixedFailure("READ_ONLY_ACTIONS_UNAVAILABLE")
    if actions - READ_ONLY_ACTIONS:
        raise FixedFailure("WINDOW_CONTAINS_WRITE_CAPABLE_ACTION")
    alias = record.get("alias")
    if not isinstance(alias, str) or ALIAS_RE.fullmatch(alias) is None:
        raise FixedFailure("AUTHORIZATION_ALIAS_INVALID")
    observed = record.get("observed")
    if not isinstance(observed, dict):
        raise FixedFailure("AUTHORIZATION_IDENTITY_METADATA_INVALID")
    safe_observed: dict[str, str] = {}
    for name in ("model", "product", "device"):
        value = observed.get(name)
        if not isinstance(value, str) or SAFE_DESCRIPTOR_RE.fullmatch(value) is None:
            raise FixedFailure("AUTHORIZATION_IDENTITY_METADATA_INVALID")
        safe_observed[name] = value
    safe = {
        "authorization_metadata_present": True,
        "schema_and_binding_valid": True,
        "not_timeprice": True,
        "revoked": False,
        "not_expired": True,
        "created_at": _utc_seconds(created),
        "expires_at": _utc_seconds(expires),
        "purpose": purpose,
        "actions_observed": sorted(actions),
        "required_read_only_actions_observed": sorted(REQUIRED_READ_ONLY_ACTIONS),
        "read_only_actions_only": True,
        "write_capable_action_present": False,
        "authorization_alias": alias,
        "canonical_key_binding_observed": True,
    }
    return safe, safe_observed


@dataclass(frozen=True)
class InventoryRow:
    raw_serial: str
    state: str
    model: str | None
    product: str | None
    device: str | None

    def __repr__(self) -> str:
        return f"InventoryRow(state={self.state!r}, descriptors_redacted=True)"


def _parse_inventory(raw: bytes) -> list[InventoryRow] | None:
    text = clean_text(raw)
    if text is None:
        return None
    lines = text.splitlines()
    try:
        start = next(index for index, line in enumerate(lines) if line.strip() == "List of devices attached")
    except StopIteration:
        return None
    rows: list[InventoryRow] = []
    for line in lines[start + 1:]:
        if not line.strip():
            continue
        tokens = line.split()
        if len(tokens) < 2 or SERIAL_RE.fullmatch(tokens[0]) is None:
            return None
        serial = tokens[0]
        state = tokens[1].lower()
        descriptor_start = 2
        if state == "no" and len(tokens) > 2 and tokens[2].lower() == "permissions":
            state = "no permissions"
            descriptor_start = 3
        known_states = {"device", "offline", "unauthorized", "no permissions", "authorizing", "recovery", "sideload", "bootloader", "host", "unknown"}
        normalized_state = state if state in known_states else "unknown"
        descriptors: dict[str, str] = {}
        for token in tokens[descriptor_start:]:
            name, separator, value = token.partition(":")
            if not separator:
                return None
            if name in ("model", "product", "device"):
                if not value or any(ord(character) > 126 for character in value):
                    return None
                descriptors[name] = value
        rows.append(InventoryRow(
            raw_serial=serial, state=normalized_state, model=descriptors.get("model"),
            product=descriptors.get("product"), device=descriptors.get("device"),
        ))
    return rows


def _inventory_summary(rows: list[InventoryRow]) -> dict[str, object]:
    counts: dict[str, int] = {}
    for row in rows:
        counts[row.state] = counts.get(row.state, 0) + 1
    return counts


def _verify_pinned_adb() -> bool:
    try:
        path = FIXED_ADB_PATH
        if _is_linklike(path):
            return False
        info = os.lstat(path)
        if not stat.S_ISREG(info.st_mode) or info.st_size != PINNED_ADB_SIZE:
            return False
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest() == PINNED_ADB_SHA256
    except Exception:
        return False


def _drain_pipe(pipe: object, limit: int, box: dict[str, object]) -> None:
    data = bytearray()
    total = 0
    overflow = False
    error = False
    try:
        while True:
            chunk = pipe.read(4096)  # type: ignore[attr-defined]
            if not chunk:
                break
            total += len(chunk)
            if not overflow:
                if len(data) + len(chunk) > limit:
                    overflow = True
                    data.clear()
                else:
                    data.extend(chunk)
    except Exception:
        error = True
    finally:
        try:
            pipe.close()  # type: ignore[attr-defined]
        except Exception:
            error = True
    box.update(data=bytes(data), total=total, overflow=overflow, error=error)


def _run_bounded(fixed_adb_args: tuple[str, ...]) -> RawCapture:
    argv = [str(FIXED_ADB_PATH), *fixed_adb_args]
    started = time.monotonic()
    try:
        process = subprocess.Popen(
            argv, executable=str(FIXED_ADB_PATH), stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, shell=False,
            close_fds=True, env=_fixed_system_env(), cwd=str(FIXED_CHILD_CWD),
        )
    except Exception:
        return RawCapture("launch_error", False, None, b"", b"", 0, 0, False, "<50ms")

    out_box: dict[str, object] = {}
    err_box: dict[str, object] = {}
    out_thread = threading.Thread(target=_drain_pipe, args=(process.stdout, OUTPUT_LIMIT_BYTES, out_box), daemon=True)
    err_thread = threading.Thread(target=_drain_pipe, args=(process.stderr, OUTPUT_LIMIT_BYTES, err_box), daemon=True)
    out_thread.start()
    err_thread.start()
    interrupted: str | None = None
    while process.poll() is None:
        if time.monotonic() - started >= TIMEOUT_SECONDS:
            interrupted = "timeout"
            break
        time.sleep(0.01)
    if interrupted is not None:
        try:
            process.terminate()
        except Exception:
            pass
        try:
            process.wait(timeout=0.5)
        except Exception:
            try:
                process.kill()
            except Exception:
                pass
            try:
                process.wait(timeout=0.5)
            except Exception:
                pass
    out_thread.join(timeout=0.5)
    err_thread.join(timeout=0.5)
    collector_error = bool(out_box.get("error") or err_box.get("error"))
    if out_thread.is_alive() or err_thread.is_alive():
        collector_error = True
    elapsed = time.monotonic() - started
    overflow = bool(out_box.get("overflow") or err_box.get("overflow"))
    status = interrupted or "exited"
    return RawCapture(
        status=status, initiated=True,
        returncode=process.poll() if status == "exited" else None,
        stdout=bytes(out_box.get("data", b"")), stderr=bytes(err_box.get("data", b"")),
        stdout_bytes=int(out_box.get("total", 0)), stderr_bytes=int(err_box.get("total", 0)),
        overflow=overflow, duration_bucket=duration_bucket(elapsed), collector_error=collector_error,
    )


class ExclusiveCanonicalLock:
    """Same canonical file and Windows CreateFile semantics as frozen AdbFlow."""

    def __init__(self, state_root: Path, device_key: str) -> None:
        if os.name != "nt" or DEVICE_KEY_RE.fullmatch(device_key) is None:
            raise FixedFailure("CANONICAL_LOCK_PRECONDITION_FAILED")
        self.path = state_root / "locks" / f"{device_key}.lock"
        self.handle: int | None = None
        self.busy = False
        self.acquired = False
        self.released = False

    def acquire(self) -> None:
        if _is_linklike(self.path):
            raise FixedFailure("CANONICAL_LOCK_LINKLIKE")
        if self.path.exists():
            try:
                if not stat.S_ISREG(os.lstat(self.path).st_mode):
                    raise FixedFailure("CANONICAL_LOCK_UNSAFE")
            except FixedFailure:
                raise
            except Exception as exc:
                raise FixedFailure("CANONICAL_LOCK_UNSAFE") from exc
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        create = kernel32.CreateFileW
        create.argtypes = (
            wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
            wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
        )
        create.restype = ctypes.c_void_p
        handle = create(str(self.path), 0x80000000 | 0x40000000, 0, None, 4, 0x80 | 0x00200000, None)
        invalid = ctypes.c_void_p(-1).value
        if handle is None or handle == invalid:
            error = ctypes.get_last_error()
            if error in (5, 32, 33):
                self.busy = True
                return
            raise FixedFailure("CANONICAL_LOCK_INFRASTRUCTURE_FAILURE")
        self.handle = int(handle)
        self.acquired = True

    def release(self) -> None:
        if self.handle is None:
            return
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CloseHandle.argtypes = (ctypes.c_void_p,)
        kernel32.CloseHandle.restype = wintypes.BOOL
        closed = bool(kernel32.CloseHandle(ctypes.c_void_p(self.handle)))
        self.handle = None
        self.released = closed


@dataclass(frozen=True)
class FixedDeviceCommand:
    argv_id: str
    args: tuple[str, ...]
    parser: str
    parser_argument: str | None = None


DEVICE_COMMANDS: tuple[FixedDeviceCommand, ...] = (
    FixedDeviceCommand("GET_STATE", ("get-state",), "transport_state"),
    FixedDeviceCommand("GETPROP_SDK", ("shell", "getprop", "ro.build.version.sdk"), "sdk"),
    FixedDeviceCommand("GETPROP_RELEASE", ("shell", "getprop", "ro.build.version.release"), "release"),
    FixedDeviceCommand("ID_U", ("shell", "id", "-u"), "uid"),
    FixedDeviceCommand("GETENFORCE", ("shell", "getenforce"), "enforce"),
    *(
        FixedDeviceCommand("COMMAND_V_" + name.upper(), ("shell", "command", "-v", name), "command_path", name)
        for name in COMMAND_BASENAMES
    ),
    FixedDeviceCommand("CMD_WIFI_HELP", ("shell", "cmd", "wifi", "help"), "wifi_help"),
    FixedDeviceCommand("CMD_WIFI_STATUS", ("shell", "cmd", "wifi", "status"), "wifi_status"),
    FixedDeviceCommand("SETTINGS_AIRPLANE", ("shell", "settings", "get", "global", "airplane_mode_on"), "airplane"),
    FixedDeviceCommand("SETTINGS_HTTP_PROXY", ("shell", "settings", "get", "global", "http_proxy"), "proxy"),
    FixedDeviceCommand("SETTINGS_GLOBAL_HTTP_PROXY_HOST", ("shell", "settings", "get", "global", "global_http_proxy_host"), "proxy"),
    FixedDeviceCommand("PM_LIST_GMS", ("shell", "pm", "list", "packages", "com.google.android.gms"), "package", "com.google.android.gms"),
    FixedDeviceCommand("PM_LIST_GSF", ("shell", "pm", "list", "packages", "com.google.android.gsf"), "package", "com.google.android.gsf"),
    FixedDeviceCommand("PM_LIST_VENDING", ("shell", "pm", "list", "packages", "com.android.vending"), "package", "com.android.vending"),
    FixedDeviceCommand("DUMPSYS_CONNECTIVITY", ("shell", "dumpsys", "connectivity"), "connectivity"),
    FixedDeviceCommand("DUMPSYS_ACCOUNT_CHECKIN", ("shell", "dumpsys", "account", "--checkin"), "account_checkin"),
)

HOST_DEVICES_ARGS = ("devices", "-l")


def _transport_record(
    capture: RawCapture, *, argv_id: str, category: str, observed_at: str,
    alias: str, masked_serial: str,
) -> tuple[dict[str, object], bool]:
    safe_result, parser_safe = sanitize_transport_result(capture)
    if category == "host_inventory":
        safe_result["diagnostic_classes"] = []
    record: dict[str, object] = {
        "argv_id": argv_id,
        "category": category,
        "observed_at": observed_at,
        "host_pin_confirmed": True,
        "transport": "usb",
        "alias": alias,
        "masked_serial": masked_serial,
        "fixed_argv": True,
        "input_stdin": "DEVNULL",
        "shell_on_host": False,
        "retry_count": 0,
        **safe_result,
    }
    return record, parser_safe


def _parse_observation(command: FixedDeviceCommand, raw: bytes) -> tuple[dict[str, object], bool]:
    parser_name = command.parser
    if parser_name == "transport_state":
        value = parse_transport_state(raw)
        return {"observable": value is not None, "transport_state_normalized": value}, value is not None
    if parser_name == "sdk":
        value = parse_sdk(raw)
        return {"observable": value is not None, "sdk": value}, value is not None
    if parser_name == "release":
        value = parse_release(raw)
        return {"observable": value is not None, "release": value}, value is not None
    if parser_name == "uid":
        value = parse_uid(raw)
        return {"observable": value is not None, "uid": value}, value is not None
    if parser_name == "enforce":
        value = parse_enforce(raw)
        return {"observable": value is not None, "selinux_mode_normalized": value}, value is not None
    if parser_name == "command_path":
        value = parse_command_path(raw, command.parser_argument or "")
        return {"observable": True, "basename": command.parser_argument, **value}, True
    if parser_name == "wifi_help":
        value = parse_wifi_help(raw)
        return value, True
    if parser_name == "wifi_status":
        value = parse_wifi_status(raw)
        return value, True
    if parser_name == "airplane":
        value = parse_global_toggle(raw)
        return {"observable": value is not None, "setting_class": value}, value is not None
    if parser_name == "proxy":
        return parse_proxy_setting(raw), True
    if parser_name == "package":
        return parse_single_package_query(raw, command.parser_argument or ""), True
    if parser_name == "connectivity":
        return parse_connectivity(raw), True
    if parser_name == "account_checkin":
        return parse_google_account_checkin(raw), True
    raise FixedFailure("PARSER_ID_UNKNOWN")


def _write_evidence(evidence: dict[str, object], *, raw_serial: str | None, started: datetime) -> Path:
    violations = evidence_safety_violations(evidence, raw_serial)
    if violations:
        raise FixedFailure("EVIDENCE_INTEGRITY_REFUSED")
    try:
        EVIDENCE_ROOT.mkdir(parents=True, exist_ok=True)
        stem = started.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        payload = (json.dumps(evidence, ensure_ascii=True, sort_keys=True, indent=2) + "\n").encode("ascii")
        for suffix in range(1, 100):
            name = f"api37-readonly-{stem}.json" if suffix == 1 else f"api37-readonly-{stem}-{suffix}.json"
            target = EVIDENCE_ROOT / name
            try:
                descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o600)
            except FileExistsError:
                continue
            with os.fdopen(descriptor, "wb", closefd=True) as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            return target
        raise FixedFailure("EVIDENCE_PATH_COLLISION")
    except FixedFailure:
        raise
    except Exception as exc:
        raise FixedFailure("EVIDENCE_WRITE_FAILED") from exc


def execute_once() -> int:
    started = datetime.now(timezone.utc)
    observed_start = _utc_seconds(started)
    evidence: dict[str, object] = {
        "schema_version": "1.0",
        "profile_version": PROFILE_VERSION,
        "study": "independent-sanitized-api37-readonly-diagnostic",
        "mode": "read_only_research",
        "scope": {
            "production_source_changed": False,
            "contract_changed": False,
            "certification_matrix_changed": False,
            "api37_support_claimed": False,
            "device_writes_authorized": False,
            "real_run_requires_explicit_go": True,
        },
        "started_at": observed_start,
        "host_pin": {
            "confirmed": False,
            "fixed_path_only": True,
            "path_override_supported": False,
            "env_or_path_override_supported": False,
            "expected_size_bytes": PINNED_ADB_SIZE,
            "expected_sha256": PINNED_ADB_SHA256,
            "pinned_version": PINNED_ADB_VERSION,
        },
        "planned_device_argv_ids": [command.argv_id for command in DEVICE_COMMANDS],
        "identity": None,
        "preflight": {
            "host_inventory_unique_state_device": False,
            "authorization_verified": False,
            "pending_intents_empty": False,
            "state_acl_verified": False,
        },
        "lock": {
            "canonical_path_and_handle_semantics": True,
            "busy_retries": 0,
            "acquired": False,
            "busy": False,
            "released": False,
            "state_writes_performed": False,
            "lock_never_deleted_or_aged": True,
        },
        "commands": [],
        "postcheck": {
            "pending_intents_empty": None,
            "lock_released": None,
            "host_inventory_same_current_identity": None,
            "final_host_inventory_executed": False,
        },
        "terminal": {"code": "RUNNING", "read_only_only": True, "real_device_writes_claimed": False},
    }
    commands: list[dict[str, object]] = evidence["commands"]  # type: ignore[assignment]
    raw_serial: str | None = None
    lock: ExclusiveCanonicalLock | None = None
    terminal_code = "COMPLETED_READ_ONLY_DIAGNOSTIC"

    try:
        if os.name != "nt":
            raise FixedFailure("NON_WINDOWS_HOST_UNSUPPORTED")
        if not _verify_pinned_adb():
            raise FixedFailure("PINNED_ADB_TRUST_FAILED")
        evidence["host_pin"]["confirmed"] = True  # type: ignore[index]

        state_root = _known_local_state_root()
        acl_summary = _verify_existing_state_acl()
        evidence["preflight"]["state_acl_verified"] = True  # type: ignore[index]
        evidence["preflight"]["state_acl"] = acl_summary  # type: ignore[index]

        initial_capture = _run_bounded(HOST_DEVICES_ARGS)
        initial_record, initial_safe = _transport_record(
            initial_capture, argv_id="HOST_DEVICES_INITIAL", category="host_inventory",
            observed_at=_utc_seconds(datetime.now(timezone.utc)),
            alias="unbound-current-inventory", masked_serial="[REDACTED_UNBOUND]",
        )
        commands.append(initial_record)
        inventory_rows = _parse_inventory(initial_capture.stdout) if initial_safe and initial_capture.status == "exited" and initial_capture.returncode == 0 else None
        if inventory_rows is None:
            initial_record["inventory"] = {"parsed": False, "raw_serial_retained": False}
            raise FixedFailure("HOST_INVENTORY_UNPARSEABLE")
        state_counts = _inventory_summary(inventory_rows)
        selected = [row for row in inventory_rows if row.state == "device"]
        initial_record["inventory"] = {
            "parsed": True,
            "attached_row_count": len(inventory_rows),
            "rows_by_state": state_counts,
            "state_device_count": len(selected),
            "unique_state_device": len(selected) == 1,
            "identity_obtained_only_in_this_process": True,
            "raw_serial_retained": False,
        }
        if len(selected) != 1:
            raise FixedFailure("HOST_INVENTORY_NOT_UNIQUE_DEVICE")
        selected_row = selected[0]
        raw_serial = selected_row.raw_serial
        opaque_alias = _opaque_alias(raw_serial)
        initial_record["alias"] = opaque_alias
        initial_record["masked_serial"] = _masked_serial(raw_serial)
        evidence["identity"] = {
            "alias": opaque_alias,
            "masked_serial": _masked_serial(raw_serial),
            "transport": "usb",
            "authorization_alias": None,
            "raw_serial_retained": False,
            "identity_source": "CURRENT_RUN_HOST_INVENTORY_ONLY",
        }
        evidence["preflight"]["host_inventory_unique_state_device"] = True  # type: ignore[index]

        if any(selected_row.__dict__.get(name) is None for name in ("model", "product", "device")):
            raise FixedFailure("HOST_IDENTITY_DESCRIPTORS_INCOMPLETE")
        authorization, observed_inventory = _authorization_preflight(state_root, raw_serial, datetime.now(timezone.utc))
        if any(selected_row.__dict__.get(name) != observed_inventory[name] for name in ("model", "product", "device")):
            raise FixedFailure("HOST_IDENTITY_MISMATCHES_AUTHORIZATION")
        evidence["identity"]["authorization_alias"] = authorization["authorization_alias"]  # type: ignore[index]
        evidence["identity"]["authorization_binding_matches_current_inventory"] = True  # type: ignore[index]
        evidence["preflight"]["authorization_verified"] = True  # type: ignore[index]
        evidence["preflight"]["authorization"] = authorization  # type: ignore[index]

        intent_entries = _intent_entries(state_root)
        evidence["preflight"]["pending_intent_entry_count"] = len(intent_entries)  # type: ignore[index]
        if intent_entries:
            raise FixedFailure("PENDING_INTENT_OR_INTENT_STATE_PRESENT")
        evidence["preflight"]["pending_intents_empty"] = True  # type: ignore[index]

        device_key = _canonical_device_key(raw_serial)
        lock = ExclusiveCanonicalLock(state_root, device_key)
        lock.acquire()
        evidence["lock"]["busy"] = lock.busy  # type: ignore[index]
        if lock.busy or not lock.acquired:
            raise FixedFailure("CANONICAL_DEVICE_LOCK_BUSY")
        evidence["lock"]["acquired"] = True  # type: ignore[index]
        evidence["lock"]["owned_by_this_process"] = True  # type: ignore[index]

        under_lock_entries = _intent_entries(state_root)
        if under_lock_entries:
            raise FixedFailure("PENDING_INTENT_OBSERVED_UNDER_LOCK")
        evidence["lock"]["pending_intents_empty_under_lock"] = True  # type: ignore[index]

        for command in DEVICE_COMMANDS:
            capture = _run_bounded(("-s", raw_serial, *command.args))
            record, parser_safe = _transport_record(
                capture, argv_id=command.argv_id, category="device",
                observed_at=_utc_seconds(datetime.now(timezone.utc)),
                alias=opaque_alias, masked_serial=_masked_serial(raw_serial),
            )
            commands.append(record)
            if capture.status != "exited" or capture.overflow or capture.collector_error:
                record["parser_guard"] = "TRANSPORT_OR_BOUND_NOT_CLEAN_DISCARD"
                raise FixedFailure("TRANSPORT_OR_BOUND_STOP")
            if not parser_safe:
                record["parser_guard"] = "BYTE_ANOMALY_DISCARD"
                continue
            if capture.returncode != 0:
                record["parser_guard"] = "NONZERO_RC_DISCARD"
                continue
            observations, recognized = _parse_observation(command, capture.stdout)
            record["parser_guard"] = "PARSED_IN_MEMORY_TO_ALLOWLIST"
            record["observations"] = observations

            stop_code: str | None = None
            if command.parser == "transport_state" and observations.get("transport_state_normalized") != "device":
                stop_code = "TRANSPORT_STATE_NOT_DEVICE"
            elif command.parser == "sdk":
                value = observations.get("sdk")
                if value is not None and value != EXPECTED_TARGET_SDK:
                    stop_code = "OBSERVED_SDK_OUTSIDE_API37_RESEARCH_SCOPE"
            elif command.parser == "uid":
                value = observations.get("uid")
                if value is None:
                    stop_code = "SHELL_UID_UNRECOGNIZED"
                elif value != EXPECTED_SHELL_UID:
                    stop_code = "SHELL_UID_UNEXPECTED_PRIVILEGE_CONTEXT"
            elif command.parser == "command_path" and observations.get("path_status") == "UNEXPECTED_PATH_DISCARDED":
                stop_code = "UNEXPECTED_EXECUTABLE_PATH_DISCARDED_AND_STOPPED"
            if stop_code is not None:
                raise FixedFailure(stop_code)

        final_entries = _intent_entries(state_root)
        evidence["postcheck"]["pending_intents_empty"] = not final_entries  # type: ignore[index]
        if final_entries:
            raise FixedFailure("PENDING_INTENT_APPEARED_DURING_WINDOW")
        lock.release()
        evidence["postcheck"]["lock_released"] = lock.released  # type: ignore[index]
        evidence["lock"]["released"] = lock.released  # type: ignore[index]
        if not lock.released:
            raise FixedFailure("CANONICAL_LOCK_RELEASE_UNCONFIRMED")

        final_capture = _run_bounded(HOST_DEVICES_ARGS)
        final_record, final_safe = _transport_record(
            final_capture, argv_id="HOST_DEVICES_FINAL", category="host_inventory",
            observed_at=_utc_seconds(datetime.now(timezone.utc)),
            alias=opaque_alias, masked_serial=_masked_serial(raw_serial),
        )
        commands.append(final_record)
        evidence["postcheck"]["final_host_inventory_executed"] = True  # type: ignore[index]
        final_rows = _parse_inventory(final_capture.stdout) if final_safe and final_capture.status == "exited" and final_capture.returncode == 0 else None
        if final_rows is None:
            final_record["inventory"] = {"parsed": False, "raw_serial_retained": False}
            raise FixedFailure("FINAL_HOST_INVENTORY_UNPARSEABLE")
        final_selected = [row for row in final_rows if row.state == "device"]
        same_current_identity = False
        same_descriptors = False
        if len(final_selected) == 1:
            same_current_identity = final_selected[0].raw_serial == raw_serial
            same_descriptors = all(final_selected[0].__dict__.get(name) == selected_row.__dict__.get(name) for name in ("model", "product", "device"))
        final_record["inventory"] = {
            "parsed": True,
            "attached_row_count": len(final_rows),
            "rows_by_state": _inventory_summary(final_rows),
            "state_device_count": len(final_selected),
            "unique_state_device": len(final_selected) == 1,
            "same_current_process_identity": same_current_identity,
            "same_sanitized_authorized_descriptors": same_descriptors,
            "raw_serial_retained": False,
        }
        evidence["postcheck"]["host_inventory_same_current_identity"] = bool(same_current_identity and same_descriptors)  # type: ignore[index]
        if len(final_selected) != 1 or not same_current_identity or not same_descriptors:
            raise FixedFailure("FINAL_HOST_INVENTORY_IDENTITY_CHANGED")

    except FixedFailure as failure:
        terminal_code = "STOPPED_" + failure.code
    except KeyboardInterrupt:
        terminal_code = "STOPPED_CANCELLED"
    except Exception:
        terminal_code = "STOPPED_INTERNAL_FIXED_FAILURE"
    finally:
        if lock is not None and lock.acquired:
            lock.release()
            evidence["lock"]["released"] = lock.released  # type: ignore[index]
            if evidence["postcheck"].get("lock_released") is None:  # type: ignore[union-attr]
                evidence["postcheck"]["lock_released"] = lock.released  # type: ignore[index]

    finished = datetime.now(timezone.utc)
    evidence["finished_at"] = _utc_seconds(finished)
    evidence["summary"] = {
        "adb_invocations_recorded": len(commands),
        "host_inventory_invocations": sum(1 for item in commands if item.get("category") == "host_inventory"),
        "device_invocations": sum(1 for item in commands if item.get("category") == "device"),
        "planned_device_commands": len(DEVICE_COMMANDS),
        "wall_duration_bucket": duration_bucket((finished - started).total_seconds()),
        "automatic_retries": 0,
    }
    evidence["terminal"] = {
        "code": terminal_code,
        "read_only_only": True,
        "real_device_writes_claimed": False,
        "api37_support_claim": False,
    }
    try:
        path = _write_evidence(evidence, raw_serial=raw_serial, started=started)
    except FixedFailure as failure:
        print("EVIDENCE_REFUSED=" + failure.code)
        return 5
    relative = path.relative_to(RESEARCH_ROOT.parent.parent).as_posix()
    print("EVIDENCE_PATH=" + relative)
    print("TERMINAL=" + terminal_code)
    print("ADB_INVOCATIONS_RECORDED=" + str(len(commands)))
    return 0 if terminal_code == "COMPLETED_READ_ONLY_DIAGNOSTIC" else 3


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("--execute", action="store_true")
    arguments = parser.parse_args(argv)
    if not arguments.execute:
        print("REFUSED=EXPLICIT_EXECUTE_FLAG_REQUIRED")
        return 2
    return execute_once()


if __name__ == "__main__":
    raise SystemExit(main())
