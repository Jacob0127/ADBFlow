"""Current-user local state with an OS-pinned canonical root and no-follow primitives."""

from __future__ import annotations

import contextlib
import ctypes
import json
import os
import re
import secrets
import stat
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator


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
_DIRECTORY_NAMES = ("auth", "locks", "intents", "intent-history")
_REPARSE_ATTRIBUTE = 0x0400
_DIRECTORY_ATTRIBUTE = 0x0010
_OPEN_REPARSE_POINT = 0x00200000
_BACKUP_SEMANTICS = 0x02000000
_FILE_ATTRIBUTE_NORMAL = 0x00000080
_SHARE_ALL = 0x00000007
_GENERIC_READ = 0x80000000
_GENERIC_WRITE = 0x40000000
_FILE_READ_ATTRIBUTES = 0x00000080
_OPEN_EXISTING = 3
_CREATE_NEW = 1
_INVALID_HANDLE = ctypes.c_void_p(-1).value


@dataclass(frozen=True)
class _Identity:
    device: int
    inode: int


if os.name == "nt":
    import msvcrt
    from ctypes import wintypes

    class _ByHandleFileInformation(ctypes.Structure):
        _fields_ = [
            ("dwFileAttributes", wintypes.DWORD),
            ("ftCreationTime", wintypes.FILETIME),
            ("ftLastAccessTime", wintypes.FILETIME),
            ("ftLastWriteTime", wintypes.FILETIME),
            ("dwVolumeSerialNumber", wintypes.DWORD),
            ("nFileSizeHigh", wintypes.DWORD),
            ("nFileSizeLow", wintypes.DWORD),
            ("nNumberOfLinks", wintypes.DWORD),
            ("nFileIndexHigh", wintypes.DWORD),
            ("nFileIndexLow", wintypes.DWORD),
        ]

    _KERNEL32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _KERNEL32.CreateFileW.argtypes = (
        ctypes.c_wchar_p,
        ctypes.c_uint32,
        ctypes.c_uint32,
        ctypes.c_void_p,
        ctypes.c_uint32,
        ctypes.c_uint32,
        ctypes.c_void_p,
    )
    _KERNEL32.CreateFileW.restype = ctypes.c_void_p
    _KERNEL32.GetFileInformationByHandle.argtypes = (
        ctypes.c_void_p,
        ctypes.POINTER(_ByHandleFileInformation),
    )
    _KERNEL32.GetFileInformationByHandle.restype = ctypes.c_int
    _KERNEL32.CloseHandle.argtypes = (ctypes.c_void_p,)
    _KERNEL32.CloseHandle.restype = ctypes.c_int

    class _UnicodeString(ctypes.Structure):
        _fields_ = [
            ("Length", wintypes.USHORT),
            ("MaximumLength", wintypes.USHORT),
            ("Buffer", wintypes.LPWSTR),
        ]

    class _ObjectAttributes(ctypes.Structure):
        _fields_ = [
            ("Length", wintypes.ULONG),
            ("RootDirectory", wintypes.HANDLE),
            ("ObjectName", ctypes.POINTER(_UnicodeString)),
            ("Attributes", wintypes.ULONG),
            ("SecurityDescriptor", ctypes.c_void_p),
            ("SecurityQualityOfService", ctypes.c_void_p),
        ]

    class _IoStatusBlock(ctypes.Structure):
        _fields_ = [
            ("StatusOrPointer", ctypes.c_void_p),
            ("Information", ctypes.c_size_t),
        ]

    class _FileRenameInformation(ctypes.Structure):
        _fields_ = [
            ("ReplaceIfExists", wintypes.BOOLEAN),
            ("RootDirectory", wintypes.HANDLE),
            ("FileNameLength", wintypes.ULONG),
            ("FileName", ctypes.c_wchar * 1),
        ]

    class _FileDirectoryInformation(ctypes.Structure):
        _fields_ = [
            ("NextEntryOffset", wintypes.ULONG),
            ("FileIndex", wintypes.ULONG),
            ("CreationTime", ctypes.c_int64),
            ("LastAccessTime", ctypes.c_int64),
            ("LastWriteTime", ctypes.c_int64),
            ("ChangeTime", ctypes.c_int64),
            ("EndOfFile", ctypes.c_int64),
            ("AllocationSize", ctypes.c_int64),
            ("FileAttributes", wintypes.ULONG),
            ("FileNameLength", wintypes.ULONG),
            ("FileName", ctypes.c_wchar * 1),
        ]

    _NTDLL = ctypes.WinDLL("ntdll", use_last_error=True)
    _NTDLL.NtCreateFile.argtypes = (
        ctypes.POINTER(wintypes.HANDLE),
        wintypes.ULONG,
        ctypes.POINTER(_ObjectAttributes),
        ctypes.POINTER(_IoStatusBlock),
        ctypes.c_void_p,
        wintypes.ULONG,
        wintypes.ULONG,
        wintypes.ULONG,
        wintypes.ULONG,
        ctypes.c_void_p,
        wintypes.ULONG,
    )
    _NTDLL.NtCreateFile.restype = ctypes.c_int32
    _NTDLL.NtSetInformationFile.argtypes = (
        wintypes.HANDLE,
        ctypes.POINTER(_IoStatusBlock),
        ctypes.c_void_p,
        wintypes.ULONG,
        wintypes.ULONG,
    )
    _NTDLL.NtSetInformationFile.restype = ctypes.c_int32
    _NTDLL.NtClose.argtypes = (wintypes.HANDLE,)
    _NTDLL.NtClose.restype = ctypes.c_int32
    _NTDLL.NtQueryDirectoryFile.argtypes = (
        wintypes.HANDLE,
        wintypes.HANDLE,
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.POINTER(_IoStatusBlock),
        ctypes.c_void_p,
        wintypes.ULONG,
        wintypes.ULONG,
        wintypes.BOOLEAN,
        ctypes.POINTER(_UnicodeString),
        wintypes.BOOLEAN,
    )
    _NTDLL.NtQueryDirectoryFile.restype = ctypes.c_int32

    _NT_SUCCESS = 0
    _NT_OBJECT_NAME_COLLISION = ctypes.c_int32(0xC0000035).value
    _NT_OBJECT_NAME_NOT_FOUND = ctypes.c_int32(0xC0000034).value
    _NT_SHARING_VIOLATION = ctypes.c_int32(0xC0000043).value
    _NT_ACCESS_DENIED = ctypes.c_int32(0xC0000022).value
    _NT_DELETE_PENDING = ctypes.c_int32(0xC0000056).value
    _NT_SYNCHRONOUS_IO_NONALERT = 0x00000020
    _NT_FILE_OPEN_REPARSE_POINT = 0x00200000
    _NT_FILE_OPEN = 1
    _NT_FILE_CREATE = 2
    _NT_FILE_OPEN_IF = 3
    _NT_FILE_CREATED = 2
    _NT_FILE_OPENED = 1
    _NT_FILE_RENAME_INFORMATION = 10
    _NT_FILE_DISPOSITION_INFORMATION = 13
    _NT_FILE_DIRECTORY_INFORMATION = 1
    _NT_DELETE = 0x00010000
    _NT_SYNCHRONIZE = 0x00100000
    _NT_FILE_READ_ATTRIBUTES = 0x00000080
    _NT_FILE_LIST_DIRECTORY = 0x00000001
    _NT_FILE_DIRECTORY_FILE = 0x00000001
    _NT_NO_MORE_FILES = ctypes.c_int32(0x80000006).value

    def _nt_object(root_handle: int, name: str):
        buffer = ctypes.create_unicode_buffer(name)
        unicode_name = _UnicodeString(
            len(name) * 2,
            (len(name) + 1) * 2,
            ctypes.cast(buffer, wintypes.LPWSTR),
        )
        attributes = _ObjectAttributes()
        attributes.Length = ctypes.sizeof(_ObjectAttributes)
        attributes.RootDirectory = ctypes.c_void_p(root_handle)
        attributes.ObjectName = ctypes.pointer(unicode_name)
        attributes.Attributes = 0x00000040  # OBJ_CASE_INSENSITIVE
        return attributes, unicode_name, buffer

    def _nt_create_relative(
        root_handle: int,
        name: str,
        *,
        access: int,
        share: int,
        disposition: int,
        create_file: bool,
        directory: bool = False,
    ) -> tuple[int | None, int, int]:
        attributes, unicode_name, buffer = _nt_object(root_handle, name)
        io_status = _IoStatusBlock()
        handle = wintypes.HANDLE()
        status = _NTDLL.NtCreateFile(
            ctypes.byref(handle),
            access,
            ctypes.byref(attributes),
            ctypes.byref(io_status),
            None,
            _FILE_ATTRIBUTE_NORMAL if create_file else 0,
            share,
            disposition,
            _NT_SYNCHRONOUS_IO_NONALERT
            | _NT_FILE_OPEN_REPARSE_POINT
            | (_NT_FILE_DIRECTORY_FILE if directory else 0),
            None,
            0,
        )
        # Keep the Python objects alive through the native call.
        _keepalive = (attributes, unicode_name, buffer, io_status)
        del _keepalive
        if status < 0:
            return None, int(status), int(io_status.Information)
        return int(handle.value), int(status), int(io_status.Information)

    def _windows_close_native(handle: int) -> None:
        _NTDLL.NtClose(ctypes.c_void_p(handle))

    def _windows_probe_relative(root_handle: int, name: str) -> _WindowsEntryStat | None:
        handle, status, _information = _nt_create_relative(
            root_handle,
            name,
            access=_NT_FILE_READ_ATTRIBUTES | _NT_SYNCHRONIZE,
            share=_SHARE_ALL,
            disposition=_NT_FILE_OPEN,
            create_file=False,
        )
        if handle is None:
            if status == _NT_OBJECT_NAME_NOT_FOUND:
                return None
            raise StateSecurityError("file presence") from OSError(status, "NtCreateFile")
        try:
            information = _windows_handle_information(handle)
        except StateSecurityError:
            _windows_close_native(handle)
            raise
        attributes = int(information.dwFileAttributes)
        size = (int(information.nFileSizeHigh) << 32) | int(information.nFileSizeLow)
        _windows_close_native(handle)
        mode = (
            stat.S_IFLNK
            if attributes & _REPARSE_ATTRIBUTE
            else stat.S_IFDIR
            if attributes & _DIRECTORY_ATTRIBUTE
            else stat.S_IFREG
        )
        return _WindowsEntryStat(
            st_mode=mode,
            st_file_attributes=attributes,
            st_size=size,
            st_ino=_windows_identity(information).inode,
        )

    def _windows_query_directory_handle(handle: int) -> list[str]:
        entries: list[str] = []
        buffer_size = 64 * 1024
        storage = ctypes.create_string_buffer(buffer_size)
        restart_scan = True
        while True:
            io_status = _IoStatusBlock()
            status = _NTDLL.NtQueryDirectoryFile(
                ctypes.c_void_p(handle),
                None,
                None,
                None,
                ctypes.byref(io_status),
                ctypes.byref(storage),
                buffer_size,
                _NT_FILE_DIRECTORY_INFORMATION,
                False,
                None,
                restart_scan,
            )
            if status == _NT_NO_MORE_FILES:
                break
            if status < 0:
                raise StateSecurityError("directory enumeration") from OSError(
                    status, "NtQueryDirectoryFile"
                )
            restart_scan = False
            consumed = int(io_status.Information)
            if consumed <= 0:
                continue
            offset = 0
            while offset < consumed:
                address = ctypes.addressof(storage) + offset
                information = ctypes.cast(
                    address, ctypes.POINTER(_FileDirectoryInformation)
                ).contents
                name_bytes = int(information.FileNameLength)
                if name_bytes:
                    name = ctypes.wstring_at(
                        address + _FileDirectoryInformation.FileName.offset,
                        name_bytes // 2,
                    )
                    if name not in (".", "..") and name not in entries:
                        entries.append(name)
                next_offset = int(information.NextEntryOffset)
                if next_offset <= 0:
                    break
                offset += next_offset
        return sorted(entries)


