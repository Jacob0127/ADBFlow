from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

from adbflow.locking import CanonicalLockManager
from adbflow.redaction import canonical_device_key
from adbflow.state import SecureStateRoot, StateSecurityError
from tests.helpers import SERIAL


def _make_directory_link(link: Path, target: Path) -> None:
    if os.name == "nt":
        completed = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link), str(target)],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=5,
            check=False,
        )
        if completed.returncode != 0:
            raise RuntimeError("junction fixture unavailable")
    else:
        link.symlink_to(target, target_is_directory=True)


def _remove_directory_link(link: Path) -> None:
    if link.exists() or link.is_symlink():
        if os.name == "nt" and link.is_dir():
            os.rmdir(link)
        else:
            link.unlink()


def _snapshot(tree: Path) -> dict[str, tuple[str, bytes]]:
    result: dict[str, tuple[str, bytes]] = {}
    for root, directories, files in os.walk(tree):
        directories.sort()
        files.sort()
        for name in directories:
            path = Path(root) / name
            result[str(path.relative_to(tree))] = ("directory", b"")
        for name in files:
            path = Path(root) / name
            result[str(path.relative_to(tree))] = ("file", path.read_bytes())
    return result


class CanonicalRootIdentityTests(unittest.TestCase):
    def test_parent_replaced_by_junction_rejects_every_state_family(self) -> None:
        with tempfile.TemporaryDirectory(prefix="adbflow-root-parent-") as temp:
            base = Path(temp)
            live = base / "live"
            foreign = base / "foreign"
            state = SecureStateRoot(live / "state")
            moved = base / "live-moved"
            swap = base / "live"
            key = canonical_device_key(SERIAL)
            pending_name = f"{key}.json"
            original_history = f"{uuid4()}.verified.json"
            other_history = f"{uuid4()}.verified.json"
            linked = False
            try:
                state.atomic_bytes_new("auth", "open-approval.key", b"A" * 32)
                state.atomic_json("intents", pending_name, {"tree": "original"})
                state.atomic_bytes_new(
                    "intent-history", original_history, b'{"tree":"original"}'
                )
                foreign_state = foreign / "state"
                for name in ("auth", "locks", "intents", "intent-history"):
                    (foreign_state / name).mkdir(parents=True)
                (foreign_state / "auth" / "open-approval.key").write_bytes(b"F" * 32)
                (foreign_state / "intents" / pending_name).write_bytes(b'{"tree":"foreign"}')
                (foreign_state / "intent-history" / original_history).write_bytes(
                    b'{"tree":"foreign"}'
                )
                original_before = _snapshot(live)
                foreign_before = _snapshot(foreign)
                try:
                    os.rename(live, moved)
                except PermissionError:
                    if os.name != "nt":
                        raise
                    # Held Windows directory handles pin the namespace itself.
                    self.assertEqual(_snapshot(live), original_before)
                    self.assertEqual(_snapshot(foreign), foreign_before)
                    return
                _make_directory_link(swap, foreign)
                linked = True
                original_before = _snapshot(moved)
                foreign_before = _snapshot(foreign)
                attempts = (
                    ("auth-read", lambda: state.read_bytes("auth", "open-approval.key", max_bytes=4096)),
                    ("auth-write", lambda: state.atomic_bytes_new("auth", f"{key}.json", b"{}")),
                    ("lock", lambda: state.lock_path(key)),
                    ("lock-acquire", lambda: CanonicalLockManager(state).acquire(SERIAL)),
                    ("pending", lambda: state.atomic_json("intents", pending_name, {"tree": "new"})),
                    (
                        "history",
                        lambda: state.atomic_bytes_new(
                            "intent-history", other_history, b'{"tree":"new"}'
                        ),
                    ),
                    (
                        "archive",
                        lambda: state.archive(
                            "intents", pending_name, "intent-history", other_history
                        ),
                    ),
                )
                for label, operation in attempts:
                    with self.subTest(path_family=label):
                        with self.assertRaises(StateSecurityError) as caught:
                            operation()
                        self.assertNotIn(str(base), str(caught.exception))
                        self.assertEqual(_snapshot(moved), original_before)
                        self.assertEqual(_snapshot(foreign), foreign_before)
            finally:
                state.close()
                if linked:
                    _remove_directory_link(swap)

    def test_root_itself_replaced_by_junction_keeps_both_trees_unchanged(self) -> None:
        with tempfile.TemporaryDirectory(prefix="adbflow-root-self-") as temp:
            base = Path(temp)
            holder = base / "holder"
            state = SecureStateRoot(holder / "state")
            key = canonical_device_key(SERIAL)
            pending_name = f"{key}.json"
            moved = holder / "state-moved"
            link = holder / "state"
            foreign = base / "foreign"
            linked = False
            try:
                state.atomic_json("intents", pending_name, {"tree": "original"})
                state.atomic_bytes_new("auth", "open-approval.key", b"O" * 32)
                for name in ("auth", "locks", "intents", "intent-history"):
                    (foreign / "state" / name).mkdir(parents=True)
                (foreign / "state" / "intents" / pending_name).write_bytes(
                    b'{"tree":"foreign"}'
                )
                (foreign / "state" / "auth" / "open-approval.key").write_bytes(
                    b"F" * 32
                )
                original_before = _snapshot(holder / "state")
                foreign_before = _snapshot(foreign)
                try:
                    os.rename(holder / "state", moved)
                except PermissionError:
                    if os.name != "nt":
                        raise
                    # A held root handle makes replacing the selected root impossible.
                    self.assertEqual(_snapshot(holder / "state"), original_before)
                    self.assertEqual(_snapshot(foreign), foreign_before)
                    return
                _make_directory_link(link, foreign / "state")
                linked = True
                original_before = _snapshot(moved)
                foreign_before = _snapshot(foreign)
                attempts = (
                    lambda: state.atomic_json("intents", pending_name, {"tree": "new"}),
                    lambda: state.read_bytes("auth", "open-approval.key", max_bytes=4096),
                    lambda: state.lock_path(key),
                    lambda: state.atomic_bytes_new(
                        "intent-history", f"{uuid4()}.verified.json", b"{}"
                    ),
                )
                for operation in attempts:
                    with self.assertRaises(StateSecurityError):
                        operation()
                    self.assertEqual(_snapshot(moved), original_before)
                    self.assertEqual(_snapshot(foreign), foreign_before)
            finally:
                state.close()
                if linked:
                    _remove_directory_link(link)

    def test_intermediate_auth_locks_pending_history_redirection_rejected(self) -> None:
        cases = ("auth", "locks", "intents", "intent-history")
        for name in cases:
            with self.subTest(directory=name):
                with tempfile.TemporaryDirectory(prefix="adbflow-root-child-") as temp:
                    base = Path(temp)
                    state = SecureStateRoot(base / "state")
                    key = canonical_device_key(SERIAL)
                    original = base / "state" / name
                    moved = base / "state" / f"{name}-moved"
                    foreign = base / "foreign" / name
                    foreign.mkdir(parents=True)
                    (original / "sentinel.bin").write_bytes(b"original")
                    (foreign / "sentinel.bin").write_bytes(b"foreign")
                    try:
                        os.rename(original, moved)
                        _make_directory_link(original, foreign)
                        original_before = _snapshot(moved)
                        foreign_before = _snapshot(foreign)
                        operations = {
                            "auth": lambda: state.atomic_bytes_new(
                                "auth", "open-approval.key", b"N" * 32
                            ),
                            "locks": lambda: state.lock_path(key),
                            "intents": lambda: state.atomic_json(
                                "intents", f"{key}.json", {"changed": True}
                            ),
                            "intent-history": lambda: state.atomic_bytes_new(
                                "intent-history",
                                f"{uuid4()}.verified.json",
                                b"{}",
                            ),
                        }
                        with self.assertRaises(StateSecurityError):
                            operations[name]()
                        self.assertEqual(_snapshot(moved), original_before)
                        self.assertEqual(_snapshot(foreign), foreign_before)
                    finally:
                        state.close()
                        _remove_directory_link(original)

    def test_intermediate_plain_directory_identity_replacement_rejected(self) -> None:
        operations = (
            "auth",
            "locks",
            "intents",
            "intent-history",
        )
        for name in operations:
            with self.subTest(directory=name):
                with tempfile.TemporaryDirectory(prefix="adbflow-root-identity-") as temp:
                    base = Path(temp)
                    state = SecureStateRoot(base / "state")
                    key = canonical_device_key(SERIAL)
                    original = base / "state" / name
                    moved = base / "state" / f"{name}-moved"
                    try:
                        (original / "sentinel.bin").write_bytes(b"original")
                        os.rename(original, moved)
                        original.mkdir()
                        (original / "sentinel.bin").write_bytes(b"replacement")
                        moved_before = _snapshot(moved)
                        replacement_before = _snapshot(original)
                        actions = {
                            "auth": lambda: state.atomic_bytes_new(
                                "auth", "open-approval.key", b"N" * 32
                            ),
                            "locks": lambda: state.lock_path(key),
                            "intents": lambda: state.atomic_json(
                                "intents", f"{key}.json", {"changed": True}
                            ),
                            "intent-history": lambda: state.atomic_bytes_new(
                                "intent-history",
                                f"{uuid4()}.verified.json",
                                b"{}",
                            ),
                        }
                        with self.assertRaises(StateSecurityError) as caught:
                            actions[name]()
                        self.assertEqual(str(caught.exception), "directory identity changed")
                        self.assertEqual(_snapshot(moved), moved_before)
                        self.assertEqual(_snapshot(original), replacement_before)
                    finally:
                        state.close()


if __name__ == "__main__":
    unittest.main()
