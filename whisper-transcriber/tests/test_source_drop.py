"""Валидация drag-and-drop источника."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.source_drop import parse_drop_paths, validate_source_paths


class SourceDropTests(unittest.TestCase):
    def test_parse_splitlist_braced_spaces(self) -> None:
        def splitlist(raw: str):
            # Упрощённый аналог tk.splitlist для теста
            if raw.startswith("{") and raw.endswith("}"):
                return [raw[1:-1]]
            return raw.split()

        self.assertEqual(
            parse_drop_paths("{/tmp/my file.mp4}", splitlist=splitlist),
            ["/tmp/my file.mp4"],
        )
        self.assertEqual(
            parse_drop_paths("/a.mp4 /b.mp4", splitlist=splitlist),
            ["/a.mp4", "/b.mp4"],
        )

    def test_one_supported_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "clip.mp4"
            path.write_bytes(b"x")
            result = validate_source_paths([str(path)])
            self.assertTrue(result.ok)
            self.assertEqual(result.path, path.resolve())

    def test_reject_multiple(self) -> None:
        result = validate_source_paths(["/a.mp4", "/b.mp4"])
        self.assertFalse(result.ok)
        self.assertIn("один файл", (result.error or "").lower())

    def test_reject_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            result = validate_source_paths([tmp])
            self.assertFalse(result.ok)
            self.assertIn("папка", (result.error or "").lower())

    def test_reject_unsupported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "note.pdf"
            path.write_bytes(b"x")
            result = validate_source_paths([str(path)])
            self.assertFalse(result.ok)
            self.assertIn("не поддерживается", (result.error or "").lower())


if __name__ == "__main__":
    unittest.main()