def _windows_handle_information(handle: int) -> _ByHandleFileInformation:
    information = _ByHandleFileInformation()
    if not _KERNEL32.GetFileInformationByHandle(
        ctypes.c_void_p(handle), ctypes.byref(information)
    ):
        raise StateSecurityError("file identity") from OSError(
            ctypes.get_last_error(), "GetFileInformationByHandle"
        )
    return information


def _windows_close_handle(handle: int) -> None:
    _KERNEL32.CloseHandle(ctypes.c_void_p(handle))


def _windows_identity(information: _ByHandleFileInformation) -> _Identity:
    index = (int(information.nFileIndexHigh) << 32) | int(information.nFileIndexLow)
    return _Identity(int(information.dwVolumeSerialNumber), index)


def _windows_open_directory(path: Path) -> tuple[int, _Identity]:
    handle = _KERNEL32.CreateFileW(
        str(path),
        _NT_FILE_LIST_DIRECTORY | _FILE_READ_ATTRIBUTES | _NT_SYNCHRONIZE,
        _SHARE_ALL,
        None,
        _OPEN_EXISTING,
        _BACKUP_SEMANTICS | _OPEN_REPARSE_POINT,
        None,
    )
    if handle is None or handle == _INVALID_HANDLE:
        raise StateSecurityError("directory identity") from OSError(
            ctypes.get_last_error(), "CreateFileW"
        )
    numeric = int(handle)
    try:
        information = _windows_handle_information(numeric)
    except StateSecurityError:
        _windows_close_handle(numeric)
        raise
    attributes = int(information.dwFileAttributes)
    if (
        attributes & _REPARSE_ATTRIBUTE
        or not attributes & _DIRECTORY_ATTRIBUTE
    ):
        _windows_close_handle(numeric)
        raise StateSecurityError("link or reparse")
    return numeric, _windows_identity(information)


