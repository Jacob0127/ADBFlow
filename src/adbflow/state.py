"""Current-user local state storage with root-safe atomic secret-free JSON primitives."""

from __future__ import annotations

import json
import os
import re
import secrets
import stat
import subprocess
from pathlib import Path
from typing import Any


class StateSecurityError(Exception):
    """A fixed failure signal; filesystem and exception text is never exposed."""


_SID_RE = re.compile(r"S-1-[0-9-]+")
_SID_CACHE: str | None = None
_KEY = r"[0-9a-f]{64}"
_UUID4 = (
    r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}"
)
_HISTORY_TOKEN = r"(?:aborted|rejected|mismatch|verified|local-disposition-recorded)"
_NAME_RULES = {
    "auth": re.compile(rf"^(?:{_KEY}\.json|open-approval\.key)$"),
    "locks": re.compile(rf"^{_KEY}\.lock$"),
    "intents": re.compile(rf"^{_KEY}\.json$"),
    "intent-history": re.compile(rf"^{_UUID4}\.{_HISTORY_TOKEN}\.json$"),
}


def _is_linklike(path: Path) -> bool:
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        return False
    except OSError as exc:
        raise StateSecurityError("link inspection") from exc
    if stat.S_ISLNK(info.st_mode):
        return True
    attributes = getattr(info, "st_file_attributes", 0)
    return bool(attributes & 0x0400)  # FILE_ATTRIBUTE_REPARSE_POINT


