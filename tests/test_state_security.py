from __future__ import annotations

import ctypes
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from adbflow.state import SecureStateRoot, StateSecurityError, _is_linklike, _windows_sid, default_state_root
from tests.helpers import SERIAL


def _make_junction(link: Path, target: Path) -> bool:
    completed = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5, check=False)
    return completed.returncode == 0 and _is_linklike(link)


def _dacl_sddl(path: Path) -> str:
    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    security = ctypes.c_void_p()
    dacl = ctypes.c_void_p()
    advapi32.GetNamedSecurityInfoW.argtypes = (
        ctypes.c_wchar_p, ctypes.c_int, ctypes.c_uint32, ctypes.POINTER(ctypes.c_void_p),
        ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_void_p),
    )
    result = advapi32.GetNamedSecurityInfoW(str(path), 1, 4, None, None, ctypes.byref(dacl), None, ctypes.byref(security))
    if result != 0:
        raise OSError(result, "GetNamedSecurityInfoW")
    text = ctypes.c_wchar_p()
    advapi32.ConvertSecurityDescriptorToStringSecurityDescriptorW.argtypes = (
        ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.POINTER(ctypes.c_wchar_p), ctypes.POINTER(ctypes.c_uint32),
    )
    length = ctypes.c_uint32()
    if not advapi32.ConvertSecurityDescriptorToStringSecurityDescriptorW(security, 1, 4, ctypes.byref(text), ctypes.byref(length)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return text.value
    finally:
        kernel32.LocalFree(text)
        kernel32.LocalFree(security)


class StateRootSecurityTests(unittest.TestCase):
    def test_root_and_state_child_reparse_points_are_rejected(self) -> None:
        if os.name != "nt":
            self.skipTest("junction-specific Windows check")
        with tempfile.TemporaryDirectory(prefix="adbflow-junction-g1-") as temp:
            base = Path(temp)
            real = base / "real"
            real.mkdir()
            link = base / "linked-root"
            self.assertTrue(_make_junction(link, real))
            try:
                with self.assertRaises(StateSecurityError):
                    SecureStateRoot(link)
            finally:
                os.rmdir(link)

            normal = base / "normal"
            normal.mkdir()
            auth_link = normal / "auth"
            self.assertTrue(_make_junction(auth_link, real))
            try:
                with self.assertRaises(StateSecurityError):
                    SecureStateRoot(normal)
            finally:
                os.rmdir(auth_link)

    def test_state_directories_have_protected_current_user_acl(self) -> None:
        if os.name != "nt":
            self.skipTest("Windows ACL check")
        with tempfile.TemporaryDirectory(prefix="adbflow-acl-g1-") as temp:
            root = SecureStateRoot(Path(temp) / "state")
            sid = _windows_sid()
            for path in [root.root, root.directory("auth"), root.directory("locks"), root.directory("intents"), root.directory("intent-history")]:
                sddl = _dacl_sddl(path)
                self.assertTrue(sddl.startswith("D:P"), sddl)
                self.assertEqual(sddl.count(sid), 1, sddl)

    def test_default_state_root_uses_known_folder_not_environment_override(self) -> None:
        actual = default_state_root()
        with mock.patch.dict(os.environ, {"LOCALAPPDATA": r"C:\Users\public\attacker-state", "ADBFLOW_STATE_DIR": r"C:\Users\public\attacker-state"}, clear=False):
            self.assertEqual(default_state_root(), actual)
        self.assertEqual(actual.parts[-2:], ("AdbFlow", "phase1"))

    def test_canonical_key_never_contains_raw_serial(self) -> None:
        from adbflow.redaction import canonical_device_key
        self.assertNotIn(SERIAL, canonical_device_key(SERIAL))
        self.assertEqual(len(canonical_device_key(SERIAL)), 64)


if __name__ == "__main__":
    unittest.main()