def _posix_flags(*, directory: bool = False) -> int:
    flags = os.O_RDONLY
    if directory and hasattr(os, "O_DIRECTORY"):
        flags |= os.O_DIRECTORY
    flags |= getattr(os, "O_NOFOLLOW", 0)
    return flags


def _posix_open_directory(
    path: str | Path, *, dir_fd: int | None = None
) -> tuple[int, _Identity]:
    try:
        descriptor = os.open(path, _posix_flags(directory=True), dir_fd=dir_fd)
        info = os.fstat(descriptor)
        if not stat.S_ISDIR(info.st_mode):
            os.close(descriptor)
            raise StateSecurityError("not a directory")
    except StateSecurityError:
        raise
    except OSError as exc:
        raise StateSecurityError("directory identity") from exc
    return descriptor, _Identity(int(info.st_dev), int(info.st_ino))


class _DirectoryAnchor:
    """A held OS directory handle plus its immutable file identity."""

    def __init__(self, path: Path) -> None:
        self.identity: _Identity
        self._native: int
        if os.name == "nt":
            self._native, self.identity = _windows_open_directory(path)
        else:
            self._native, self.identity = _posix_open_directory(path)
        self._closed = False

    @property
    def relative_fd(self) -> int:
        if os.name == "nt" or self._closed:
            raise StateSecurityError("directory handle")
        return self._native

    def verify(self, path: Path) -> None:
        if self._closed:
            raise StateSecurityError("directory handle closed")
        if os.name == "nt":
            handle, observed = _windows_open_directory(path)
            _windows_close_handle(handle)
        else:
            descriptor, observed = _posix_open_directory(path)
            os.close(descriptor)
        if observed != self.identity:
            raise StateSecurityError("directory identity changed")

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        try:
            if os.name == "nt":
                _windows_close_handle(self._native)
            else:
                os.close(self._native)
        except OSError:
            pass


@dataclass(frozen=True)
class _FolderView:
    path: Path
    directory: str
    dir_fd: int | None
    native_handle: int | None


@dataclass(frozen=True)
class _WindowsEntryStat:
    st_mode: int
    st_file_attributes: int
    st_size: int
    st_ino: int


def _before_lock_os_open(_device_key: str) -> None:
    """Deterministic test seam after the final lock-directory precheck."""


def _before_delete_os_unlink(_directory: str, _name: str) -> None:
    """Deterministic test seam after the final delete precheck."""


def _before_state_replace_os(
    _source_directory: str,
    _source_name: str,
    _target_directory: str,
    _target_name: str,
) -> None:
    """Deterministic test seam after the final rename precheck."""


def _after_state_replace_os(_target_directory: str, _target_name: str) -> None:
    """Deterministic test seam after the native rename/replace syscall."""


def _before_state_temp_open(_directory: str, _name: str) -> None:
    """Deterministic test seam after the final temp-create precheck."""


def _before_directory_enumerate_os(_directory: str) -> None:
    """Deterministic test seam after the final directory precheck."""