def _windows_sid() -> str:
    global _SID_CACHE
    if _SID_CACHE is not None:
        return _SID_CACHE
    whoami = Path(r"C:\Windows\System32\whoami.exe")
    try:
        completed = subprocess.run(
            [str(whoami), "/user", "/fo", "csv", "/nh"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=5.0,
            check=False,
            shell=False,
        )
    except Exception as exc:
        raise StateSecurityError("identity") from exc
    match = _SID_RE.search(completed.stdout.decode("ascii", errors="ignore"))
    if match is None:
        raise StateSecurityError("identity")
    _SID_CACHE = match.group(0)
    return _SID_CACHE


def _restrict_acl(path: Path) -> None:
    if os.name == "nt":
        icacls = Path(r"C:\Windows\System32\icacls.exe")
        try:
            completed = subprocess.run(
                [
                    str(icacls),
                    str(path),
                    "/inheritance:r",
                    "/grant:r",
                    f"*{_windows_sid()}:(OI)(CI)F",
                ],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=10.0,
                check=False,
                shell=False,
            )
        except Exception as exc:
            raise StateSecurityError("acl") from exc
        if completed.returncode != 0:
            raise StateSecurityError("acl")
    else:
        try:
            os.chmod(path, 0o700)
        except OSError as exc:
            raise StateSecurityError("acl") from exc


class SecureStateRoot:
    """One production state root. Tests inject a dedicated temporary root."""

    def __init__(self, root: Path) -> None:
        requested = Path(root)
        if _is_linklike(requested):
            raise StateSecurityError("root link or reparse")
        try:
            resolved = requested.resolve(strict=False)
        except OSError as exc:
            raise StateSecurityError("root resolution") from exc
        if resolved != requested.absolute():
            raise StateSecurityError("root redirected")
        self.root = resolved
        self._secured: set[Path] = set()
        self._ensure_directory(self.root)
        for name in ("auth", "locks", "intents", "intent-history"):
            self._ensure_directory(self.root / name)

    def _within(self, path: Path) -> bool:
        try:
            candidate = path.resolve(strict=False)
            base = self.root.resolve(strict=False)
        except OSError as exc:
            raise StateSecurityError("path resolution") from exc
        return candidate == base or base in candidate.parents

    def _reject_redirect(self, path: Path) -> None:
        if _is_linklike(path):
            raise StateSecurityError("link or reparse")
        if not self._within(path):
            raise StateSecurityError("path outside root")

    def _ensure_directory(self, path: Path) -> None:
        if path != self.root and path.parent != self.root:
            raise StateSecurityError("directory scope")
        self._reject_redirect(path)
        try:
            if not path.exists():
                if path == self.root:
                    path.mkdir(mode=0o700, parents=True)
                else:
                    path.mkdir(mode=0o700)
            self._reject_redirect(path)
            if not path.is_dir():
                raise StateSecurityError("not a directory")
            if path not in self._secured:
                _restrict_acl(path)
                self._secured.add(path)
        except StateSecurityError:
            raise
        except OSError as exc:
            raise StateSecurityError("directory") from exc

    def directory(self, name: str) -> Path:
        if name not in _NAME_RULES:
            raise StateSecurityError("directory scope")
        path = self.root / name
        self._ensure_directory(path)
        return path

    @staticmethod
    def _validate_name(directory: str, name: str) -> None:
        rule = _NAME_RULES.get(directory)
        if rule is None or not isinstance(name, str) or rule.fullmatch(name) is None:
            raise StateSecurityError("filename")

    def _path(self, directory: str, name: str) -> tuple[Path, Path]:
        self._validate_name(directory, name)
        folder = self.directory(directory)
        target = folder / name
        self._reject_redirect(target)
        return folder, target

    def _assert_file(self, path: Path) -> None:
        self._reject_redirect(path)
        try:
            info = os.lstat(path)
        except OSError as exc:
            raise StateSecurityError("unsafe file") from exc
        if not stat.S_ISREG(info.st_mode):
            raise StateSecurityError("unsafe file")

    def _assert_absent(self, path: Path) -> None:
        self._reject_redirect(path)
        try:
            os.lstat(path)
        except FileNotFoundError:
            return
        except OSError as exc:
            raise StateSecurityError("file presence") from exc
        raise StateSecurityError("target exists")

    def lock_path(self, device_key: str) -> Path:
        """Return the only legal lock path after fresh root/reparse validation."""
        if not isinstance(device_key, str) or re.fullmatch(_KEY, device_key) is None:
            raise StateSecurityError("lock key")
        name = f"{device_key}.lock"
        _folder, target = self._path("locks", name)
        try:
            os.lstat(target)
        except FileNotFoundError:
            return target
        except OSError as exc:
            raise StateSecurityError("lock path") from exc
        self._assert_file(target)
        return target

    @staticmethod
    def _fsync_directory(folder: Path) -> None:
        if os.name == "nt":
            return
        descriptor: int | None = None
        try:
            descriptor = os.open(folder, os.O_RDONLY)
            os.fsync(descriptor)
        except OSError as exc:
            raise StateSecurityError("directory fsync") from exc
        finally:
            if descriptor is not None:
                try:
                    os.close(descriptor)
                except OSError:
                    pass

    @staticmethod
    def _json_bytes(value: dict[str, Any]) -> bytes:
        try:
            return json.dumps(
                value, ensure_ascii=True, sort_keys=True, separators=(",", ":")
            ).encode("ascii") + b"\n"
        except Exception as exc:
            raise StateSecurityError("json serialization") from exc

    def atomic_json(self, directory: str, name: str, value: dict[str, Any]) -> Path:
        if not isinstance(value, dict):
            raise StateSecurityError("json type")
        folder, target = self._path(directory, name)
        payload = self._json_bytes(value)
        if target.exists() or _is_linklike(target):
            self._assert_file(target)
        self._reject_redirect(target)
        temp = folder / f".{name}.{secrets.token_hex(8)}.tmp"
        flags = (
            os.O_WRONLY
            | os.O_CREAT
            | os.O_EXCL
            | getattr(os, "O_BINARY", 0)
            | getattr(os, "O_NOFOLLOW", 0)
        )
        descriptor: int | None = None
        try:
            self._assert_absent(temp)
            descriptor = os.open(temp, flags, 0o600)
            with os.fdopen(descriptor, "wb", closefd=True) as stream:
                descriptor = None
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            self._assert_file(temp)
            self._reject_redirect(target)
            if _is_linklike(target):
                raise StateSecurityError("link or reparse")
            os.replace(temp, target)
            self._assert_file(target)
            self._fsync_directory(folder)
            return target
        except StateSecurityError:
            if descriptor is not None:
                try:
                    os.close(descriptor)
                except OSError:
                    pass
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
                if not _is_linklike(temp):
                    temp.unlink(missing_ok=True)
            except OSError:
                pass
            raise StateSecurityError("atomic write") from exc

    def read_json(
        self, directory: str, name: str, max_bytes: int = 131072
    ) -> dict[str, Any] | None:
        folder, path = self._path(directory, name)
        try:
            os.lstat(path)
        except FileNotFoundError:
            return None
        except OSError as exc:
            raise StateSecurityError("file presence") from exc
        self._assert_file(path)
        flags = (
            os.O_RDONLY
            | getattr(os, "O_BINARY", 0)
            | getattr(os, "O_NOFOLLOW", 0)
        )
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
        if not isinstance(payload, bytes):
            raise StateSecurityError("binary type")
        folder, target = self._path(directory, name)
        self._assert_absent(target)
        temp = folder / f".{name}.{secrets.token_hex(8)}.tmp"
        flags = (
            os.O_WRONLY
            | os.O_CREAT
            | os.O_EXCL
            | getattr(os, "O_BINARY", 0)
            | getattr(os, "O_NOFOLLOW", 0)
        )
        descriptor: int | None = None
        try:
            descriptor = os.open(temp, flags, 0o600)
            with os.fdopen(descriptor, "wb", closefd=True) as stream:
                descriptor = None
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            self._assert_file(temp)
            self._assert_absent(target)
            os.rename(temp, target)
            self._assert_file(target)
            self._fsync_directory(folder)
            return target
        except StateSecurityError:
            if descriptor is not None:
                try:
                    os.close(descriptor)
                except OSError:
                    pass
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
            raise StateSecurityError("binary write") from exc

    def read_bytes(
        self, directory: str, name: str, max_bytes: int = 4096
    ) -> bytes | None:
        folder, path = self._path(directory, name)
        try:
            os.lstat(path)
        except FileNotFoundError:
            return None
        except OSError as exc:
            raise StateSecurityError("file presence") from exc
        self._assert_file(path)
        flags = (
            os.O_RDONLY
            | getattr(os, "O_BINARY", 0)
            | getattr(os, "O_NOFOLLOW", 0)
        )
        try:
            descriptor = os.open(path, flags)
            with os.fdopen(descriptor, "rb", closefd=True) as stream:
                data = stream.read(max_bytes + 1)
            self._assert_file(path)
            if len(data) > max_bytes:
                raise StateSecurityError("file size")
            return data
        except StateSecurityError:
            raise
        except Exception as exc:
            raise StateSecurityError("binary read") from exc

    def archive(
        self, source_directory: str, name: str, target_directory: str, target_name: str
    ) -> Path:
        source_folder, source = self._path(source_directory, name)
        target_folder, target = self._path(target_directory, target_name)
        self._assert_file(source)
        self._assert_absent(target)
        self._reject_redirect(source)
        self._reject_redirect(target)
        try:
            os.rename(source, target)
            self._assert_file(target)
            try:
                os.lstat(source)
            except FileNotFoundError:
                pass
            else:
                raise StateSecurityError("archive source remains")
            self._fsync_directory(source_folder)
            if target_folder != source_folder:
                self._fsync_directory(target_folder)
            return target
        except StateSecurityError:
            raise
        except Exception as exc:
            raise StateSecurityError("archive") from exc

    def remove_file(
        self, directory: str, name: str, *, expected: bytes | None = None
    ) -> None:
        folder, path = self._path(directory, name)
        self._assert_file(path)
        if expected is not None:
            current = self.read_bytes(directory, name, max_bytes=max(len(expected), 4096))
            if current != expected:
                raise StateSecurityError("file changed")
        self._reject_redirect(path)
        try:
            os.unlink(path)
            try:
                os.lstat(path)
            except FileNotFoundError:
                pass
            else:
                raise StateSecurityError("file remains")
            self._fsync_directory(folder)
        except StateSecurityError:
            raise
        except Exception as exc:
            raise StateSecurityError("file removal") from exc


def default_state_root() -> Path:
    """Resolve the user's known LocalAppData folder; production exposes no override option."""
    if os.name == "nt":
        import ctypes

        buffer = ctypes.create_unicode_buffer(32768)
        # CSIDL_LOCAL_APPDATA = 0x0014. This known folder is selected without environment variables.
        result = ctypes.windll.shell32.SHGetFolderPathW(
            None, 0x001C, None, 0, buffer
        )
        if int(result) != 0:
            raise StateSecurityError("known folder")
        return Path(buffer.value) / "AdbFlow" / "phase1"
    return Path.home() / ".local" / "state" / "adbflow" / "phase1"
