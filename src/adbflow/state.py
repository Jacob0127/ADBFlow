"""Current-user local state storage with atomic secret-free JSON primitives."""

from __future__ import annotations

import json
import os
import re
import secrets
import subprocess
import sys
import ctypes
from pathlib import Path
from typing import Any


class StateSecurityError(Exception):
    """A fixed failure signal; filesystem and exception text is never exposed."""


_SID_RE = re.compile(r"S-1-[0-9-]+")
_SID_CACHE: str | None = None
_TRUSTED_WINDOWS_SIDS = {
    "S-1-5-18",       # LOCAL SYSTEM
    "S-1-5-32-544",   # BUILTIN\Administrators
    "S-1-3-4",        # OWNER RIGHTS
}
_SDDL_SID_ALIASES = {
    "SY": "S-1-5-18",
    "BA": "S-1-5-32-544",
    "OW": "S-1-3-4",
    "WD": "S-1-1-0",
}
_WINDOWS_ADVAPI = ctypes.WinDLL("advapi32", use_last_error=True) if os.name == "nt" else None
_WINDOWS_KERNEL32 = ctypes.WinDLL("kernel32", use_last_error=True) if os.name == "nt" else None


def _is_linklike(path: Path) -> bool:
    try:
        stat = os.lstat(path)
    except FileNotFoundError:
        return False
    if path.is_symlink():
        return True
    attributes = getattr(stat, "st_file_attributes", 0)
    return bool(attributes & 0x0400)  # FILE_ATTRIBUTE_REPARSE_POINT


def _windows_sid() -> str:
    global _SID_CACHE
    if _SID_CACHE is not None:
        return _SID_CACHE
    whoami = Path(r"C:\Windows\System32\whoami.exe")
    try:
        completed = subprocess.run(
            [str(whoami), "/user", "/fo", "csv", "/nh"],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            timeout=5.0, check=False, shell=False,
        )
    except Exception as exc:
        raise StateSecurityError("identity") from exc
    match = _SID_RE.search(completed.stdout.decode("ascii", errors="ignore"))
    if match is None:
        raise StateSecurityError("identity")
    _SID_CACHE = match.group(0)
    return _SID_CACHE


def _windows_dacl_state(
    path: Path, sid: str, *, require_container_inheritance: bool = True
) -> tuple[bool, set[str], set[str]]:
    """Read the DACL and return strictness plus untrusted allow/deny SIDs."""
    if os.name != "nt":
        return False, set(), set()
    advapi = _WINDOWS_ADVAPI
    kernel32 = _WINDOWS_KERNEL32
    advapi.GetNamedSecurityInfoW.argtypes = (
        ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32,
        ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_void_p),
        ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_void_p),
        ctypes.POINTER(ctypes.c_void_p),
    )
    advapi.GetNamedSecurityInfoW.restype = ctypes.c_uint32
    advapi.ConvertSecurityDescriptorToStringSecurityDescriptorW.argtypes = (
        ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32,
        ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_uint32),
    )
    advapi.ConvertSecurityDescriptorToStringSecurityDescriptorW.restype = ctypes.c_int
    kernel32.LocalFree.argtypes = (ctypes.c_void_p,)
    kernel32.LocalFree.restype = ctypes.c_void_p
    descriptor = ctypes.c_void_p()
    dacl = ctypes.c_void_p()
    try:
        error = advapi.GetNamedSecurityInfoW(
            str(path), 1, 5, None, None, ctypes.byref(dacl), None,
            ctypes.byref(descriptor),
        )
        if error != 0 or not descriptor.value:
            return False, set(), set()
        text_ptr = ctypes.c_void_p()
        text_len = ctypes.c_uint32()
        if not advapi.ConvertSecurityDescriptorToStringSecurityDescriptorW(
            descriptor, 1, 5, ctypes.byref(text_ptr), ctypes.byref(text_len),
        ):
            return False, set(), set()
        try:
            sddl = ctypes.wstring_at(text_ptr.value, text_len.value)
        finally:
            kernel32.LocalFree(text_ptr)
        dacl_at = sddl.find("D:")
        if dacl_at < 0:
            return False, set(), set()
        owner_match = re.match(r"O:([A-Za-z0-9-]+)(?:G:|D:)", sddl)
        owner_sid = _SDDL_SID_ALIASES.get(owner_match.group(1), owner_match.group(1)) if owner_match else None
        owner_ok = owner_sid == sid
        control, sep, aces = sddl[dacl_at + 2:].partition("(")
        if not sep:
            return False, set(), set()
        acl_entries = re.findall(r"\(([^()]*)\)", "(" + aces)
        current_full = False
        untrusted_allow: set[str] = set()
        untrusted_deny: set[str] = set()
        trusted_only = True
        for entry in acl_entries:
            ace_type, flags, rights, _object, _inherit, ace_sid = entry.split(";")
            normalized = _SDDL_SID_ALIASES.get(ace_sid, ace_sid)
            inheritance_ok = (
                "OI" in flags and "CI" in flags
                if require_container_inheritance
                else True
            )
            if ace_type == "A" and normalized == sid and inheritance_ok and rights in ("FA", "GA", "0x1f01ff", "F"):
                current_full = True
            elif ace_type == "A" and normalized in _TRUSTED_WINDOWS_SIDS:
                pass
            elif ace_type == "A":
                untrusted_allow.add(normalized)
                trusted_only = False
            else:
                if normalized not in _TRUSTED_WINDOWS_SIDS:
                    untrusted_deny.add(normalized)
                trusted_only = False
        strict = (
            owner_ok and "P" in control and current_full
            and not untrusted_allow and not untrusted_deny and trusted_only
        )
        return strict, untrusted_allow, untrusted_deny
    finally:
        if descriptor.value:
            kernel32.LocalFree(descriptor)


