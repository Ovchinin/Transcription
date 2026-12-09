from __future__ import annotations

import subprocess
import sys
import threading
import time
import tkinter as tk
import tkinter.filedialog as filedialog
import tkinter.messagebox as messagebox
from pathlib import Path

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageTk

from . import __version__
from .engine import ProgressUpdate, TranscriptionCancelled, transcribe_media
from .export import SAVE_AS_FILETYPES, resolve_export_path, write_export
from .installer import DependencyStatus, check_dependencies, ensure_dependencies
from .models_info import (
    MODEL_ORDER,
    all_models_legend,
    format_avg_wait,
    format_size_gb,
    get_model_info,
    is_model_cached,
    model_label_for_ui,
)
from .models_panel import ModelsPanel
from .settings import AppSettings
from .setup_dialog import ask_whisper_install_consent
from .source_drop import parse_drop_paths, validate_source_paths
from .theme import (
    COLOR,
    GHOST_BTN,
    PRIMARY_BTN,
    SECONDARY_BTN,
    F,
    apply_appearance,
    letter_spaced,
)


VIDEO_TYPES = [
    ("Видео / аудио", "*.mp4 *.mov *.m4v *.mkv *.avi *.webm *.mp3 *.m4a *.wav *.aac *.flac"),
    ("Все файлы", "*.*"),
]

_DROP_IDLE_TITLE = "Перетащите файл сюда"
_DROP_IDLE_HINT = "или нажмите «Выбрать»"
_DROP_ACTIVE_TITLE = "Отпустите, чтобы выбрать источник"
_DROP_ACTIVE_HINT = "Один видео или аудиофайл"

MODEL_CHOICES = list(MODEL_ORDER)
MODEL_MENU_VALUES = [model_label_for_ui(name) for name in MODEL_CHOICES]

_COPY_BTN_LABEL = "Скопировать результат"
_COPIED_BTN_LABEL = "Скопировано"
_SAVE_AS_LABEL = "Сохранить как…"
# «Предложение» + «тоньше и меньше»: 11 px, ~1 px stroke, серый
_ICON_PX = 11
_CHEVRON_PX = 16  # крупнее и у правого края поля модели
_ICON_LIGHT = (160, 154, 144, 255)  # средний серый на тёплом камне
_ICON_DARK = (170, 164, 154, 255)
_CHEVRON_LIGHT = (111, 106, 98, 255)  # чуть контрастнее, чтобы был виден
_CHEVRON_DARK = (196, 190, 180, 255)


def _hairline(size: int) -> int:
    """~1–1.5 px на экране при master 5×."""
    return max(1, round(size / 20))


def _draw_copy_glyph(size: int, fill: tuple[int, int, int, int]) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    stroke = _hairline(size)
    radius = max(1, round(size / 16))
    draw.rounded_rectangle(
        (size * 0.30, size * 0.08, size * 0.92, size * 0.70),
        radius=radius,
        outline=fill,
        width=stroke,
    )
    draw.rounded_rectangle(
        (size * 0.08, size * 0.30, size * 0.70, size * 0.92),
        radius=radius,
        outline=fill,
        width=stroke,
    )
    return img


def _draw_check_glyph(size: int, fill: tuple[int, int, int, int]) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    w = _hairline(size)
    points = [
        (size * 0.18, size * 0.52),
        (size * 0.40, size * 0.74),
        (size * 0.84, size * 0.26),
    ]
    draw.line(points, fill=fill, width=w, joint="curve")
    return img