def _after_state_rollback_os(_directory: str, _name: str) -> None:
    """Deterministic test seam after a compensating rename-back syscall."""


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
    return bool(attributes & _REPARSE_ATTRIBUTE)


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
    """One production state root pinned to its originally selected OS directory identity."""

    def __init__(self, root: Path) -> None:
        requested = Path(root)
        requested_absolute = requested.absolute()
        if _is_linklike(requested_absolute):
            raise StateSecurityError("root link or reparse")
        try:
            resolved = requested_absolute.resolve(strict=False)
        except OSError as exc:
            raise StateSecurityError("root resolution") from exc
        if resolved != requested_absolute:
            raise StateSecurityError("root redirected")
        self.root = resolved
        self._anchors: dict[str, _DirectoryAnchor] = {}
        self._root_anchor: _DirectoryAnchor | None = None
        try:
            if not self.root.exists():
                self.root.mkdir(mode=0o700, parents=True)
            if _is_linklike(self.root) or not self.root.is_dir():
                raise StateSecurityError("root link or reparse")
            _restrict_acl(self.root)
            self._root_anchor = _DirectoryAnchor(self.root)
            for name in _DIRECTORY_NAMES:
                path = self.root / name
                if _is_linklike(path):
                    raise StateSecurityError("link or reparse")
                if not path.exists():
                    path.mkdir(mode=0o700)
                if _is_linklike(path) or not path.is_dir():
                    raise StateSecurityError("not a directory")
                _restrict_acl(path)
                self._anchors[name] = _DirectoryAnchor(path)
        except Exception:
            self.close()
            raise

    def close(self) -> None:
        for anchor in list(self._anchors.values()):
            anchor.close()
        self._anchors.clear()
        if self._root_anchor is not None:
            self._root_anchor.close()
            self._root_anchor = None

    def __del__(self) -> None:
        try:
            self.close()
        except Exception:
            pass

    def _verify_root_chain(self) -> None:
        if self._root_anchor is None:
            raise StateSecurityError("root handle closed")
        try:
            if self.root.resolve(strict=False) != self.root:
                raise StateSecurityError("root redirected")
        except StateSecurityError:
            raise
        except OSError as exc:
            raise StateSecurityError("root resolution") from exc
        for ancestor in self.root.parents:
            if _is_linklike(ancestor):
                raise StateSecurityError("ancestor link or reparse")
        self._root_anchor.verify(self.root)

    def _verify_directory(self, name: str) -> Path:
        if name not in _DIRECTORY_NAMES:
            raise StateSecurityError("directory scope")
        self._verify_root_chain()
        anchor = self._anchors.get(name)
        if anchor is None:
            raise StateSecurityError("directory handle missing")
        path = self.root / name
        if _is_linklike(path):
            raise StateSecurityError("link or reparse")
        anchor.verify(path)
        return path

    def directory(self, name: str) -> Path:
        return self._verify_directory(name)

    def list_directory(self, name: str) -> list[str]:
        """Enumerate one pinned state directory without absolute-Path iterdir."""
        self._verify_directory(name)
        anchor = self._anchors[name]
        if os.name == "nt":
            if self._root_anchor is None:
                raise StateSecurityError("root handle closed")
            handle, _status, _information = _nt_create_relative(
                self._root_anchor._native,
                name,
                access=_NT_FILE_LIST_DIRECTORY
                | _NT_FILE_READ_ATTRIBUTES
                | _NT_SYNCHRONIZE,
                share=_SHARE_ALL,
                disposition=_NT_FILE_OPEN,
                create_file=False,
                directory=True,
            )
            if handle is None:
                raise StateSecurityError("directory enumeration")
            try:
                information = _windows_handle_information(handle)
                attributes = int(information.dwFileAttributes)
                if (
                    attributes & _REPARSE_ATTRIBUTE
                    or not attributes & _DIRECTORY_ATTRIBUTE
                    or _windows_identity(information) != anchor.identity
                ):
                    raise StateSecurityError("directory identity changed")
                _before_directory_enumerate_os(name)
                names = _windows_query_directory_handle(handle)
            finally:
                _windows_close_native(handle)
        else:
            if self._root_anchor is None:
                raise StateSecurityError("root handle closed")
            descriptor, observed = _posix_open_directory(
                name, dir_fd=self._root_anchor.relative_fd
            )
            if observed != anchor.identity:
                os.close(descriptor)
                raise StateSecurityError("directory identity changed")
            try:
                _before_directory_enumerate_os(name)
                names = os.listdir(descriptor)
                after = os.fstat(descriptor)
                if _Identity(int(after.st_dev), int(after.st_ino)) != anchor.identity:
                    raise StateSecurityError("directory identity changed")
            except StateSecurityError:
                raise
            except OSError as exc:
                raise StateSecurityError("directory enumeration") from exc
            finally:
                os.close(descriptor)
        self._verify_root_chain()
        self._verify_directory(name)
        return sorted(names)

    def _relative_to_root(self, path: Path) -> tuple[str, ...]:
        if not path.is_absolute():
            raise StateSecurityError("path outside root")
        try:
            relative = path.relative_to(self.root)
        except (TypeError, ValueError) as exc:
            raise StateSecurityError("path outside root") from exc
        parts = relative.parts
        if any(part in ("", ".", "..") for part in parts):
            raise StateSecurityError("path outside root")
        if parts and parts[0] not in self._anchors:
            raise StateSecurityError("directory scope")
        if len(parts) > 2:
            raise StateSecurityError("path outside root")
        return parts

    def _verify_path(self, path: Path) -> tuple[str, ...]:
        parts = self._relative_to_root(path)
        self._verify_root_chain()
        if parts:
            self._verify_directory(parts[0])
            current = self.root
            for part in parts:
                current = current / part
                if _is_linklike(current):
                    raise StateSecurityError("link or reparse")
        try:
            if path.resolve(strict=False) != path:
                raise StateSecurityError("path redirected")
        except StateSecurityError:
            raise
        except OSError as exc:
            raise StateSecurityError("path resolution") from exc
        return parts

    def _reject_redirect(self, path: Path) -> None:
        self._verify_path(path)

    @staticmethod
    def _validate_name(directory: str, name: str) -> None:
        rule = _NAME_RULES.get(directory)
        if rule is None or not isinstance(name, str) or rule.fullmatch(name) is None:
            raise StateSecurityError("filename")

    def _path(self, directory: str, name: str) -> tuple[Path, Path]:
        self._validate_name(directory, name)
        folder = self._verify_directory(directory)
        target = folder / name
        self._verify_path(target)
        return folder, target

    @contextlib.contextmanager
    def _folder_view(self, name: str) -> Iterator[_FolderView]:
        folder = self._verify_directory(name)
        descriptor: int | None = None
        if os.name != "nt":
            assert self._root_anchor is not None
            descriptor, observed = _posix_open_directory(
                name, dir_fd=self._root_anchor.relative_fd
            )
            if observed != self._anchors[name].identity:
                os.close(descriptor)
                raise StateSecurityError("directory identity changed")
        native_handle = (
            self._anchors[name]._native if os.name == "nt" else None
        )
        view = _FolderView(folder, name, descriptor, native_handle)
        try:
            yield view
        finally:
            try:
                self._verify_directory(name)
            finally:
                if descriptor is not None:
                    try:
                        os.close(descriptor)
                    except OSError:
                        pass

    @staticmethod
    def _relative_name(name: str) -> str:
        if (
            not isinstance(name, str)
            or not name
            or name in (".", "..")
            or "/" in name
            or "\\" in name
            or ":" in name
            or "\x00" in name
        ):
            raise StateSecurityError("filename")
        return name

    def _entry_stat(self, view: _FolderView, name: str) -> os.stat_result | None:
        relative_name = self._relative_name(name)
        try:
            if view.native_handle is not None:
                info = _windows_probe_relative(view.native_handle, relative_name)
                if info is None:
                    return None
            elif view.dir_fd is not None:
                info = os.stat(
                    relative_name, dir_fd=view.dir_fd, follow_symlinks=False
                )
            else:
                info = os.stat(view.path / relative_name, follow_symlinks=False)
        except FileNotFoundError:
            return None
        except OSError as exc:
            raise StateSecurityError("file presence") from exc
        if stat.S_ISLNK(info.st_mode) or (
            getattr(info, "st_file_attributes", 0) & _REPARSE_ATTRIBUTE
        ):
            raise StateSecurityError("link or reparse")
        return info

    def _assert_file(self, path: Path) -> None:
        self._verify_path(path)
        try:
            info = os.stat(path, follow_symlinks=False)
        except OSError as exc:
            raise StateSecurityError("unsafe file") from exc
        if (
            stat.S_ISLNK(info.st_mode)
            or getattr(info, "st_file_attributes", 0) & _REPARSE_ATTRIBUTE
            or not stat.S_ISREG(info.st_mode)
        ):
            raise StateSecurityError("unsafe file")

    def _assert_regular(self, view: _FolderView, name: str) -> os.stat_result:
        info = self._entry_stat(view, name)
        if info is None or not stat.S_ISREG(info.st_mode):
            raise StateSecurityError("unsafe file")
        return info

    def _assert_absent_view(self, view: _FolderView, name: str) -> None:
        if self._entry_stat(view, name) is not None:
            raise StateSecurityError("target exists")

    def _assert_absent(self, path: Path) -> None:
        self._verify_path(path)
        try:
            os.stat(path, follow_symlinks=False)
        except FileNotFoundError:
            return
        except OSError as exc:
            raise StateSecurityError("file presence") from exc
        raise StateSecurityError("target exists")

    def lock_path(self, device_key: str) -> Path:
        """Validate the canonical lock entry through the pinned lock directory."""
        if not isinstance(device_key, str) or re.fullmatch(_KEY, device_key) is None:
            raise StateSecurityError("lock key")
        name = f"{device_key}.lock"
        _folder, target = self._path("locks", name)
        with self._folder_view("locks") as view:
            info = self._entry_stat(view, name)
            if info is not None and not stat.S_ISREG(info.st_mode):
                raise StateSecurityError("unsafe file")
        return target

    def _open_entry_fd(
        self,
        view: _FolderView,
        name: str,
        *,
        flags: int,
        mode: int = 0o600,
        create_new: bool = False,
        write: bool = False,
    ) -> int | None:
        relative_name = self._relative_name(name)
        if os.name == "nt":
            if view.native_handle is None:
                raise StateSecurityError("directory handle missing")
            access_mask = (
                _GENERIC_READ
                | (_GENERIC_WRITE if write or create_new else 0)
                | _NT_SYNCHRONIZE
            )
            handle, status, _information = _nt_create_relative(
                view.native_handle,
                relative_name,
                access=access_mask,
                share=_SHARE_ALL,
                disposition=_NT_FILE_CREATE if create_new else _NT_FILE_OPEN,
                create_file=create_new,
            )
            if handle is None:
                if not create_new and status == _NT_OBJECT_NAME_NOT_FOUND:
                    return None
                if status == _NT_OBJECT_NAME_COLLISION:
                    raise StateSecurityError("target exists")
                raise StateSecurityError("file open")
            try:
                information = _windows_handle_information(handle)
                attributes = int(information.dwFileAttributes)
                if attributes & _REPARSE_ATTRIBUTE or attributes & _DIRECTORY_ATTRIBUTE:
                    raise StateSecurityError("unsafe file")
                access = (
                    os.O_RDWR
                    if write or create_new
                    else os.O_RDONLY
                ) | getattr(os, "O_BINARY", 0)
                return msvcrt.open_osfhandle(handle, access)
            except StateSecurityError:
                _windows_close_native(handle)
                raise
            except Exception as exc:
                _windows_close_native(handle)
                raise StateSecurityError("file open") from exc
        actual_flags = (
            flags
            | getattr(os, "O_NOFOLLOW", 0)
            | getattr(os, "O_BINARY", 0)
        )
        try:
            descriptor = os.open(
                relative_name, actual_flags, mode, dir_fd=view.dir_fd
            )
        except FileNotFoundError:
            if create_new:
                raise StateSecurityError("file open")
            return None
        except FileExistsError as exc:
            raise StateSecurityError("target exists") from exc
        except OSError as exc:
            raise StateSecurityError("file open") from exc
        try:
            info = os.fstat(descriptor)
            if not stat.S_ISREG(info.st_mode):
                raise StateSecurityError("unsafe file")
        except Exception:
            os.close(descriptor)
            raise
        return descriptor

    def _replace_view(
        self,
        source_view: _FolderView,
        source_name: str,
        target_view: _FolderView,
        target_name: str,
        *,
        replace: bool,
    ) -> None:
        self._verify_directory(source_view.directory)
        self._verify_directory(target_view.directory)
        self._relative_name(source_name)
        self._relative_name(target_name)
        _before_state_replace_os(
            source_view.directory,
            source_name,
            target_view.directory,
            target_name,
        )
        self._replace_view_os(
            source_view,
            source_name,
            target_view,
            target_name,
            replace=replace,
        )
        _after_state_replace_os(target_view.directory, target_name)

    def _replace_view_os(
        self,
        source_view: _FolderView,
        source_name: str,
        target_view: _FolderView,
        target_name: str,
        *,
        replace: bool,
    ) -> None:
        source_relative = self._relative_name(source_name)
        target_relative = self._relative_name(target_name)
        try:
            if os.name == "nt":
                if (
                    source_view.native_handle is None
                    or target_view.native_handle is None
                ):
                    raise StateSecurityError("directory handle missing")
                source_handle, status, _information = _nt_create_relative(
                    source_view.native_handle,
                    source_relative,
                    access=_NT_DELETE | _NT_FILE_READ_ATTRIBUTES | _NT_SYNCHRONIZE,
                    share=_SHARE_ALL,
                    disposition=_NT_FILE_OPEN,
                    create_file=False,
                )
                if source_handle is None:
                    raise StateSecurityError("replace" if replace else "archive")
                try:
                    information = _windows_handle_information(source_handle)
                    attributes = int(information.dwFileAttributes)
                    if (
                        attributes & _REPARSE_ATTRIBUTE
                        or attributes & _DIRECTORY_ATTRIBUTE
                    ):
                        raise StateSecurityError("unsafe file")
                    name_bytes = len(target_relative) * 2
                    rename_size = (
                        _FileRenameInformation.FileName.offset + name_bytes
                    )
                    storage = ctypes.create_string_buffer(rename_size + 2)
                    rename = ctypes.cast(
                        storage, ctypes.POINTER(_FileRenameInformation)
                    ).contents
                    rename.ReplaceIfExists = 1 if replace else 0
                    rename.RootDirectory = ctypes.c_void_p(
                        target_view.native_handle
                    )
                    rename.FileNameLength = name_bytes
                    target_buffer = ctypes.create_unicode_buffer(target_relative)
                    ctypes.memmove(
                        ctypes.addressof(storage)
                        + _FileRenameInformation.FileName.offset,
                        target_buffer,
                        name_bytes,
                    )
                    io_status = _IoStatusBlock()
                    status = _NTDLL.NtSetInformationFile(
                        ctypes.c_void_p(source_handle),
                        ctypes.byref(io_status),
                        ctypes.byref(storage),
                        rename_size,
                        _NT_FILE_RENAME_INFORMATION,
                    )
                    if status < 0:
                        if status == _NT_OBJECT_NAME_COLLISION:
                            raise StateSecurityError("target exists")
                        raise StateSecurityError(
                            "replace" if replace else "archive"
                        )
                finally:
                    _windows_close_native(source_handle)
            else:
                operation = os.replace if replace else os.rename
                operation(
                    source_relative,
                    target_relative,
                    src_dir_fd=source_view.dir_fd,
                    dst_dir_fd=target_view.dir_fd,
                )
        except StateSecurityError:
            raise
        except Exception as exc:
            raise StateSecurityError(
                "replace" if replace else "archive"
            ) from exc

    @staticmethod
    def _unlink_view(view: _FolderView, name: str) -> None:
        relative_name = SecureStateRoot._relative_name(name)
        if os.name == "nt":
            if view.native_handle is None:
                raise StateSecurityError("directory handle missing")
            handle, _status, _information = _nt_create_relative(
                view.native_handle,
                relative_name,
                access=_NT_DELETE | _NT_FILE_READ_ATTRIBUTES | _NT_SYNCHRONIZE,
                share=_SHARE_ALL,
                disposition=_NT_FILE_OPEN,
                create_file=False,
            )
            if handle is None:
                raise StateSecurityError("file removal")
            try:
                information = _windows_handle_information(handle)
                attributes = int(information.dwFileAttributes)
                if (
                    attributes & _REPARSE_ATTRIBUTE
                    or attributes & _DIRECTORY_ATTRIBUTE
                ):
                    raise StateSecurityError("unsafe file")
                delete_flag = wintypes.BOOLEAN(1)
                io_status = _IoStatusBlock()
                status = _NTDLL.NtSetInformationFile(
                    ctypes.c_void_p(handle),
                    ctypes.byref(io_status),
                    ctypes.byref(delete_flag),
                    ctypes.sizeof(delete_flag),
                    _NT_FILE_DISPOSITION_INFORMATION,
                )
                if status < 0:
                    raise StateSecurityError("file removal")
            finally:
                _windows_close_native(handle)
            return
        try:
            if view.dir_fd is None:
                raise StateSecurityError("directory handle missing")
            os.unlink(relative_name, dir_fd=view.dir_fd)
        except StateSecurityError:
            raise
        except OSError as exc:
            raise StateSecurityError("file removal") from exc

    def _fsync_directory(
        self, folder: Path, *, dir_fd: int | None = None
    ) -> None:
        if os.name == "nt":
            return
        descriptor = dir_fd
        owned = descriptor is None
        try:
            if descriptor is None:
                descriptor, _identity = _posix_open_directory(folder)
            os.fsync(descriptor)
        except OSError as exc:
            raise StateSecurityError("directory fsync") from exc
        finally:
            if owned and descriptor is not None:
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

    def _read_entry_bytes(
        self, view: _FolderView, name: str, max_bytes: int
    ) -> bytes | None:
        if self._entry_stat(view, name) is None:
            return None
        self._assert_regular(view, name)
        descriptor = self._open_entry_fd(
            view, name, flags=os.O_RDONLY, write=False
        )
        if descriptor is None:
            return None
        try:
            with os.fdopen(descriptor, "rb", closefd=True) as stream:
                data = stream.read(max_bytes + 1)
        except Exception as exc:
            raise StateSecurityError("file read") from exc
        if len(data) > max_bytes:
            raise StateSecurityError("file size")
        return data

    def _restore_entry_bytes(
        self, view: _FolderView, name: str, prior: bytes | None
    ) -> None:
        if prior is None:
            if self._entry_stat(view, name) is not None:
                self._assert_regular(view, name)
                self._unlink_view(view, name)
            return
        descriptor: int | None = None
        try:
            if self._entry_stat(view, name) is None:
                descriptor = self._open_entry_fd(
                    view,
                    name,
                    flags=os.O_WRONLY | os.O_CREAT,
                    create_new=True,
                    write=True,
                )
            else:
                self._assert_regular(view, name)
                descriptor = self._open_entry_fd(
                    view,
                    name,
                    flags=os.O_WRONLY,
                    create_new=False,
                    write=True,
                )
            if descriptor is None:
                raise StateSecurityError("rollback open")
            os.ftruncate(descriptor, 0)
            with os.fdopen(descriptor, "wb", closefd=True) as stream:
                descriptor = None
                stream.write(prior)
                stream.flush()
                os.fsync(stream.fileno())
            self._assert_regular(view, name)
            self._fsync_directory(view.path, dir_fd=view.dir_fd)
        except StateSecurityError:
            if descriptor is not None:
                try:
                    os.close(descriptor)
                except OSError:
                    pass
            raise
        except Exception as exc:
            if descriptor is not None:
                try:
                    os.close(descriptor)
                except OSError:
                    pass
            raise StateSecurityError("rollback write") from exc

    def atomic_json(self, directory: str, name: str, value: dict[str, Any]) -> Path:
        if not isinstance(value, dict):
            raise StateSecurityError("json type")
        folder, target = self._path(directory, name)
        payload = self._json_bytes(value)
        with self._folder_view(directory) as view:
            existing = self._entry_stat(view, name)
            prior = (
                self._read_entry_bytes(view, name, 131072)
                if existing is not None
                else None
            )
            if existing is not None:
                self._assert_file(target)
            temp_name = f".{name}.{secrets.token_hex(8)}.tmp"
            self._assert_absent_view(view, temp_name)
            _before_state_temp_open(directory, name)
            descriptor: int | None = None
            try:
                descriptor = self._open_entry_fd(
                    view,
                    temp_name,
                    flags=os.O_WRONLY | os.O_CREAT | os.O_EXCL,
                    create_new=True,
                    write=True,
                )
                assert descriptor is not None
                with os.fdopen(descriptor, "wb", closefd=True) as stream:
                    descriptor = None
                    stream.write(payload)
                    stream.flush()
                    os.fsync(stream.fileno())
                self._assert_regular(view, temp_name)
                self._verify_path(target)
                if self._entry_stat(view, name) is not None:
                    self._assert_file(target)
                self._replace_view(
                    view, temp_name, view, name, replace=True
                )
                try:
                    self._verify_root_chain()
                    self._verify_directory(directory)
                except StateSecurityError as identity_failure:
                    try:
                        self._restore_entry_bytes(view, name, prior)
                    except StateSecurityError as rollback_failure:
                        raise rollback_failure from identity_failure
                    raise
                self._assert_file(target)
                self._fsync_directory(view.path, dir_fd=view.dir_fd)
                return target
            except StateSecurityError:
                if descriptor is not None:
                    try:
                        os.close(descriptor)
                    except OSError:
                        pass
                try:
                    if self._entry_stat(view, temp_name) is not None:
                        self._unlink_view(view, temp_name)
                except StateSecurityError:
                    pass
                raise
            except Exception as exc:
                if descriptor is not None:
                    try:
                        os.close(descriptor)
                    except OSError:
                        pass
                try:
                    if self._entry_stat(view, temp_name) is not None:
                        self._unlink_view(view, temp_name)
                except StateSecurityError:
                    pass
                raise StateSecurityError("atomic write") from exc

    def read_json(
        self, directory: str, name: str, max_bytes: int = 131072
    ) -> dict[str, Any] | None:
        _folder, path = self._path(directory, name)
        with self._folder_view(directory) as view:
            if self._entry_stat(view, name) is None:
                return None
            self._assert_regular(view, name)
            descriptor = self._open_entry_fd(
                view, name, flags=os.O_RDONLY, write=False
            )
            if descriptor is None:
                return None
            try:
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
        with self._folder_view(directory) as view:
            self._assert_absent_view(view, name)
            temp_name = f".{name}.{secrets.token_hex(8)}.tmp"
            self._assert_absent_view(view, temp_name)
            _before_state_temp_open(directory, name)
            descriptor: int | None = None
            try:
                descriptor = self._open_entry_fd(
                    view,
                    temp_name,
                    flags=os.O_WRONLY | os.O_CREAT | os.O_EXCL,
                    create_new=True,
                    write=True,
                )
                assert descriptor is not None
                with os.fdopen(descriptor, "wb", closefd=True) as stream:
                    descriptor = None
                    stream.write(payload)
                    stream.flush()
                    os.fsync(stream.fileno())
                self._assert_regular(view, temp_name)
                self._verify_path(target)
                self._assert_absent_view(view, name)
                self._replace_view(
                    view, temp_name, view, name, replace=False
                )
                try:
                    self._verify_root_chain()
                    self._verify_directory(directory)
                except StateSecurityError as identity_failure:
                    try:
                        self._restore_entry_bytes(view, name, None)
                    except StateSecurityError as rollback_failure:
                        raise rollback_failure from identity_failure
                    raise
                self._assert_file(target)
                self._fsync_directory(view.path, dir_fd=view.dir_fd)
                return target
            except StateSecurityError:
                if descriptor is not None:
                    try:
                        os.close(descriptor)
                    except OSError:
                        pass
                try:
                    if self._entry_stat(view, temp_name) is not None:
                        self._unlink_view(view, temp_name)
                except StateSecurityError:
                    pass
                raise
            except Exception as exc:
                if descriptor is not None:
                    try:
                        os.close(descriptor)
                    except OSError:
                        pass
                try:
                    if self._entry_stat(view, temp_name) is not None:
                        self._unlink_view(view, temp_name)
                except StateSecurityError:
                    pass
                raise StateSecurityError("binary write") from exc

    def read_bytes(
        self, directory: str, name: str, max_bytes: int = 4096
    ) -> bytes | None:
        _folder, path = self._path(directory, name)
        with self._folder_view(directory) as view:
            if self._entry_stat(view, name) is None:
                return None
            self._assert_regular(view, name)
            descriptor = self._open_entry_fd(
                view, name, flags=os.O_RDONLY, write=False
            )
            if descriptor is None:
                return None
            try:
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
        _source_folder, source = self._path(source_directory, name)
        _target_folder, target = self._path(target_directory, target_name)
        with self._folder_view(source_directory) as source_view:
            self._assert_regular(source_view, name)
            with self._folder_view(target_directory) as target_view:
                self._assert_absent_view(target_view, target_name)
                self._verify_path(source)
                self._verify_path(target)
                try:
                    self._replace_view(
                        source_view,
                        name,
                        target_view,
                        target_name,
                        replace=False,
                    )
                    self._verify_root_chain()
                    self._verify_directory(source_directory)
                    self._verify_directory(target_directory)
                    self._assert_file(target)
                    if self._entry_stat(source_view, name) is not None:
                        raise StateSecurityError("archive source remains")
                    self._fsync_directory(
                        source_view.path, dir_fd=source_view.dir_fd
                    )
                    if source_directory != target_directory:
                        self._fsync_directory(
                            target_view.path, dir_fd=target_view.dir_fd
                        )
                    return target
                except Exception as archive_failure:
                    if (
                        self._entry_stat(source_view, name) is None
                        and self._entry_stat(target_view, target_name) is not None
                    ):
                        try:
                            self._replace_view_os(
                                target_view,
                                target_name,
                                source_view,
                                name,
                                replace=False,
                            )
                            _after_state_rollback_os(source_directory, name)
                            self._verify_root_chain()
                            self._verify_directory(source_directory)
                            self._verify_directory(target_directory)
                            self._assert_regular(source_view, name)
                            if self._entry_stat(target_view, target_name) is not None:
                                raise StateSecurityError("archive rollback target remains")
                            self._fsync_directory(
                                source_view.path, dir_fd=source_view.dir_fd
                            )
                            if source_directory != target_directory:
                                self._fsync_directory(
                                    target_view.path, dir_fd=target_view.dir_fd
                                )
                        except Exception as rollback_failure:
                            raise StateSecurityError("archive rollback") from rollback_failure
                    if isinstance(archive_failure, StateSecurityError):
                        raise
                    raise StateSecurityError("archive") from archive_failure

    def remove_file(
        self, directory: str, name: str, *, expected: bytes | None = None
    ) -> None:
        _folder, path = self._path(directory, name)
        with self._folder_view(directory) as view:
            self._assert_regular(view, name)
            if expected is not None:
                self._verify_path(path)
                current = self._read_entry_bytes(
                    view, name, max(len(expected) + 1, 4096)
                )
                if current != expected:
                    raise StateSecurityError("file changed")
                backup = expected
            else:
                backup = self._read_entry_bytes(view, name, 131072)
                if backup is None:
                    raise StateSecurityError("file removal")
            self._verify_path(path)
            self._assert_regular(view, name)
            _before_delete_os_unlink(directory, name)
            self._unlink_view(view, name)
            try:
                self._verify_root_chain()
                self._verify_directory(directory)
            except StateSecurityError as identity_failure:
                try:
                    self._restore_entry_bytes(view, name, backup)
                except StateSecurityError as rollback_failure:
                    raise rollback_failure from identity_failure
                raise
            if self._entry_stat(view, name) is not None:
                raise StateSecurityError("file remains")
            self._fsync_directory(view.path, dir_fd=view.dir_fd)

    def open_lock_handle(self, device_key: str) -> tuple[int | None, bool]:
        """Open/create the canonical lock relative to the pinned lock directory."""
        if not isinstance(device_key, str) or re.fullmatch(_KEY, device_key) is None:
            raise StateSecurityError("lock key")
        self._verify_directory("locks")
        name = f"{device_key}.lock"
        _before_lock_os_open(device_key)
        anchor = self._anchors["locks"]
        if os.name == "nt":
            handle, status, information = _nt_create_relative(
                anchor._native,
                name,
                access=_GENERIC_READ | _GENERIC_WRITE | _NT_SYNCHRONIZE,
                share=0,
                disposition=_NT_FILE_OPEN_IF,
                create_file=True,
            )
            if handle is None:
                if status in (
                    _NT_SHARING_VIOLATION,
                    _NT_ACCESS_DENIED,
                    _NT_DELETE_PENDING,
                ):
                    return None, False
                raise StateSecurityError("lock open")
            try:
                file_information = _windows_handle_information(handle)
                attributes = int(file_information.dwFileAttributes)
                if (
                    attributes & _REPARSE_ATTRIBUTE
                    or attributes & _DIRECTORY_ATTRIBUTE
                ):
                    raise StateSecurityError("link or reparse")
            except Exception:
                _windows_close_native(handle)
                raise
            return handle, information == _NT_FILE_CREATED
        try:
            while True:
                try:
                    descriptor = os.open(
                        name,
                        os.O_RDWR
                        | os.O_CREAT
                        | os.O_EXCL
                        | getattr(os, "O_NOFOLLOW", 0),
                        0o600,
                        dir_fd=anchor.relative_fd,
                    )
                    created = True
                    break
                except FileExistsError:
                    try:
                        descriptor = os.open(
                            name,
                            os.O_RDWR | getattr(os, "O_NOFOLLOW", 0),
                            dir_fd=anchor.relative_fd,
                        )
                        created = False
                        break
                    except FileNotFoundError:
                        continue
            if not stat.S_ISREG(os.fstat(descriptor).st_mode):
                os.close(descriptor)
                raise StateSecurityError("unsafe file")
            return descriptor, created
        except StateSecurityError:
            raise
        except OSError as exc:
            raise StateSecurityError("lock open") from exc

    def remove_created_lock_file(self, device_key: str) -> None:
        """Relative cleanup after a rejected pinned lock acquisition."""
        if not isinstance(device_key, str) or re.fullmatch(_KEY, device_key) is None:
            raise StateSecurityError("lock key")
        name = f"{device_key}.lock"
        anchor = self._anchors["locks"]
        if os.name == "nt":
            view = _FolderView(
                self.root / "locks", "locks", None, anchor._native
            )
        else:
            view = _FolderView(
                self.root / "locks", "locks", anchor.relative_fd, None
            )
        info = self._entry_stat(view, name)
        if info is None:
            return
        self._assert_regular(view, name)
        self._unlink_view(view, name)
        if self._entry_stat(view, name) is not None:
            raise StateSecurityError("file remains")


def default_state_root() -> Path:
    """Resolve the user's known LocalAppData folder; production exposes no override option."""
    if os.name == "nt":
        buffer = ctypes.create_unicode_buffer(32768)
        # CSIDL_LOCAL_APPDATA = 0x001C. This known folder is selected without environment variables.
        shell32 = ctypes.WinDLL("shell32", use_last_error=True)
        result = shell32.SHGetFolderPathW(None, 0x001C, None, 0, buffer)
        if int(result) != 0:
            raise StateSecurityError("known folder")
        return Path(buffer.value) / "AdbFlow" / "phase1"
    return Path.home() / ".local" / "state" / "adbflow" / "phase1"
