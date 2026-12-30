"""QA-only safe output path containment and atomic evidence publication.

This module handles only QA output files. It does not import runtime code,
execute candidates, or inspect product state. The boundary is checked using
absolute resolved paths, Windows case normalization, and path components.
"""

from __future__ import annotations

import ntpath
import os
import stat
import tempfile
from pathlib import Path
from typing import Iterable


class QAOutputPathRejected(ValueError):
    """A requested QA output path is outside its explicit allowed root."""


def _reject(code: str) -> None:
    raise QAOutputPathRejected(code)


def _raw(value: str | os.PathLike[str]) -> str:
    try:
        raw = os.fspath(value)
    except TypeError:
        _reject("PATH_TYPE_INVALID")
    if not isinstance(raw, str) or not raw:
        _reject("PATH_EMPTY_OR_NOT_TEXT")
    if "\x00" in raw:
        _reject("NUL_IN_PATH")
    return raw


def _validate_syntax(raw: str, *, label: str, is_root: bool) -> None:
    # QA evidence roots are local absolute filesystem paths. UNC/device paths
    # and alternate data streams are never needed for this QA tool.
    if os.name == "nt":
        if raw.startswith("\\\\") or raw.startswith("//"):
            _reject(label + "_UNC_OR_DEVICE_PATH_NOT_ALLOWED")
        drive, tail = ntpath.splitdrive(raw)
        if ":" in tail:
            _reject(label + "_ALTERNATE_DATA_STREAM_NOT_ALLOWED")
        if drive and not ntpath.isabs(raw):
            _reject(label + "_DRIVE_RELATIVE_PATH_NOT_ALLOWED")
        if ntpath.isabs(raw) and not drive:
            _reject(label + "_ROOT_RELATIVE_PATH_NOT_ALLOWED")
        if is_root and (not drive or not ntpath.isabs(raw)):
            _reject("OUTPUT_ROOT_MUST_BE_ABSOLUTE_LOCAL_PATH")
    elif is_root and not raw.startswith("/"):
        _reject("OUTPUT_ROOT_MUST_BE_ABSOLUTE")
    if any(part == ".." for part in raw.replace("\\", "/").split("/")):
        _reject(label + "_PARENT_COMPONENT_NOT_ALLOWED")


def _normcase(path: Path | str) -> str:
    return os.path.normcase(os.path.normpath(os.fspath(path)))


def _common_boundary(root: Path, candidate: Path) -> bool:
    try:
        common = os.path.commonpath([_normcase(root), _normcase(candidate)])
    except ValueError:
        return False
    return _normcase(Path(common)) == _normcase(root)


def _is_reparse(path: Path) -> bool:
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        return False
    if stat.S_ISLNK(info.st_mode):
        return True
    attrs = int(getattr(info, "st_file_attributes", 0))
    reparse_flag = int(getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0))
    tag = int(getattr(info, "st_reparse_tag", 0))
    return bool((reparse_flag and attrs & reparse_flag) or tag)


def _resolve_existing_root(output_root: str | os.PathLike[str]) -> Path:
    raw = _raw(output_root)
    _validate_syntax(raw, label="OUTPUT_ROOT", is_root=True)
    root = Path(raw).resolve(strict=False)
    if not root.exists() or not root.is_dir():
        _reject("OUTPUT_ROOT_MUST_EXIST_AS_DIRECTORY")
    return root


def _contained_relative(root: Path, candidate: Path, *, label: str) -> Path:
    if not _common_boundary(root, candidate):
        _reject(label + "_OUTSIDE_ALLOWED_ROOT")
    relative_text = os.path.relpath(os.fspath(candidate), os.fspath(root))
    relative = Path(relative_text)
    if relative.is_absolute() or relative == Path("..") or ".." in relative.parts:
        _reject(label + "_OUTSIDE_ALLOWED_ROOT")
    return relative


