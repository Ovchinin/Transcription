from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from app import platform_paths


class PlatformPathsTests(unittest.TestCase):
    def test_macos_support_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            with mock.patch.object(platform_paths, "is_macos", return_value=True), mock.patch.object(
                platform_paths, "is_windows", return_value=False
            ), mock.patch.object(platform_paths, "is_linux", return_value=False), mock.patch.object(
                Path, "home", return_value=home
            ):
                path = platform_paths.app_support_dir()
            self.assertEqual(path, home / "Library" / "Application Support" / "Транскрибация")
            self.assertTrue(path.is_dir())

    def test_windows_support_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            local = Path(tmp) / "Local"
            local.mkdir()
            with mock.patch.object(platform_paths, "is_macos", return_value=False), mock.patch.object(
                platform_paths, "is_windows", return_value=True
            ), mock.patch.object(platform_paths, "is_linux", return_value=False), mock.patch.dict(
                os.environ, {"LOCALAPPDATA": str(local)}, clear=False
            ):
                path = platform_paths.app_support_dir()
            self.assertEqual(path, local / "Transkribaciya")
            self.assertTrue(path.is_dir())

    def test_linux_xdg_support_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            xdg = Path(tmp) / "share"
            with mock.patch.object(platform_paths, "is_macos", return_value=False), mock.patch.object(
                platform_paths, "is_windows", return_value=False
            ), mock.patch.object(platform_paths, "is_linux", return_value=True), mock.patch.dict(
                os.environ, {"XDG_DATA_HOME": str(xdg)}, clear=False
            ):
                path = platform_paths.app_support_dir()
            self.assertEqual(path, xdg / "transkribaciya")
            self.assertTrue(path.is_dir())

    def test_sys_platform_is_mac_matches_settings(self) -> None:
        from app import settings

        self.assertEqual(settings.sys_platform_is_mac(), platform_paths.is_macos())


if __name__ == "__main__":
    unittest.main()