def _draw_chevron_glyph(
    size: int,
    fill: tuple[int, int, int, int],
    *,
    up: bool = False,
) -> Image.Image:
    """Стрелка выбора модели — чуть жирнее, вниз/вверх."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    w = max(3, round(size / 11))
    if up:
        points = [
            (size * 0.18, size * 0.64),
            (size * 0.50, size * 0.32),
            (size * 0.82, size * 0.64),
        ]
    else:
        points = [
            (size * 0.18, size * 0.36),
            (size * 0.50, size * 0.68),
            (size * 0.82, size * 0.36),
        ]
    draw.line(points, fill=fill, width=w, joint="curve")
    return img


def _make_btn_icon(kind: str = "copy") -> ctk.CTkImage:
    if kind == "chevron_up":
        master = _CHEVRON_PX * 5
        return ctk.CTkImage(
            light_image=_draw_chevron_glyph(master, _CHEVRON_LIGHT, up=True),
            dark_image=_draw_chevron_glyph(master, _CHEVRON_DARK, up=True),
            size=(_CHEVRON_PX, _CHEVRON_PX),
        )
    drawers = {
        "copy": (_draw_copy_glyph, _ICON_PX, _ICON_LIGHT, _ICON_DARK),
        "check": (_draw_check_glyph, _ICON_PX, _ICON_LIGHT, _ICON_DARK),
        "chevron": (
            lambda s, f: _draw_chevron_glyph(s, f, up=False),
            _CHEVRON_PX,
            _CHEVRON_LIGHT,
            _CHEVRON_DARK,
        ),
    }
    drawer, px, light, dark = drawers.get(kind, drawers["copy"])
    master = px * 5
    return ctk.CTkImage(
        light_image=drawer(master, light),
        dark_image=drawer(master, dark),
        size=(px, px),
    )


def _model_name_from_menu(label: str) -> str:
    name = (label or "").split(" — ", 1)[0].strip()
    return name if name in MODEL_CHOICES else "small"


def _fmt_eta(seconds: float | None) -> str:
    if seconds is None:
        return "—"
    seconds = max(0, int(seconds))
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h} ч {m:02d} мин"
    if m:
        return f"{m} мин {s:02d} с"
    return f"{s} с"


def _fmt_speed(speed_x: float | None) -> str:
    if speed_x is None or speed_x <= 0:
        return "—"
    return f"{speed_x:.2f}×"


class WhisperApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        apply_appearance()
        self.configure(fg_color=COLOR["bg"])

        self.title(f"Транскрибация {__version__}")
        self.geometry("860x860")
        self.minsize(760, 740)
        self._wm_icon_photo = None
        self._apply_window_icon()

        self.settings = AppSettings.load()
        self.source_path: Path | None = None
        self.cancel_event = threading.Event()
        self.worker: threading.Thread | None = None
        self._last_tick = time.time()
        self._last_result_text = ""
        self._last_result_stem = "transcript"
        self._drop_hover = False
        self._drop_enter_depth = 0
        self._dnd_enabled = False

        self._build()
        self.after(50, self._setup_source_dnd)
        self.after(200, self._bootstrap_deps)

    def _apply_window_icon(self) -> None:
        """Иконка окна/диалогов — логотип приложения, не ракета Python."""
        resources = Path(__file__).resolve().parent.parent / "resources"
        for name in ("AppIcon-256.png", "AppIcon-128.png", "AppIcon-512.png", "AppIcon-64.png"):
            path = resources / name
            if not path.is_file():
                continue
            try:
                img = Image.open(path).convert("RGBA")
                photo = ImageTk.PhotoImage(img)
                self.iconphoto(True, photo)
                self._wm_icon_photo = photo
            except Exception:
                continue
            break

    def _alert_info(self, title: str, body: str) -> None:
        """Инфо-диалог без иконки Python (на macOS — системный display dialog)."""
        if sys.platform == "darwin":
            script = (
                "on run argv\n"
                "  set theTitle to item 1 of argv\n"
                "  set theBody to item 2 of argv\n"
                '  display dialog theBody with title theTitle buttons {"OK"} '
                "default button 1\n"
                "end run\n"
            )
            try:
                subprocess.run(
                    ["osascript", "-e", script, title, body],
                    check=False,
                    capture_output=True,
                    text=True,
                )
                return
            except Exception:
                pass
        messagebox.showinfo(title, body, parent=self)

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        # —— Editorial hero ——
        hero = ctk.CTkFrame(self, fg_color="transparent")
        hero.grid(row=0, column=0, sticky="ew", padx=40, pady=(32, 6))
        hero.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            hero,
            text=letter_spaced("Транскрибация"),
            font=F(28),  # Avenir Next + разрядка — буквы не слипаются
            text_color=COLOR["ink"],
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            hero,
            text="Видео и аудио → читаемый русский текст. Локально, через Whisper.",
            font=F(13),
            text_color=COLOR["muted"],
            anchor="w",
            justify="left",
            wraplength=760,
        ).grid(row=1, column=0, sticky="w", pady=(8, 0))

        ctk.CTkFrame(hero, height=2, width=56, fg_color=COLOR["ink"], corner_radius=1).grid(
            row=2, column=0, sticky="w", pady=(16, 0)
        )

        # —— Зона-дроп (между hero и формой) ——
        self._build_drop_zone()

        # —— Form ——
        # Колонки: подпись | строка (поле + кнопка). Кнопки справа на одной линии,
        # поля Источник/Результат тянутся до своей кнопки (без общей широкой col=2).
        form = ctk.CTkFrame(self, fg_color="transparent")
        form.grid(row=2, column=0, sticky="ew", padx=40, pady=(10, 4))
        form.grid_columnconfigure(1, weight=1)

        def _label(row: int, text: str) -> None:
            ctk.CTkLabel(
                form,
                text=text,
                font=F(12),
                text_color=COLOR["muted"],
                anchor="w",
                width=88,
            ).grid(row=row, column=0, sticky="nw", padx=(0, 14), pady=(10, 0))

        def _row_host(row: int, *, pady) -> ctk.CTkFrame:
            host = ctk.CTkFrame(form, fg_color="transparent")
            host.grid(row=row, column=1, sticky="ew", pady=pady)
            return host

        _label(0, "Источник")
        self.source_var = tk.StringVar(value="Файл не выбран")
        self.source_row = _row_host(0, pady=6)
        self.source_row.grid_columnconfigure(0, weight=1)
        self.source_entry = ctk.CTkEntry(
            self.source_row,
            textvariable=self.source_var,
            state="readonly",
            font=F(13),
            fg_color=COLOR["surface"],
            border_color=COLOR["entry_border"],
            border_width=1,
            text_color=COLOR["ink"],
            corner_radius=8,
            height=36,
            width=400,
        )
        self.source_entry.grid(row=0, column=0, sticky="ew")
        self.pick_source_btn = ctk.CTkButton(
            self.source_row,
            text="Выбрать",
            width=104,
            height=36,
            font=F(13),
            command=self._pick_source,
            **SECONDARY_BTN,
        )
        self.pick_source_btn.grid(row=0, column=1, padx=(10, 0))

        _label(1, "Результат")
        self.output_var = tk.StringVar(value=self.settings.output_dir)
        self.output_row = _row_host(1, pady=(6, 0))
        self.output_row.grid_columnconfigure(0, weight=1)
        self.output_entry = ctk.CTkEntry(
            self.output_row,
            textvariable=self.output_var,
            font=F(13),
            fg_color=COLOR["surface"],
            border_color=COLOR["entry_border"],
            border_width=1,
            text_color=COLOR["ink"],
            corner_radius=8,
            height=36,
            width=400,
        )
        self.output_entry.grid(row=0, column=0, sticky="ew")
        self.pick_output_btn = ctk.CTkButton(
            self.output_row,
            text="Куда",
            width=104,
            height=36,
            font=F(13),
            command=self._pick_output,
            **SECONDARY_BTN,
        )
        self.pick_output_btn.grid(row=0, column=1, padx=(10, 0))

        self._path_width_pairs = (
            (self.source_row, self.source_entry, self.pick_source_btn),
            (self.output_row, self.output_entry, self.pick_output_btn),
        )
        self._path_entry_widths: dict[int, int] = {}
        self._path_width_job: str | None = None
        form.bind("<Configure>", self._schedule_path_entry_widths, add="+")
        self.bind("<Configure>", self._schedule_path_entry_widths, add="+")
        self.source_row.bind("<Configure>", self._schedule_path_entry_widths, add="+")
        self.output_row.bind("<Configure>", self._schedule_path_entry_widths, add="+")
        self.after(80, self._sync_path_entry_widths)
        self.after(250, self._sync_path_entry_widths)

        ctk.CTkLabel(
            form,
            text="По умолчанию результат сохраняется в текстовом файле (.txt).",
            font=F(11),
            text_color=COLOR["faint"],
            anchor="w",
            justify="left",
            wraplength=560,
        ).grid(row=2, column=1, sticky="w", pady=(4, 2))

        _label(3, "Модель")
        initial_model = self.settings.model_size if self.settings.model_size in MODEL_CHOICES else "small"
        self.model_var = tk.StringVar(value=model_label_for_ui(initial_model))
        self._chevron_down = _make_btn_icon("chevron")
        self._chevron_up = _make_btn_icon("chevron_up")
        self._model_menu_open = False
        self._model_dropdown: ctk.CTkToplevel | None = None
        self._model_menu_armed = False
        self._model_menu_ignore_until = 0.0
        self._model_field_width = 340

        self.model_row = _row_host(3, pady=6)
        self.model_row.grid_columnconfigure(1, weight=1)
        # Одно поле: текст слева, шеврон у правого края без отдельной заливки
        self.model_field = ctk.CTkFrame(
            self.model_row,
            width=self._model_field_width,
            height=36,
            fg_color=COLOR["surface"],
            border_width=1,
            border_color=COLOR["entry_border"],
            corner_radius=8,
        )
        self.model_field.grid(row=0, column=0, sticky="w")
        self.model_field.grid_propagate(False)
        self.model_field.grid_columnconfigure(0, weight=1)
        self.model_field.grid_rowconfigure(0, weight=1)

        self.model_label = ctk.CTkLabel(
            self.model_field,
            textvariable=self.model_var,
            anchor="w",
            justify="left",
            font=F(13),
            text_color=COLOR["ink"],
            fg_color="transparent",
        )
        self.model_label.grid(row=0, column=0, sticky="nsew", padx=(12, 4), pady=1)
        self.model_label.bind("<ButtonRelease-1>", self._on_model_field_click)

        self.model_chevron_btn = ctk.CTkButton(
            self.model_field,
            text="",
            image=self._chevron_down,
            width=28,
            height=34,
            fg_color=COLOR["surface"],
            hover_color=COLOR["surface"],
            border_width=0,
            corner_radius=0,
            command=self._toggle_model_menu,
        )
        self.model_chevron_btn.grid(row=0, column=1, sticky="e", padx=(0, 6), pady=1)
        self.model_field.bind("<ButtonRelease-1>", self._on_model_field_click)

        ctk.CTkFrame(self.model_row, fg_color="transparent", height=1).grid(
            row=0, column=1, sticky="ew"
        )

        self.installed_models_btn = ctk.CTkButton(
            self.model_row,
            text="Установленные модели",
            width=168,
            height=36,
            font=F(12),
            command=self._open_installed_models,
            **SECONDARY_BTN,
        )
        self.installed_models_btn.grid(row=0, column=2, padx=(10, 0))
        self._models_panel: ModelsPanel | None = None
        self._models_bg_status: str | None = None
        # Один обработчик снаружи — без add="+" на каждый open (иначе копится)
        self.bind("<Button-1>", self._on_root_click_close_model, add="+")

        self.model_hint = ctk.CTkLabel(
            form,
            text="",
            font=F(12),
            text_color=COLOR["faint"],
            anchor="w",
            justify="left",
            wraplength=580,
        )
        self.model_hint.grid(row=4, column=1, sticky="w", pady=(0, 2))

        self._models_info_expanded = False
        self.models_toggle_btn = ctk.CTkButton(
            form,
            text="Больше о моделях",
            anchor="w",
            font=F(12),
            height=26,
            command=self._toggle_models_info,
            **GHOST_BTN,
        )
        self.models_toggle_btn.grid(row=5, column=1, sticky="w", pady=(2, 2))

        self.models_legend = ctk.CTkLabel(
            form,
            text=all_models_legend(),
            font=F(12),
            text_color=COLOR["muted"],
            anchor="w",
            justify="left",
            wraplength=600,
        )
        self._refresh_model_hint()

        self.notify_var = tk.BooleanVar(value=self.settings.notify_on_complete)
        # «Предложение»: светло-серый бокс, тонкая серая галочка, 14 px
        ctk.CTkCheckBox(
            form,
            text="Получить уведомление об окончании выполнения операции",
            variable=self.notify_var,
            command=self._persist_form_settings,
            font=F(12),
            text_color=COLOR["muted"],
            fg_color=("#D8D4CC", "#3A3732"),
            hover_color=("#CBC6BC", "#45423C"),
            border_color=("#B0AAA0", "#5A554E"),
            border_width=1,
            checkmark_color=("#7A756C", "#C4BEB4"),
            checkbox_width=14,
            checkbox_height=14,
            corner_radius=3,
            height=22,
        ).grid(row=7, column=1, sticky="w", pady=(12, 4))

        actions = ctk.CTkFrame(form, fg_color="transparent")
        actions.grid(row=8, column=0, columnspan=2, sticky="e", pady=(16, 4))
        self.install_btn = ctk.CTkButton(
            actions,
            text="Установить Whisper",
            width=168,
            height=36,
            font=F(13),
            command=self._offer_install,
            **SECONDARY_BTN,
        )
        self.install_btn.grid(row=0, column=0, padx=(0, 8))
        self.install_btn.grid_remove()

        self.cancel_btn = ctk.CTkButton(
            actions,
            text="Отмена",
            width=96,
            height=36,
            font=F(13),
            command=self._cancel,
            state="disabled",
            **SECONDARY_BTN,
        )
        self.cancel_btn.grid(row=0, column=1, padx=(0, 8))

        self.start_btn = ctk.CTkButton(
            actions,
            text="Транскрибировать",
            width=168,
            height=36,
            font=F(13),
            command=self._start,
            **PRIMARY_BTN,
        )
        self.start_btn.grid(row=0, column=2)

        # —— Result ——
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=3, column=0, sticky="nsew", padx=40, pady=(10, 28))
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(4, weight=1)

        ctk.CTkFrame(body, height=1, fg_color=COLOR["line"], corner_radius=0).grid(
            row=0, column=0, sticky="ew"
        )

        self.stage_label = ctk.CTkLabel(
            body,
            text="Ожидание файла",
            font=F(12),
            text_color=COLOR["muted"],
            anchor="w",
        )
        self.stage_label.grid(row=1, column=0, sticky="ew", pady=(14, 6))

        self.progress = ctk.CTkProgressBar(
            body,
            height=4,
            corner_radius=2,
            progress_color=COLOR["progress"],
            fg_color=COLOR["progress_track"],
        )
        self.progress.grid(row=2, column=0, sticky="ew", pady=(0, 6))
        self.progress.set(0)

        stats = ctk.CTkFrame(body, fg_color="transparent")
        stats.grid(row=3, column=0, sticky="ew", pady=(0, 10))
        for i in range(3):
            stats.grid_columnconfigure(i, weight=1)

        self.pct_label = ctk.CTkLabel(stats, text="0%", font=F(12), text_color=COLOR["faint"])
        self.pct_label.grid(row=0, column=0, sticky="w")
        self.speed_label = ctk.CTkLabel(
            stats, text="Скорость: —", font=F(12), text_color=COLOR["faint"]
        )
        self.speed_label.grid(row=0, column=1)
        self.eta_label = ctk.CTkLabel(
            stats, text="Осталось: —", font=F(12), text_color=COLOR["faint"]
        )
        self.eta_label.grid(row=0, column=2, sticky="e")

        result_panel = ctk.CTkFrame(
            body,
            fg_color=COLOR["surface"],
            border_width=0,
            corner_radius=12,
        )
        result_panel.grid(row=4, column=0, sticky="nsew")
        result_panel.grid_columnconfigure(0, weight=1)
        result_panel.grid_rowconfigure(1, weight=1)

        self.result_title = ctk.CTkLabel(
            result_panel,
            text="Результат работы",
            anchor="w",
            font=F(14),
            text_color=COLOR["ink"],
        )
        self.result_title.grid(row=0, column=0, sticky="w", padx=18, pady=(16, 6))

        self.preview = ctk.CTkTextbox(
            result_panel,
            wrap="word",
            font=F(13),
            fg_color=COLOR["surface"],
            text_color=COLOR["ink"],
            border_width=0,
            corner_radius=0,
            scrollbar_button_color=COLOR["line"],
            scrollbar_button_hover_color=COLOR["muted"],
        )
        self.preview.grid(row=1, column=0, sticky="nsew", padx=14, pady=(0, 8))
        self.preview.insert("1.0", "Здесь появится результат транскрибации.\n")
        self.preview.configure(state="disabled")
        self._result_ready = False

        result_actions = ctk.CTkFrame(body, fg_color="transparent")
        result_actions.grid(row=5, column=0, sticky="ew", pady=(10, 0))
        result_actions.grid_columnconfigure(0, weight=1)

        self._copy_icon = _make_btn_icon("copy")
        self._copied_icon = _make_btn_icon("check")
        self.copy_btn = ctk.CTkButton(
            result_actions,
            text=_COPY_BTN_LABEL,
            image=self._copy_icon,
            compound="left",
            width=210,
            height=34,
            font=F(12),
            command=self._copy_result,
            state="disabled",
            fg_color=COLOR["surface"],
            hover_color=COLOR["muted_surface"],
            text_color=COLOR["muted"],
            text_color_disabled=COLOR["faint"],
            border_width=1,
            border_color=COLOR["line"],
            corner_radius=8,
        )
        self.copy_btn.grid(row=0, column=0, sticky="w")

        self.save_as_btn = ctk.CTkButton(
            result_actions,
            text=_SAVE_AS_LABEL,
            width=140,
            height=34,
            font=F(12),
            command=self._save_as,
            state="disabled",
            **SECONDARY_BTN,
        )
        self.save_as_btn.grid(row=0, column=1, sticky="e")

    def _bootstrap_deps(self) -> None:
        status = check_dependencies()
        self._apply_deps_status(status)
        if not status.ready:
            self.after(100, lambda: self._offer_install(status=status, auto_prompt=True))

    def _apply_deps_status(self, status: DependencyStatus) -> None:
        if status.ready:
            self.install_btn.grid_remove()
            self.start_btn.configure(state="normal")
        else:
            self.install_btn.grid()
            self.start_btn.configure(state="disabled")

    def _offer_install(
        self,
        status: DependencyStatus | None = None,
        auto_prompt: bool = False,
    ) -> None:
        if self.worker and self.worker.is_alive():
            return
        status = status or check_dependencies()
        if status.ready:
            self._apply_deps_status(status)
            if not auto_prompt:
                messagebox.showinfo("Готово", "Whisper уже установлен и готов к работе.")
            return

        consented = ask_whisper_install_consent(self, status)
        if not consented:
            self.install_btn.grid()
            self.start_btn.configure(state="disabled")
            return

        self._install_deps()

    def _reset_secondary_button(self, button: ctk.CTkButton | None) -> None:
        """Сброс залипшего hover после диалога/панели — цвет только от наведения."""
        if button is None:
            return
        try:
            button.configure(
                fg_color=SECONDARY_BTN["fg_color"],
                hover_color=SECONDARY_BTN["hover_color"],
            )
            # Сбросить внутренний hover-флаг CTk, если мышь уже не над кнопкой
            on_leave = getattr(button, "_on_leave", None)
            if callable(on_leave):
                on_leave(None)
        except Exception:
            pass

    def _schedule_path_entry_widths(self, _event: tk.Event | None = None) -> None:
        if self._path_width_job is not None:
            try:
                self.after_cancel(self._path_width_job)
            except Exception:
                pass
        self._path_width_job = self.after_idle(self._sync_path_entry_widths)

    def _sync_path_entry_widths(self) -> None:
        """Подогнать поля Источник/Результат до кнопки в той же строке."""
        self._path_width_job = None
        pairs = getattr(self, "_path_width_pairs", None)
        if not pairs:
            return
        for host, entry, btn in pairs:
            try:
                host.update_idletasks()
                host_w = int(host.winfo_width())
                btn_w = int(btn.winfo_width()) or 104
                if host_w < 80:
                    continue
                target = max(180, host_w - btn_w - 10 - 2)
            except Exception:
                continue
            prev = self._path_entry_widths.get(id(entry), 0)
            if abs(target - prev) < 4:
                continue
            self._path_entry_widths[id(entry)] = target
            try:
                entry.configure(width=target)
            except Exception:
                pass

    def _build_drop_zone(self) -> None:
        """Отдельная зона-дроп над формой; «Выбрать» остаётся в строке Источник."""
        self.drop_zone = ctk.CTkFrame(
            self,
            fg_color=COLOR["surface"],
            border_width=1,
            border_color=COLOR["entry_border"],
            corner_radius=8,
            height=72,
        )
        self.drop_zone.grid(row=1, column=0, sticky="ew", padx=40, pady=(14, 0))
        self.drop_zone.grid_propagate(False)
        self.drop_zone.grid_columnconfigure(0, weight=1)
        self.drop_zone.grid_rowconfigure(0, weight=1)
        self.drop_zone.grid_rowconfigure(1, weight=1)

        self.drop_title = ctk.CTkLabel(
            self.drop_zone,
            text=_DROP_IDLE_TITLE,
            font=F(13),
            text_color=COLOR["ink"],
            anchor="center",
        )
        self.drop_title.grid(row=0, column=0, sticky="sew", padx=16, pady=(12, 0))
        self.drop_hint = ctk.CTkLabel(
            self.drop_zone,
            text=_DROP_IDLE_HINT,
            font=F(11),
            text_color=COLOR["faint"],
            anchor="center",
        )
        self.drop_hint.grid(row=1, column=0, sticky="new", padx=16, pady=(2, 12))

        # Клик по зоне = тот же сценарий, что «Выбрать»
        for widget in (self.drop_zone, self.drop_title, self.drop_hint):
            widget.bind("<ButtonRelease-1>", self._on_drop_zone_click, add="+")

    def _set_drop_zone_hover(self, active: bool) -> None:
        self._drop_hover = active
        if active:
            self.drop_zone.configure(
                fg_color=COLOR["muted_surface"],
                border_color=COLOR["accent"],
                border_width=2,
            )
            self.drop_title.configure(text=_DROP_ACTIVE_TITLE, text_color=COLOR["ink"])
            self.drop_hint.configure(text=_DROP_ACTIVE_HINT, text_color=COLOR["muted"])
        else:
            self.drop_zone.configure(
                fg_color=COLOR["surface"],
                border_color=COLOR["entry_border"],
                border_width=1,
            )
            self.drop_title.configure(text=_DROP_IDLE_TITLE, text_color=COLOR["ink"])
            self.drop_hint.configure(text=_DROP_IDLE_HINT, text_color=COLOR["faint"])

    def _setup_source_dnd(self) -> None:
        """Подключить tkinterdnd2 к зоне; без пакета зона остаётся кликабельной."""
        try:
            from tkinterdnd2 import DND_FILES, TkinterDnD
        except Exception:
            self._dnd_enabled = False
            return

        try:
            TkinterDnD.require(self)
            # tkdnd: <<DropEnter>>/<<DropLeave>>, не DragEnter/DragLeave
            targets = (self.drop_zone, self.drop_title, self.drop_hint)
            for widget in targets:
                widget.drop_target_register(DND_FILES)
                widget.dnd_bind("<<DropEnter>>", self._on_source_drop_enter)
                widget.dnd_bind("<<DropPosition>>", self._on_source_drop_position)
                widget.dnd_bind("<<DropLeave>>", self._on_source_drop_leave)
                widget.dnd_bind("<<Drop>>", self._on_source_drop)
            self._dnd_enabled = True
        except Exception:
            self._dnd_enabled = False

    def _on_drop_zone_click(self, _event=None) -> None:
        self._pick_source()

    def _dnd_action(self, event) -> str:
        action = getattr(event, "action", None) if event is not None else None
        return action or "copy"

    def _on_source_drop_enter(self, event=None):
        # Счётчик: при переходе title↔hint Leave/Enter идут подряд — без мигания.
        self._drop_enter_depth += 1
        self._set_drop_zone_hover(True)
        # DropEnter обязан вернуть action, иначе tkdnd откажется от drop.
        return self._dnd_action(event)

    def _on_source_drop_position(self, event=None):
        if not self._drop_hover:
            self._set_drop_zone_hover(True)
        return self._dnd_action(event)

    def _on_source_drop_leave(self, _event=None):
        self._drop_enter_depth = max(0, self._drop_enter_depth - 1)
        if self._drop_enter_depth == 0:
            self._set_drop_zone_hover(False)

    def _on_source_drop(self, event) -> str:
        self._drop_enter_depth = 0
        self._set_drop_zone_hover(False)
        if self.worker and self.worker.is_alive():
            messagebox.showinfo(
                "Источник",
                "Дождитесь окончания транскрибации.",
                parent=self,
            )
            return "refuse_drop"

        raw = getattr(event, "data", "") or ""
        paths = parse_drop_paths(raw, splitlist=self.tk.splitlist)
        result = validate_source_paths(paths)
        if not result.ok or result.path is None:
            messagebox.showwarning(
                "Источник",
                result.error or "Не удалось выбрать файл.",
                parent=self,
            )
            return "refuse_drop"
        self._apply_source_path(result.path)
        return "copy"

    def _apply_source_path(self, path: Path) -> None:
        self.source_path = path
        self.source_var.set(str(path))

    def _pick_source(self) -> None:
        path = filedialog.askopenfilename(title="Выберите видео или аудио", filetypes=VIDEO_TYPES)
        self.after(10, lambda: self._reset_secondary_button(self.pick_source_btn))
        if not path:
            return
        self._apply_source_path(Path(path))

    def _pick_output(self) -> None:
        initial = self.output_var.get() or self.settings.output_dir
        path = filedialog.askdirectory(title="Куда сохранить текст", initialdir=initial)
        self.after(10, lambda: self._reset_secondary_button(self.pick_output_btn))
        if not path:
            return
        self.output_var.set(path)
        self.settings.output_dir = path
        self.settings.save()

    def _selected_model(self) -> str:
        return _model_name_from_menu(self.model_var.get())

    def _open_installed_models(self) -> None:
        self._close_model_menu()
        if self._models_panel is not None and self._models_panel.winfo_exists():
            self._models_panel.lift()
            self._models_panel.focus_force()
            self.after(10, lambda: self._reset_secondary_button(self.installed_models_btn))
            return
        self._models_panel = ModelsPanel(
            self,
            current_model=self._selected_model(),
            on_models_changed=self._refresh_model_hint,
            on_background_status=self._set_models_button_status,
            on_close=lambda: self._reset_secondary_button(self.installed_models_btn),
        )
        self.after(10, lambda: self._reset_secondary_button(self.installed_models_btn))

    def _set_models_button_status(self, status: str | None) -> None:
        self._models_bg_status = status
        if status:
            self.installed_models_btn.configure(text=f"Установленные модели ({status})")
        else:
            self.installed_models_btn.configure(text="Установленные модели")

    def _on_model_field_click(self, _event: tk.Event) -> str:
        self._toggle_model_menu()
        return "break"

    def _toggle_model_menu(self) -> None:
        if self._model_menu_open:
            self._close_model_menu()
        else:
            self._open_model_menu()

    def _set_chevron_open(self, open_: bool) -> None:
        self.model_chevron_btn.configure(image=self._chevron_up if open_ else self._chevron_down)

    def _open_model_menu(self) -> None:
        if self._model_dropdown is not None:
            return
        self.update_idletasks()
        width = max(self.model_field.winfo_width(), self._model_field_width)
        x = self.model_field.winfo_rootx()
        y = self.model_field.winfo_rooty() + self.model_field.winfo_height() - 1

        pop = ctk.CTkToplevel(self)
        pop.withdraw()
        pop.overrideredirect(True)
        # Прозрачный фон окна: иначе квадратные углы Toplevel торчат за скруглением
        try:
            pop.wm_attributes("-transparent", True)
            pop.configure(fg_color="systemTransparent")
            try:
                pop["bg"] = "systemTransparent"
            except Exception:
                pass
        except Exception:
            pop.configure(fg_color=COLOR["bg"])
        try:
            pop.attributes("-topmost", True)
        except Exception:
            pass

        frame = ctk.CTkFrame(
            pop,
            fg_color=COLOR["surface"],
            border_width=1,
            border_color=COLOR["entry_border"],
            corner_radius=8,
            width=width,
        )
        frame.pack(fill="both", expand=True)
        frame.pack_propagate(True)

        current = self.model_var.get()
        row_h = 32
        hover = SECONDARY_BTN["hover_color"]
        # CTkButton hover на overrideredirect macOS ненадёжен — строки как Frame+Label
        row_specs: list[tuple[ctk.CTkFrame, str | tuple]] = []
        for label in MODEL_MENU_VALUES:
            selected = label == current
            base: str | tuple = COLOR["muted_surface"] if selected else COLOR["surface"]
            row = ctk.CTkFrame(
                frame,
                fg_color=base,
                corner_radius=6,
                height=row_h,
                border_width=0,
            )
            row.pack(fill="x", padx=4, pady=2)
            row.pack_propagate(False)
            lbl = ctk.CTkLabel(
                row,
                text=label,
                anchor="w",
                font=F(13),
                text_color=COLOR["ink"],
                fg_color="transparent",
            )
            lbl.pack(fill="both", expand=True, padx=12, pady=0)
            lbl.bind("<ButtonRelease-1>", lambda _e, value=label: self._apply_model_choice(value))
            row.bind("<ButtonRelease-1>", lambda _e, value=label: self._apply_model_choice(value))
            row_specs.append((row, base))

        def apply_hover(event: tk.Event | None = None) -> None:
            try:
                py = self.winfo_pointery()
            except Exception:
                return
            for row, base in row_specs:
                try:
                    top = row.winfo_rooty()
                    bottom = top + row.winfo_height()
                    active = top <= py < bottom
                    row.configure(fg_color=hover if active else base)
                except Exception:
                    continue

        def on_leave(_event: tk.Event | None = None) -> None:
            # Пересчитать по координатам: Leave у CTk срабатывает и при уходе на дочерний виджет
            if self._pointer_over_model_menu():
                apply_hover()
                return
            for row, base in row_specs:
                try:
                    row.configure(fg_color=base)
                except Exception:
                    pass

        frame.bind("<Motion>", apply_hover, add="+")
        frame.bind("<Leave>", on_leave, add="+")
        pop.bind("<Motion>", apply_hover, add="+")
        pop.bind("<Leave>", on_leave, add="+")
        for row, _base in row_specs:
            row.bind("<Motion>", apply_hover, add="+")
            row.bind("<Leave>", on_leave, add="+")
            for child in row.winfo_children():
                child.bind("<Motion>", apply_hover, add="+")
                child.bind("<Leave>", on_leave, add="+")

        # Высота: строки + отступы; ширина строго как у поля
        height = len(MODEL_MENU_VALUES) * (row_h + 4) + 8
        pop.geometry(f"{width}x{height}+{x}+{y}")
        pop.deiconify()
        pop.lift()
        # Не focus_force: на macOS overrideredirect сразу ловит FocusOut и меню мигает

        self._model_dropdown = pop
        self._model_menu_open = True
        self._model_menu_armed = False
        self._model_menu_ignore_until = time.monotonic() + 0.35
        self._set_chevron_open(True)
        # Закрытие по клику снаружи — только после отпускания кнопки открытия
        self.after(200, self._arm_model_menu_outside_close)

    def _arm_model_menu_outside_close(self) -> None:
        if self._model_menu_open and self._model_dropdown is not None:
            self._model_menu_armed = True

    def _pointer_over_model_menu(self) -> bool:
        if self._model_dropdown is None:
            return False
        try:
            px = self.winfo_pointerx()
            py = self.winfo_pointery()
            x = self._model_dropdown.winfo_rootx()
            y = self._model_dropdown.winfo_rooty()
            w = self._model_dropdown.winfo_width()
            h = self._model_dropdown.winfo_height()
            return x <= px <= x + w and y <= py <= y + h
        except Exception:
            return False

    def _pointer_over_model_field(self) -> bool:
        try:
            px = self.winfo_pointerx()
            py = self.winfo_pointery()
            x = self.model_field.winfo_rootx()
            y = self.model_field.winfo_rooty()
            w = self.model_field.winfo_width()
            h = self.model_field.winfo_height()
            return x <= px <= x + w and y <= py <= y + h
        except Exception:
            return False

    def _on_root_click_close_model(self, event: tk.Event) -> None:
        if not self._model_menu_open or self._model_dropdown is None:
            return
        if not self._model_menu_armed or time.monotonic() < self._model_menu_ignore_until:
            return
        if self._pointer_over_model_menu() or self._pointer_over_model_field():
            return
        widget = event.widget
        try:
            if widget == self.model_field or str(widget).startswith(str(self.model_field)):
                return
            if str(widget).startswith(str(self._model_dropdown)):
                return
        except Exception:
            pass
        self._close_model_menu()

    def _close_model_menu(self) -> None:
        if self._model_dropdown is not None:
            try:
                self._model_dropdown.destroy()
            except Exception:
                pass
            self._model_dropdown = None
        self._model_menu_open = False
        self._model_menu_armed = False
        if hasattr(self, "model_chevron_btn"):
            self._set_chevron_open(False)

    def _apply_model_choice(self, label: str) -> None:
        self.model_var.set(label)
        self._refresh_model_hint()
        self._close_model_menu()
    def _refresh_model_hint(self) -> None:
        name = self._selected_model()
        info = get_model_info(name)
        cached = is_model_cached(name)
        status = "Уже на диске" if cached else "Скачается при первом запуске"
        quality = info.quality_ru[:1].upper() + info.quality_ru[1:] if info.quality_ru else ""
        self.model_hint.configure(
            text=(
                f"{info.name}: {format_size_gb(info.size_gb)}, "
                f"скачивание {format_avg_wait(info.avg_download_min)} "
                f"({info.eta_range}). {quality}. {status}."
            )
        )

    def _toggle_models_info(self) -> None:
        self._models_info_expanded = not self._models_info_expanded
        if self._models_info_expanded:
            self.models_toggle_btn.configure(text="Скрыть сведения о моделях")
            self.models_legend.grid(row=6, column=1, sticky="w", pady=(0, 6))
        else:
            self.models_toggle_btn.configure(text="Больше о моделях")
            self.models_legend.grid_remove()

    def _persist_form_settings(self) -> None:
        self.settings.output_dir = self.output_var.get().strip() or self.settings.output_dir
        self.settings.model_size = self._selected_model()
        self.settings.write_srt = False
        self.settings.notify_on_complete = bool(self.notify_var.get())
        self.settings.language = "ru"
        self.settings.save()

    def _notify_completion(self, title: str, body: str) -> None:
        if not self.settings.notify_on_complete:
            return
        try:
            self.lift()
            self.attributes("-topmost", True)
            self.after(200, lambda: self.attributes("-topmost", False))
            self.focus_force()
        except Exception:
            pass
        try:
            safe_title = title.replace("\\", "\\\\").replace('"', '\\"')
            # Notification center: одна строка без перевода
            safe_body = body.replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ")
            subprocess.run(
                [
                    "osascript",
                    "-e",
                    f'display notification "{safe_body}" with title "{safe_title}"',
                ],
                check=False,
                capture_output=True,
                text=True,
            )
        except Exception:
            pass
        self._alert_info(title, body)

    def _set_busy(self, busy: bool) -> None:
        ready = check_dependencies().ready
        if busy:
            self.start_btn.configure(state="disabled")
            self.install_btn.configure(state="disabled")
            self.cancel_btn.configure(state="normal")
            self.save_as_btn.configure(state="disabled")
        else:
            self.start_btn.configure(state="normal" if ready else "disabled")
            self.install_btn.configure(state="normal")
            self.cancel_btn.configure(state="disabled")
            self.save_as_btn.configure(state="normal" if self._result_ready else "disabled")

    def _set_preview(self, text: str, *, result_ready: bool | None = None) -> None:
        self.preview.configure(state="normal")
        self.preview.delete("1.0", "end")
        self.preview.insert("1.0", text)
        self.preview.configure(state="disabled")
        if result_ready is not None:
            self._result_ready = result_ready
            if result_ready:
                self._last_result_text = text
        self.copy_btn.configure(
            state="normal" if self._result_ready else "disabled",
            text=_COPY_BTN_LABEL,
            image=self._copy_icon,
        )
        self.save_as_btn.configure(state="normal" if self._result_ready else "disabled")

    def _copy_result(self) -> None:
        if not self._result_ready:
            return
        text = self.preview.get("1.0", "end-1c")
        if not text.strip():
            return
        try:
            self.clipboard_clear()
            self.clipboard_append(text)
            self.update_idletasks()
        except Exception as exc:
            messagebox.showerror("Буфер обмена", f"Не удалось скопировать:\n{exc}", parent=self)
            return
        self.copy_btn.configure(text=_COPIED_BTN_LABEL, image=self._copied_icon)

        def _restore() -> None:
            if self.winfo_exists():
                self.copy_btn.configure(text=_COPY_BTN_LABEL, image=self._copy_icon)

        self.after(1800, _restore)

    def _result_basename(self) -> str:
        """Имя результата по умолчанию = имя исходного медиафайла (без расширения)."""
        if self.source_path is not None:
            stem = self.source_path.stem.strip()
            if stem:
                return stem
        stem = (self._last_result_stem or "").strip()
        return stem or "transcript"

    def _save_as(self) -> None:
        if not self._result_ready:
            return
        text = self._last_result_text or self.preview.get("1.0", "end-1c")
        if not text.strip():
            messagebox.showwarning("Сохранить как", "Нет текста для сохранения.", parent=self)
            return

        initial_dir = self.output_var.get().strip() or self.settings.output_dir
        type_var = tk.StringVar(value="Текстовый файл")
        path_str = filedialog.asksaveasfilename(
            title="Сохранить результат как",
            initialdir=initial_dir or None,
            initialfile=f"{self._result_basename()}.txt",
            defaultextension=".txt",
            filetypes=SAVE_AS_FILETYPES,
            typevariable=type_var,
        )
        if not path_str:
            return

        path = resolve_export_path(Path(path_str), type_var.get())

        try:
            written = write_export(path, text)
        except Exception as exc:  # noqa: BLE001 — показать любую причину сбоя PDF/записи
            messagebox.showerror("Сохранить как", f"Не удалось сохранить файл:\n{exc}", parent=self)
            return

        self._alert_info("Сохранено", f"Файл записан:\n{written}")

    def _on_progress(self, update: ProgressUpdate) -> None:
        def apply() -> None:
            self.progress.set(max(0.0, min(update.percent, 100.0)) / 100.0)
            self.pct_label.configure(text=f"{update.percent:.0f}%")
            self.stage_label.configure(text=update.message)
            self.speed_label.configure(text=f"Скорость: {_fmt_speed(update.speed_x)}")
            self.eta_label.configure(text=f"Осталось: {_fmt_eta(update.eta_sec)}")

        self.after(0, apply)

    def _install_deps(self) -> None:
        self._set_busy(True)
        self.stage_label.configure(text="Установка Whisper…")
        self.progress.set(0.05)
        self._set_preview(
            "Устанавливаем Whisper и необходимые компоненты.\n"
            "Это бесплатно. Подождите — прогресс отображается выше.\n"
        )

        def work() -> None:
            try:
                def cb(msg: str, frac: float) -> None:
                    self._on_progress(
                        ProgressUpdate(stage="install", percent=frac * 100, message=msg)
                    )

                status = ensure_dependencies(on_progress=cb, install_ffmpeg=True)
                self.after(0, lambda: self._apply_deps_status(status))
                if status.ready:
                    self.after(
                        0,
                        lambda: messagebox.showinfo(
                            "Установка завершена",
                            "Whisper установлен и готов к работе.\n\n"
                            "При первой транскрибации один раз скачается выбранная модель.",
                        ),
                    )
                    self.after(
                        0,
                        lambda: self._set_preview(
                            "Whisper установлен. Выберите файл и нажмите «Транскрибировать».\n"
                        ),
                    )
                else:
                    self.after(
                        0,
                        lambda: messagebox.showerror(
                            "Установка не завершена",
                            "Не удалось установить всё автоматически.\n\n"
                            + "\n".join(status.details),
                        ),
                    )
            except Exception as exc:
                self.after(0, lambda: messagebox.showerror("Установка", str(exc)))
                self.after(0, lambda: self.stage_label.configure(text="Установка не удалась"))
            finally:
                self.after(0, lambda: self._set_busy(False))

        self.worker = threading.Thread(target=work, daemon=True)
        self.worker.start()

    def _start(self) -> None:
        if not self.source_path or not self.source_path.exists():
            messagebox.showwarning("Источник", "Сначала выберите видео или аудиофайл.")
            return

        self._persist_form_settings()
        out = Path(self.settings.output_dir).expanduser()
        try:
            out.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            messagebox.showerror("Результат", f"Не удалось создать папку вывода:\n{exc}")
            return

        status = check_dependencies()
        if not status.ready:
            self._offer_install(status=status)
            return

        model_name = self._selected_model()
        if not is_model_cached(model_name):
            info = get_model_info(model_name)
            ok = messagebox.askyesno(
                "Скачивание модели Whisper",
                "Перед транскрибацией нужно один раз скачать модель.\n\n"
                f"Модель: {info.name}\n"
                f"Размер: {format_size_gb(info.size_gb)}\n"
                f"Среднее время ожидания: {format_avg_wait(info.avg_download_min)} "
                f"(обычно {info.eta_range} при ~50 Мбит/с)\n\n"
                f"{info.quality_ru.capitalize()}.\n\n"
                "Скачать сейчас и продолжить?",
            )
            if not ok:
                return

        self.cancel_event.clear()
        self._set_busy(True)
        self._set_preview("Идёт транскрибация…\n", result_ready=False)
        self.progress.set(0)
        settings_snapshot = AppSettings(
            output_dir=str(out),
            model_size=self.settings.model_size,
            language="ru",
            write_srt=False,
            notify_on_complete=self.settings.notify_on_complete,
            device=self.settings.device,
        )
        source = self.source_path

        def work() -> None:
            try:
                result = transcribe_media(
                    source=source,
                    output_dir=out,
                    settings=settings_snapshot,
                    on_progress=self._on_progress,
                    cancel_event=self.cancel_event,
                )

                def done() -> None:
                    # Всегда от исходного файла, а не от случайного/нумерованного имени
                    self._last_result_stem = source.stem if source is not None else result.text_path.stem
                    self._set_preview(result.text, result_ready=True)
                    self.stage_label.configure(
                        text=f"Готово → {result.text_path.name} "
                        f"({result.duration_sec:.0f} с аудио за {result.wall_sec:.0f} с)"
                    )
                    body = f"Текст сохранён:\n{result.text_path}"
                    self._notify_completion("Транскрибация завершена", body)

                self.after(0, done)
            except TranscriptionCancelled:
                self.after(0, lambda: self.stage_label.configure(text="Отменено"))
            except Exception as exc:
                self.after(0, lambda: messagebox.showerror("Ошибка", str(exc)))
                self.after(0, lambda: self.stage_label.configure(text="Ошибка транскрибации"))
            finally:
                self.after(0, lambda: self._set_busy(False))

        self.worker = threading.Thread(target=work, daemon=True)
        self.worker.start()

    def _cancel(self) -> None:
        self.cancel_event.set()
        self.stage_label.configure(text="Отмена…")


def run() -> None:
    app = WhisperApp()
    app.mainloop()