def resolve_contained_output_path(
    output_path: str | os.PathLike[str],
    output_root: str | os.PathLike[str],
) -> Path:
    """Resolve a QA output file and require it to be below output_root.

    A relative output_path is interpreted relative to the explicit absolute
    output_root. Existing symlink/junction/reparse components beneath that
    root are rejected even when they currently point inside the root.
    """
    root = _resolve_existing_root(output_root)
    raw_target = _raw(output_path)
    _validate_syntax(raw_target, label="OUTPUT_TARGET", is_root=False)
    if raw_target.endswith(("/", "\\")):
        _reject("OUTPUT_TARGET_TRAILING_SEPARATOR_NOT_A_FILE")
    candidate_input = Path(raw_target)
    lexical = candidate_input if candidate_input.is_absolute() else root / candidate_input
    assert os.name == "nt" or candidate_input.is_absolute() or not raw_target.startswith(("/", "\\"))
    lexical = Path(os.path.abspath(os.path.normpath(os.fspath(lexical))))
    relative = _contained_relative(root, lexical, label="OUTPUT_TARGET")
    if relative == Path("."):
        _reject("OUTPUT_TARGET_EQUALS_OUTPUT_ROOT")

    # Inspect the lexical components before resolve() collapses links. This
    # rejects both links that escape and links that might later be retargeted.
    current = root
    for part in relative.parts:
        current = current / part
        if os.path.lexists(current) and _is_reparse(current):
            _reject("REPARSE_OR_SYMLINK_COMPONENT_IN_OUTPUT_PATH")

    target = lexical.resolve(strict=False)
    if not _common_boundary(root, target) or _normcase(target) == _normcase(root):
        _reject("OUTPUT_TARGET_CANONICAL_PATH_OUTSIDE_OR_EQUAL_ROOT")
    _contained_relative(root, target, label="OUTPUT_TARGET_CANONICAL")
    if target.exists() and target.is_dir():
        _reject("OUTPUT_TARGET_IS_DIRECTORY")
    return target


def map_temp_target_to_output_root(
    target_path: str | os.PathLike[str],
    temp_root: str | os.PathLike[str],
    output_root: str | os.PathLike[str],
) -> Path:
    """Map a contained temp target to output_root without string replacement."""
    temp_candidate = resolve_contained_output_path(target_path, temp_root)
    resolved_temp_root = _resolve_existing_root(temp_root)
    relative = _contained_relative(resolved_temp_root, temp_candidate, label="TEMP_TARGET")
    if relative == Path(".") or ".." in relative.parts:
        _reject("TEMP_TARGET_MAPPING_RELATIVE_PATH_INVALID")
    return resolve_contained_output_path(relative.as_posix(), output_root)


def ensure_disjoint_from_protected_roots(
    output_root: str | os.PathLike[str],
    protected_roots: Iterable[str | os.PathLike[str]],
) -> Path:
    """Reject a QA output root that overlaps any protected candidate/delivery root."""
    root = _resolve_existing_root(output_root)
    for item in protected_roots:
        if item is None:
            continue
        protected = Path(_raw(item)).resolve(strict=False)
        if _common_boundary(root, protected) or _common_boundary(protected, root):
            _reject("OUTPUT_ROOT_OVERLAPS_PROTECTED_CANDIDATE_OR_DELIVERY_ROOT")
    return root


def atomic_write_text(
    output_path: str | os.PathLike[str],
    output_root: str | os.PathLike[str],
    text: str,
) -> Path:
    """Publish UTF-8/LF text atomically inside the explicit QA output root."""
    root = _resolve_existing_root(output_root)
    target = resolve_contained_output_path(output_path, root)
    target.parent.mkdir(parents=True, exist_ok=True)
    # Repeat after creating parents so newly visible links are checked too.
    target = resolve_contained_output_path(target, root)
    descriptor, temp_name = tempfile.mkstemp(prefix="." + target.name + ".", suffix=".tmp", dir=target.parent)
    temp_path = Path(temp_name)
    try:
        temp_path = resolve_contained_output_path(temp_path, root)
        if _normcase(temp_path.parent) != _normcase(target.parent):
            _reject("ATOMIC_STAGING_PARENT_MISMATCH")
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
            descriptor = -1
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, target)
        return target
    finally:
        if descriptor >= 0:
            os.close(descriptor)
        try:
            if os.path.lexists(temp_path) and temp_path != target:
                temp_path.unlink()
        except OSError:
            pass


def atomic_write_json(
    output_path: str | os.PathLike[str],
    output_root: str | os.PathLike[str],
    value: object,
) -> Path:
    import json

    text = json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    return atomic_write_text(output_path, output_root, text)
