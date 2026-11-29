from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from app import models_info as mi


class ModelsRegistryTests(unittest.TestCase):
    def test_short_revision(self) -> None:
        self.assertEqual(mi.short_revision("abcdef012345"), "abcdef0")
        self.assertEqual(mi.short_revision(""), "неизвестна")
        self.assertEqual(mi.short_revision("unknown"), "неизвестна")

    def test_record_and_list_installed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with mock.patch.object(mi, "models_dir", return_value=root):
                # fake cached model files
                model_dir = root / "models--Systran--faster-whisper-small"
                model_dir.mkdir()
                (model_dir / "model.bin").write_bytes(b"x" * 2_000_000)
                mi.record_installed_revision("small", "abc1234567890")
                data = json.loads((root / "installed.json").read_text(encoding="utf-8"))
                self.assertEqual(data["small"]["revision"], "abc1234567890")
                installed = mi.list_installed_models()
                self.assertEqual(len(installed), 1)
                self.assertEqual(installed[0].name, "small")
                self.assertEqual(installed[0].short_revision, "abc1234")

    def test_local_revision_from_hf_refs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with mock.patch.object(mi, "models_dir", return_value=root):
                cache = root / "models--Systran--faster-whisper-medium"
                (cache / "refs").mkdir(parents=True)
                (cache / "snapshots" / "deadbeefcafebabe0123456789abcdef01234567").mkdir(parents=True)
                (cache / "refs" / "main").write_text(
                    "deadbeefcafebabe0123456789abcdef01234567\n",
                    encoding="utf-8",
                )
                (cache / "snapshots" / "deadbeefcafebabe0123456789abcdef01234567" / "model.bin").write_bytes(
                    b"x" * 2_000_000
                )
                rev = mi.local_revision("medium")
                self.assertEqual(rev, "deadbeefcafebabe0123456789abcdef01234567")
                data = json.loads((root / "installed.json").read_text(encoding="utf-8"))
                self.assertEqual(data["medium"]["revision"], rev)
                installed = mi.list_installed_models()
                self.assertEqual(installed[0].short_revision, "deadbee")

    def test_local_revision_from_snapshots_without_refs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with mock.patch.object(mi, "models_dir", return_value=root):
                snap = (
                    root
                    / "models--Systran--faster-whisper-base"
                    / "snapshots"
                    / "aaaabbbbccccddddeeeeffff0000111122223333"
                )
                snap.mkdir(parents=True)
                (snap / "model.bin").write_bytes(b"x" * 2_000_000)
                rev = mi.local_revision("base")
                self.assertEqual(rev, "aaaabbbbccccddddeeeeffff0000111122223333")

    def test_update_available(self) -> None:
        item = mi.InstalledModel(name="small", revision="aaa", remote_revision="bbb", size_gb=0.5)
        self.assertTrue(item.update_available)
        item2 = mi.InstalledModel(name="small", revision="aaa", remote_revision="aaa", size_gb=0.5)
        self.assertFalse(item2.update_available)

    def test_promote_staged_model_keeps_old_until_ready(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with mock.patch.object(mi, "models_dir", return_value=root):
                folder = mi.hf_cache_folder_name("tiny")
                live = root / folder
                (live / "snapshots" / "oldrev").mkdir(parents=True)
                (live / "snapshots" / "oldrev" / "model.bin").write_bytes(b"o" * 2_000_000)

                staging = root / ".update-staging-tiny"
                staged = staging / folder
                (staged / "snapshots" / "newrev").mkdir(parents=True)
                (staged / "snapshots" / "newrev" / "model.bin").write_bytes(b"n" * 2_000_000)

                promoted = mi.promote_staged_model("tiny", staging)
                self.assertEqual(promoted, live)
                self.assertTrue((live / "snapshots" / "newrev" / "model.bin").exists())
                self.assertFalse((live / "snapshots" / "oldrev").exists())
                self.assertFalse((root / f"{folder}.bak").exists())

    def test_promote_staged_model_aborts_if_incomplete(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with mock.patch.object(mi, "models_dir", return_value=root):
                folder = mi.hf_cache_folder_name("tiny")
                live = root / folder
                (live / "snapshots" / "oldrev").mkdir(parents=True)
                (live / "snapshots" / "oldrev" / "model.bin").write_bytes(b"o" * 2_000_000)

                staging = root / ".update-staging-tiny"
                staging.mkdir()
                with self.assertRaises(RuntimeError):
                    mi.promote_staged_model("tiny", staging)
                self.assertTrue((live / "snapshots" / "oldrev" / "model.bin").exists())


if __name__ == "__main__":
    unittest.main()
