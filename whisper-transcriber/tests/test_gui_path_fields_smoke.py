"""Smoke: окно строится, поля Источник/Результат тянутся до кнопок."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock


@unittest.skipUnless(os.environ.get("DISPLAY") or os.environ.get("FORCE_GUI_TEST"), "needs display")
class GuiPathFieldsSmokeTests(unittest.TestCase):
    def test_app_builds_and_path_entries_reach_buttons(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            support = Path(tmp) / "support"
            support.mkdir()
            with mock.patch("app.settings.app_support_dir", return_value=support):
                with mock.patch("app.gui.check_dependencies") as check:
                    from app.installer import DependencyStatus

                    check.return_value = DependencyStatus(
                        python_ok=True,
                        ffmpeg_ok=True,
                        whisper_ok=True,
                        ffmpeg_path="/usr/bin/ffmpeg",
                        details=["ok"],
                    )
                    from app.gui import WhisperApp

                    app = WhisperApp()
                    try:
                        app.update()
                        app.update_idletasks()
                        for _ in range(4):
                            app._sync_path_entry_widths()
                            app.update_idletasks()

                        self.assertTrue(hasattr(app, "drop_zone"))
                        self.assertEqual(app.drop_title.cget("text"), "Перетащите файл сюда")

                        # Правые края кнопок строк выровнены
                        self.assertLessEqual(
                            abs(
                                app.pick_source_btn.winfo_rootx()
                                + app.pick_source_btn.winfo_width()
                                - (
                                    app.installed_models_btn.winfo_rootx()
                                    + app.installed_models_btn.winfo_width()
                                )
                            ),
                            2,
                        )

                        for entry, btn in (
                            (app.source_entry, app.pick_source_btn),
                            (app.output_entry, app.pick_output_btn),
                        ):
                            gap = btn.winfo_rootx() - (entry.winfo_rootx() + entry.winfo_width())
                            self.assertLessEqual(
                                gap,
                                16,
                                msg=f"gap={gap}px between entry and button",
                            )
                            self.assertGreaterEqual(gap, 0, msg=f"overlap gap={gap}")
                            self.assertGreater(entry.winfo_width(), 450)
                    finally:
                        app.destroy()


if __name__ == "__main__":
    unittest.main()
