from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock
from uuid import uuid4

from adbflow.auth import AuthorizationStore
from adbflow.intents import IntentStore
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
    @staticmethod
    def _redirect_directory(root: Path, original: Path, foreign: Path, moved: Path) -> None:
        foreign.mkdir(parents=True, exist_ok=True)
        os.rename(original, moved)
        _make_directory_link(original, foreign)

    def test_lock_open_race_after_final_precheck_restores_both_trees(self) -> None:
        with tempfile.TemporaryDirectory(prefix="adbflow-lock-race-") as temp:
            base = Path(temp)
            state = SecureStateRoot(base / "state")
            original = base / "state" / "locks"
            moved = base / "state" / "locks-moved"
            foreign = base / "foreign" / "locks"
            swap_window = {"hit": False}
            try:
                foreign.mkdir(parents=True)
                (original / "original.keep").write_bytes(b"original")
                (foreign / "foreign.keep").write_bytes(b"foreign")
                original_before = _snapshot(original)
                foreign_before = _snapshot(foreign)
                key = canonical_device_key(SERIAL)

                def swap_after_precheck(_device_key: str) -> None:
                    swap_window["hit"] = True
                    self._redirect_directory(base, original, foreign, moved)

                with mock.patch(
                    "adbflow.state._before_lock_os_open",
                    side_effect=swap_after_precheck,
                ):
                    with self.assertRaises(StateSecurityError):
                        CanonicalLockManager(state).acquire(SERIAL)
                self.assertTrue(swap_window["hit"])
                self.assertEqual(_snapshot(moved), original_before)
                self.assertEqual(_snapshot(foreign), foreign_before)
                self.assertFalse((moved / f"{key}.lock").exists())
                self.assertFalse((foreign / f"{key}.lock").exists())
            finally:
                state.close()
                _remove_directory_link(original)

    def test_delete_race_after_final_precheck_restores_source_and_foreign(self) -> None:
        with tempfile.TemporaryDirectory(prefix="adbflow-delete-race-") as temp:
            base = Path(temp)
            state = SecureStateRoot(base / "state")
            original = base / "state" / "intents"
            moved = base / "state" / "intents-moved"
            foreign = base / "foreign" / "intents"
            name = f"{canonical_device_key(SERIAL)}.json"
            swap_window = {"hit": False}
            try:
                state.atomic_json("intents", name, {"tree": "original"})
                expected = (original / name).read_bytes()
                foreign.mkdir(parents=True)
                (foreign / name).write_bytes(b"foreign-untouched")
                (foreign / "foreign.keep").write_bytes(b"foreign")
                original_before = _snapshot(original)
                foreign_before = _snapshot(foreign)

                def swap_after_precheck(directory: str, target_name: str) -> None:
                    if directory == "intents" and target_name == name:
                        swap_window["hit"] = True
                        self._redirect_directory(base, original, foreign, moved)

                with mock.patch(
                    "adbflow.state._before_delete_os_unlink",
                    side_effect=swap_after_precheck,
                ):
                    with self.assertRaises(StateSecurityError):
                        state.remove_file("intents", name, expected=expected)
                self.assertTrue(swap_window["hit"])
                self.assertEqual(_snapshot(moved), original_before)
                self.assertEqual(_snapshot(foreign), foreign_before)
                self.assertTrue((moved / name).is_file())
                self.assertEqual((foreign / name).read_bytes(), b"foreign-untouched")
            finally:
                state.close()
                _remove_directory_link(original)

    def test_auth_pending_history_temp_create_races_leave_no_residue(self) -> None:
        cases = (
            ("auth", "bytes", f"{canonical_device_key(SERIAL)}.json"),
            ("intents", "json", f"{canonical_device_key(SERIAL)}.json"),
            ("intent-history", "bytes", f"{uuid4()}.verified.json"),
        )
        for directory, kind, name in cases:
            with self.subTest(directory=directory):
                with tempfile.TemporaryDirectory(prefix="adbflow-write-race-") as temp:
                    base = Path(temp)
                    state = SecureStateRoot(base / "state")
                    original = base / "state" / directory
                    moved = base / "state" / f"{directory}-moved"
                    foreign = base / "foreign" / directory
                    swap_window = {"hit": False}
                    try:
                        if directory == "intents":
                            state.atomic_json(directory, name, {"tree": "original"})
                        foreign.mkdir(parents=True)
                        (original / "original.keep").write_bytes(b"original")
                        (foreign / name).write_bytes(b"foreign-untouched")
                        (foreign / "foreign.keep").write_bytes(b"foreign")
                        original_before = _snapshot(original)
                        foreign_before = _snapshot(foreign)

                        def swap_after_precheck(d: str, _n: str) -> None:
                            if d == directory:
                                swap_window["hit"] = True
                                self._redirect_directory(base, original, foreign, moved)

                        with mock.patch(
                            "adbflow.state._before_state_temp_open",
                            side_effect=swap_after_precheck,
                        ):
                            with self.assertRaises(StateSecurityError):
                                if kind == "json":
                                    state.atomic_json(directory, name, {"tree": "new"})
                                else:
                                    state.atomic_bytes_new(directory, name, b"new-bytes")
                        self.assertTrue(swap_window["hit"])
                        self.assertEqual(_snapshot(moved), original_before)
                        self.assertEqual(_snapshot(foreign), foreign_before)
                        self.assertFalse(any(path.name.endswith(".tmp") for path in moved.iterdir()))
                        self.assertFalse(any(path.name.endswith(".tmp") for path in foreign.iterdir()))
                    finally:
                        state.close()
                        _remove_directory_link(original)

    def test_auth_and_intent_list_safe_reject_enumeration_race_with_real_records(self) -> None:
        for directory in ("auth", "intents"):
            with self.subTest(directory=directory):
                with tempfile.TemporaryDirectory(prefix="adbflow-list-race-") as temp:
                    base = Path(temp)
                    state = SecureStateRoot(base / "state")
                    original = base / "state" / directory
                    moved = base / "state" / f"{directory}-moved"
                    foreign = base / "foreign" / directory
                    key = canonical_device_key(SERIAL)
                    record_name = f"{key}.json"
                    swap_window = {"hit": False}
                    try:
                        if directory == "auth":
                            state.atomic_json(
                                "auth",
                                record_name,
                                {"serial": SERIAL, "alias": "lab-a"},
                            )
                            positive = AuthorizationStore(state).list_safe()
                            self.assertEqual(len(positive), 1)
                            self.assertNotIn(SERIAL, str(positive))
                        else:
                            store = IntentStore(state)
                            store.arm(
                                key,
                                datetime(2026, 12, 28, 8, 0, tzinfo=timezone.utc),
                            )
                            positive = store.list_safe()
                            self.assertEqual(len(positive), 1)
                            self.assertEqual(positive[0]["intent_id"], store.pending(key)["intent_id"])
                        foreign.mkdir(parents=True)
                        (foreign / record_name).write_bytes(b"foreign-decoy")
                        original_before = _snapshot(original)
                        foreign_before = _snapshot(foreign)

                        def swap_after_precheck(target_directory: str) -> None:
                            if target_directory == directory:
                                swap_window["hit"] = True
                                self._redirect_directory(base, original, foreign, moved)

                        with mock.patch(
                            "adbflow.state._before_directory_enumerate_os",
                            side_effect=swap_after_precheck,
                        ):
                            with self.assertRaises(StateSecurityError) as caught:
                                if directory == "auth":
                                    AuthorizationStore(state).list_safe()
                                else:
                                    IntentStore(state).list_safe()
                        self.assertTrue(swap_window["hit"])
                        self.assertEqual(str(caught.exception), "link or reparse")
                        self.assertNotIn(str(base), str(caught.exception))
                        self.assertNotIn(SERIAL, str(caught.exception))
                        self.assertEqual(_snapshot(moved), original_before)
                        self.assertEqual(_snapshot(foreign), foreign_before)
                    finally:
                        state.close()
                        _remove_directory_link(original)

    def test_history_archive_rename_race_rolls_back_source_and_leaves_foreign(self) -> None:
        with tempfile.TemporaryDirectory(prefix="adbflow-archive-race-") as temp:
            base = Path(temp)
            state = SecureStateRoot(base / "state")
            key = canonical_device_key(SERIAL)
            source_name = f"{key}.json"
            target_name = f"{uuid4()}.verified.json"
            original_target_dir = base / "state" / "intent-history"
            moved_target_dir = base / "state" / "intent-history-moved"
            foreign = base / "foreign" / "intent-history"
            swap_window = {"hit": False}
            try:
                state.atomic_bytes_new("intents", source_name, b"original-source")
                foreign.mkdir(parents=True)
                (original_target_dir / "original.keep").write_bytes(b"history")
                (foreign / target_name).write_bytes(b"foreign-untouched")
                source_before = _snapshot(base / "state" / "intents")
                history_before = _snapshot(original_target_dir)
                foreign_before = _snapshot(foreign)

                def swap_before_rename(
                    source_directory: str,
                    _source_name: str,
                    target_directory: str,
                    _target_name: str,
                ) -> None:
                    if source_directory == "intents" and target_directory == "intent-history":
                        swap_window["hit"] = True
                        self._redirect_directory(base, original_target_dir, foreign, moved_target_dir)

                with mock.patch(
                    "adbflow.state._before_state_replace_os",
                    side_effect=swap_before_rename,
                ):
                    with self.assertRaises(StateSecurityError):
                        state.archive("intents", source_name, "intent-history", target_name)
                self.assertTrue(swap_window["hit"])
                self.assertEqual(_snapshot(base / "state" / "intents"), source_before)
                self.assertEqual(_snapshot(moved_target_dir), history_before)
                self.assertEqual(_snapshot(foreign), foreign_before)
                self.assertFalse((moved_target_dir / target_name).exists())
            finally:
                state.close()
                _remove_directory_link(original_target_dir)

    def test_replace_race_using_pinned_handles_rolls_back_target_bytes(self) -> None:
        for directory, kind in (("intents", "json-existing"), ("intent-history", "bytes-new")):
            with self.subTest(directory=directory):
                with tempfile.TemporaryDirectory(prefix="adbflow-replace-race-") as temp:
                    base = Path(temp)
                    state = SecureStateRoot(base / "state")
                    original = base / "state" / directory
                    moved = base / "state" / f"{directory}-moved"
                    foreign = base / "foreign" / directory
                    name = (
                        f"{canonical_device_key(SERIAL)}.json"
                        if directory == "intents"
                        else f"{uuid4()}.verified.json"
                    )
                    swap_window = {"hit": False}
                    try:
                        if kind == "json-existing":
                            state.atomic_json(directory, name, {"tree": "original"})
                        foreign.mkdir(parents=True)
                        (original / "original.keep").write_bytes(b"original")
                        (foreign / name).write_bytes(b"foreign-untouched")
                        original_before = _snapshot(original)
                        foreign_before = _snapshot(foreign)

                        def swap_before_rename(
                            source_directory: str,
                            _source_name: str,
                            target_directory: str,
                            _target_name: str,
                        ) -> None:
                            if source_directory == directory and target_directory == directory:
                                swap_window["hit"] = True
                                self._redirect_directory(base, original, foreign, moved)

                        with mock.patch(
                            "adbflow.state._before_state_replace_os",
                            side_effect=swap_before_rename,
                        ):
                            with self.assertRaises(StateSecurityError):
                                if kind == "json-existing":
                                    state.atomic_json(directory, name, {"tree": "new"})
                                else:
                                    state.atomic_bytes_new(directory, name, b"new-bytes")
                        self.assertTrue(swap_window["hit"])
                        self.assertEqual(_snapshot(moved), original_before)
                        self.assertEqual(_snapshot(foreign), foreign_before)
                        self.assertFalse(any(p.name.endswith(".tmp") for p in moved.iterdir()))
                    finally:
                        state.close()
                        _remove_directory_link(original)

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