def _windows_dacl_is_strict(
    path: Path, sid: str, *, require_container_inheritance: bool = True
) -> bool:
    """Read the DACL without rewriting an already strict current-user ACL."""
    strict, _allow, _deny = _windows_dacl_state(
        path, sid, require_container_inheritance=require_container_inheritance
    )
    return strict


def _restrict_acl(path: Path) -> None:
    if os.name == "nt":
        current_sid = _windows_sid()
        strict, untrusted_allow, untrusted_deny = _windows_dacl_state(path, current_sid)
        if strict:
            return
        icacls = Path(r"C:\Windows\System32\icacls.exe")
        arguments = [str(icacls), str(path), "/inheritance:r"]
        if untrusted_allow:
            arguments.extend(["/remove:g", *[f"*{value}" for value in sorted(untrusted_allow)]])
        if untrusted_deny:
            arguments.extend(["/remove:d", *[f"*{value}" for value in sorted(untrusted_deny)]])
        arguments.extend(["/grant:r", f"*{current_sid}:(OI)(CI)F"])
        try:
            owner_completed = subprocess.run(
                [str(icacls), str(path), "/setowner", f"*{current_sid}"],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                timeout=10.0, check=False, shell=False,
            )
            completed = subprocess.run(
                arguments,
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                timeout=10.0, check=False, shell=False,
            )
        except Exception as exc:
            raise StateSecurityError("acl") from exc
        if (
            owner_completed.returncode != 0
            or completed.returncode != 0
            or not _windows_dacl_is_strict(path, current_sid)
        ):
            raise StateSecurityError("acl")
    else:
        try:
            if os.stat(path).st_mode & 0o077 == 0:
                return
        except OSError as exc:
            raise StateSecurityError("acl") from exc
        try:
            os.chmod(path, 0o700)
        except OSError as exc:
            raise StateSecurityError("acl") from exc


def _restrict_file_acl(path: Path) -> None:
    """Require a single regular file to allow only the current user."""
    if os.name != "nt":
        try:
            if os.lstat(path).st_mode & 0o077 == 0:
                return
            os.chmod(path, 0o600)
            return
        except OSError as exc:
            raise StateSecurityError("acl") from exc
    current_sid = _windows_sid()
    strict, untrusted_allow, untrusted_deny = _windows_dacl_state(
        path, current_sid, require_container_inheritance=False
    )
    if strict:
        return
    icacls = Path(r"C:\Windows\System32\icacls.exe")
    arguments = [str(icacls), str(path), "/inheritance:r"]
    if untrusted_allow:
        arguments.extend(["/remove:g", *[f"*{value}" for value in sorted(untrusted_allow)]])
    if untrusted_deny:
        arguments.extend(["/remove:d", *[f"*{value}" for value in sorted(untrusted_deny)]])
    arguments.extend(["/grant:r", f"*{current_sid}:F"])
    try:
        owner_completed = subprocess.run(
            [str(icacls), str(path), "/setowner", f"*{current_sid}"],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            timeout=10.0, check=False, shell=False,
        )
        completed = subprocess.run(
            arguments,
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            timeout=10.0, check=False, shell=False,
        )
    except Exception as exc:
        raise StateSecurityError("acl") from exc
    if (
        owner_completed.returncode != 0
        or completed.returncode != 0
        or not _windows_dacl_is_strict(path, current_sid, require_container_inheritance=False)
    ):
        raise StateSecurityError("acl")


