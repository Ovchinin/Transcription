"""Платформенные пути данных. macOS поведение — как в v1.4.9."""

from __future__ import annotations

import os
import sys
from pathlib import Path

APP_SUPPORT_NAME_MAC = "Транскрибация"
APP_SUPPORT_NAME_WIN = "Transkribaciya"
APP_SUPPORT_NAME_LINUX = "transkribaciya"


def is_macos() -> bool:
    return sys.platform == "darwin"


def is_windows() -> bool:
    return sys.platform == "win32"


def is_linux() -> bool:
    return sys.platform.startswith("linux")


def default_desktop() -> Path:
    """Рабочий стол или домашний каталог."""
    home = Path.home()
    candidates: list[Path] = []

    xdg = os.environ.get("XDG_DESKTOP_DIR", "").strip()
    if xdg:
        candidates.append(Path(xdg).expanduser())

    if is_windows():
        user_profile = os.environ.get("USERPROFILE") or str(home)
        candidates.append(Path(user_profile) / "Desktop")
        # Локализованное имя на старых RU Windows
        candidates.append(Path(user_profile) / "Рабочий стол")
    else:
        candidates.append(home / "Desktop")
        candidates.append(home / "Рабочий стол")

    for path in candidates:
        try:
            if path.is_dir():
                return path
        except OSError:
            continue
    return home


def app_support_dir() -> Path:
    """Каталог настроек, venv-данных, моделей, логов."""
    if is_macos():
        base = Path.home() / "Library" / "Application Support" / APP_SUPPORT_NAME_MAC
    elif is_windows():
        local = os.environ.get("LOCALAPPDATA")
        if local:
            base = Path(local) / APP_SUPPORT_NAME_WIN
        else:
            base = Path.home() / "AppData" / "Local" / APP_SUPPORT_NAME_WIN
    else:
        # XDG data home (Linux / Alt)
        xdg = os.environ.get("XDG_DATA_HOME", "").strip()
        if xdg:
            base = Path(xdg).expanduser() / APP_SUPPORT_NAME_LINUX
        else:
            base = Path.home() / ".local" / "share" / APP_SUPPORT_NAME_LINUX
        # Мягкая миграция со старого пути из ранних черновиков
        legacy = Path.home() / ".config" / "transkribaciya"
        if not base.exists() and legacy.is_dir():
            base = legacy

    base.mkdir(parents=True, exist_ok=True)
    return base


def python_download_hint() -> str:
    if is_macos():
        return "https://www.python.org/downloads/macos/"
    if is_windows():
        return "https://www.python.org/downloads/windows/"
    return (
        "установите Python 3.12 из репозитория дистрибутива "
        "(на Alt Linux: python3 / python3-module-tkinter)"
    )
