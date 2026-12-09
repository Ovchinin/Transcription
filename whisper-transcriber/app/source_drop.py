"""Валидация файла-источника для выбора и drag-and-drop."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

SUPPORTED_EXTENSIONS = frozenset(
    {
        ".mp4",
        ".mov",
        ".m4v",
        ".mkv",
        ".avi",
        ".webm",
        ".mp3",
        ".m4a",
        ".wav",
        ".aac",
        ".flac",
    }
)


@dataclass(frozen=True)
class SourceDropResult:
    ok: bool
    path: Path | None = None
    error: str | None = None


def parse_drop_paths(raw: str, *, splitlist) -> list[str]:
    """Разобрать Tcl-список путей из события drop.

    ``splitlist`` — обычно ``widget.tk.splitlist``.
    """
    text = (raw or "").strip()
    if not text:
        return []
    try:
        parts = splitlist(text)
    except Exception:
        parts = [text]
    return [str(p).strip() for p in parts if str(p).strip()]


def validate_source_paths(paths: list[str]) -> SourceDropResult:
    """Проверить один файл видео/аудио для Источника."""
    if not paths:
        return SourceDropResult(ok=False, error="Файл не передан.")
    if len(paths) > 1:
        return SourceDropResult(
            ok=False,
            error="Перетащите один файл. За одну операцию выбирается только один источник.",
        )

    path = Path(paths[0]).expanduser()
    try:
        path = path.resolve(strict=False)
    except Exception:
        path = Path(paths[0]).expanduser()

    if not path.exists():
        return SourceDropResult(ok=False, error="Файл не найден или недоступен.")
    if path.is_dir():
        return SourceDropResult(
            ok=False,
            error="Нужен файл видео или аудио, не папка.",
        )
    if not path.is_file():
        return SourceDropResult(ok=False, error="Нужен обычный файл видео или аудио.")

    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        return SourceDropResult(
            ok=False,
            error="Этот формат не поддерживается. Выберите видео или аудиофайл.",
        )

    return SourceDropResult(ok=True, path=path)