class SecureStateRoot:
    """One production state root. Tests inject a dedicated temporary root."""

    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self._secured: set[Path] = set()
        self._ensure_directory(self.root)
        for name in ("auth", "locks", "intents", "intent-history"):
            self._ensure_directory(self.root / name)

    _DIRECTORIES = frozenset({
        "auth", "locks", "intents", "intent-history", "legacy-quarantine",
        "legacy-quarantine/active", "legacy-quarantine/history",
        "legacy-quarantine/audit", "intents/.locators",
        "intents/.journals",
        "auth/trust-consumption",
    })

    def _ensure_directory(self, path: Path) -> None:
        try:
            relative = path.relative_to(self.root).as_posix()
        except ValueError as exc:
            raise StateSecurityError("directory scope") from exc
        if path != self.root and relative not in self._DIRECTORIES:
            raise StateSecurityError("directory scope")
        if _is_linklike(path):
            raise StateSecurityError("link or reparse")
        try:
            if not path.exists():
                if path == self.root:
                    path.mkdir(mode=0o700, parents=True)
                else:
                    path.mkdir(mode=0o700)
            if not path.is_dir() or _is_linklike(path):
                raise StateSecurityError("not a directory")
            if path not in self._secured:
                _restrict_acl(path)
                self._secured.add(path)
        except StateSecurityError:
            raise
        except OSError as exc:
            raise StateSecurityError("directory") from exc

    def directory(self, name: str) -> Path:
        if name not in self._DIRECTORIES:
            raise StateSecurityError("directory scope")
        current = self.root
        for part in name.split("/"):
            current = current / part
            self._ensure_directory(current)
        return current

    @staticmethod
    def _assert_file(path: Path) -> None:
        if _is_linklike(path) or not path.exists() or not path.is_file():
            raise StateSecurityError("unsafe file")
        try:
            if os.lstat(path).st_nlink != 1:
                raise StateSecurityError("hard-link alias")
        except StateSecurityError:
            raise
        except OSError as exc:
            raise StateSecurityError("unsafe file") from exc

    def atomic_json(self, directory: str, name: str, value: dict[str, Any]) -> Path:
        if re.fullmatch(r"[A-Za-z0-9._-]{1,160}", name) is None:
            raise StateSecurityError("filename")
        folder = self.directory(directory)
        target = folder / name
        if target.exists():
            self._assert_file(target)
        payload = json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("ascii") + b"\n"
        temp = folder / f".{name}.{secrets.token_hex(8)}.tmp"
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
        descriptor: int | None = None
        try:
            if _is_linklike(target):
                raise StateSecurityError("link or reparse")
            descriptor = os.open(temp, flags, 0o600)
            with os.fdopen(descriptor, "wb", closefd=True) as stream:
                descriptor = None
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            if _is_linklike(target):
                raise StateSecurityError("link or reparse")
            os.replace(temp, target)
            self._assert_file(target)
            if os.name != "nt":
                dfd = os.open(folder, os.O_RDONLY)
                try:
                    os.fsync(dfd)
                finally:
                    os.close(dfd)
            return target
        except StateSecurityError:
            try:
                temp.unlink(missing_ok=True)
            except OSError:
                pass
            raise
        except Exception as exc:
            if descriptor is not None:
                try:
                    os.close(descriptor)
                except OSError:
                    pass
            try:
                temp.unlink(missing_ok=True)
            except OSError:
                pass
            raise StateSecurityError("atomic write") from exc

    def atomic_json_v1(self, directory: str, name: str, value: dict[str, Any]) -> Path:
        """Atomically commit exact canonical UTF-8 JSON V1 bytes without a trailing newline."""
        payload = json.dumps(
            value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
        return self.atomic_bytes(directory, name, payload)

    @staticmethod
    def _sync_directory(folder: Path) -> None:
        if os.name == "nt":
            return
        dfd = os.open(folder, os.O_RDONLY)
        try:
            os.fsync(dfd)
        finally:
            os.close(dfd)

    def atomic_bytes(self, directory: str, name: str, payload: bytes) -> Path:
        """Durably replace one regular file with exact caller-supplied bytes."""
        if type(payload) is not bytes or re.fullmatch(r"[A-Za-z0-9._-]{1,160}", name) is None:
            raise StateSecurityError("atomic bytes input")
        folder = self.directory(directory)
        target = folder / name
        if _is_linklike(target):
            raise StateSecurityError("link or reparse")
        if target.exists():
            self._assert_file(target)
        temp = folder / f".{name}.{secrets.token_hex(8)}.tmp"
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
        descriptor: int | None = None
        try:
            descriptor = os.open(temp, flags, 0o600)
            with os.fdopen(descriptor, "wb", closefd=True) as stream:
                descriptor = None
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            _restrict_file_acl(temp)
            self._assert_file(temp)
            if _is_linklike(target):
                raise StateSecurityError("link or reparse")
            os.replace(temp, target)
            self._assert_file(target)
            self._sync_directory(folder)
            return target
        except StateSecurityError:
            try:
                temp.unlink(missing_ok=True)
            except OSError:
                pass
            raise
        except Exception as exc:
            if descriptor is not None:
                try:
                    os.close(descriptor)
                except OSError:
                    pass
            try:
                temp.unlink(missing_ok=True)
            except OSError:
                pass
            raise StateSecurityError("atomic bytes") from exc

    def read_json(self, directory: str, name: str, max_bytes: int = 131072) -> dict[str, Any] | None:
        if re.fullmatch(r"[A-Za-z0-9._-]{1,160}", name) is None:
            raise StateSecurityError("filename")
        folder = self.directory(directory)
        path = folder / name
        if not path.exists():
            return None
        self._assert_file(path)
        flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
        try:
            descriptor = os.open(path, flags)
            with os.fdopen(descriptor, "rb", closefd=True) as stream:
                data = stream.read(max_bytes + 1)
            self._assert_file(path)
            if len(data) > max_bytes:
                raise StateSecurityError("file size")
            value = json.loads(data.decode("ascii"))
            if not isinstance(value, dict):
                raise StateSecurityError("json type")
            return value
        except StateSecurityError:
            raise
        except Exception as exc:
            raise StateSecurityError("json read") from exc

    def atomic_bytes_new(self, directory: str, name: str, payload: bytes) -> Path:
        if type(payload) is not bytes or re.fullmatch(r"[A-Za-z0-9._-]{1,160}", name) is None:
            raise StateSecurityError("filename")
        folder = self.directory(directory)
        target = folder / name
        if _is_linklike(target) or target.exists():
            raise StateSecurityError("exclusive target exists")
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
        descriptor: int | None = None
        created = False
        try:
            descriptor = os.open(target, flags, 0o600)
            created = True
            with os.fdopen(descriptor, "wb", closefd=True) as stream:
                descriptor = None
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            _restrict_file_acl(target)
            self._assert_file(target)
            self._sync_directory(folder)
            return target
        except Exception as exc:
            if descriptor is not None:
                os.close(descriptor)
            if created:
                try:
                    target.unlink(missing_ok=True)
                except OSError:
                    pass
            raise StateSecurityError("binary write") from exc

    def read_bytes(self, directory: str, name: str, max_bytes: int = 4096) -> bytes | None:
        if re.fullmatch(r"[A-Za-z0-9._-]{1,160}", name) is None:
            raise StateSecurityError("filename")
        folder = self.directory(directory)
        path = folder / name
        if not path.exists():
            return None
        self._assert_file(path)
        flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
        try:
            descriptor = os.open(path, flags)
            with os.fdopen(descriptor, "rb", closefd=True) as stream:
                data = stream.read(max_bytes + 1)
            if len(data) > max_bytes:
                raise StateSecurityError("file size")
            return data
        except StateSecurityError:
            raise
        except Exception as exc:
            raise StateSecurityError("binary read") from exc

    def archive(self, source_directory: str, name: str, target_directory: str, target_name: str) -> Path:
        source = self.directory(source_directory) / name
        self._assert_file(source)
        target = self.directory(target_directory) / target_name
        if _is_linklike(target):
            raise StateSecurityError("link or reparse")
        try:
            os.replace(source, target)
            self._assert_file(target)
            return target
        except Exception as exc:
            raise StateSecurityError("archive") from exc

    def remove_file(self, directory: str, name: str) -> None:
        """Remove only a validated regular file below an allowed state directory."""
        if re.fullmatch(r"[A-Za-z0-9_.-]{1,160}", name) is None:
            raise StateSecurityError("filename")
        folder = self.directory(directory)
        path = folder / name
        self._assert_file(path)
        try:
            if _is_linklike(path):
                raise StateSecurityError("link or reparse")
            os.unlink(path)
            if os.name != "nt":
                dfd = os.open(folder, os.O_RDONLY)
                try:
                    os.fsync(dfd)
                finally:
                    os.close(dfd)
        except StateSecurityError:
            raise
        except Exception as exc:
            raise StateSecurityError("remove") from exc


def default_state_root() -> Path:
    """Resolve the user's known LocalAppData folder; production exposes no override option."""
    if os.name == "nt":
        import ctypes
        buffer = ctypes.create_unicode_buffer(32768)
        # CSIDL_LOCAL_APPDATA = 0x001c. Environment variables do not select this folder.
        result = ctypes.windll.shell32.SHGetFolderPathW(None, 0x001C, None, 0, buffer)
        if int(result) != 0:
            raise StateSecurityError("known folder")
        return Path(buffer.value) / "AdbFlow" / "phase1"
    return Path.home() / ".local" / "state" / "adbflow" / "phase1"

