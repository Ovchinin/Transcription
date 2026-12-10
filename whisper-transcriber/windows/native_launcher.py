#!/usr/bin/env python3
"""Портативный лаунчер «Транскрибация» для Windows (собирается в .exe с иконкой).

Не затрагивает macOS. Ищет app_src рядом с exe, готовит venv в %LOCALAPPDATA%\\Transkribaciya.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


APP_NAME = "Транскрибация"
SUPPORT_NAME = "Transkribaciya"


def _frozen_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def _support_dir() -> Path:
    local = os.environ.get("LOCALAPPDATA")
    if local:
        base = Path(local) / SUPPORT_NAME
    else:
        base = Path.home() / "AppData" / "Local" / SUPPORT_NAME
    base.mkdir(parents=True, exist_ok=True)
    return base


def _log(message: str) -> None:
    log_dir = _support_dir() / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    line = f"{__import__('datetime').datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')} {message}\n"
    with open(log_dir / "launcher.log", "a", encoding="utf-8") as fh:
        fh.write(line)


def _message(text: str) -> None:
    try:
        import ctypes

        ctypes.windll.user32.MessageBoxW(0, text, APP_NAME, 0x10 if "нужен Python" in text else 0x40)
    except Exception:
        print(text, file=sys.stderr)


def _find_app_src(root: Path) -> Path | None:
    for candidate in (root / "app_src", root.parent):
        if (candidate / "main.py").is_file():
            return candidate.resolve()
    return None


def _python_supported(bin_path: Path) -> bool:
    if not bin_path.is_file():
        return False
    try:
        proc = subprocess.run(
            [
                str(bin_path),
                "-c",
                "import sys; raise SystemExit(0 if (3, 10) <= sys.version_info[:2] <= (3, 13) else 1)",
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )
        return proc.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def _find_python() -> Path | None:
    env = os.environ.get("TRANSKRIBACIYA_PYTHON")
    if env and _python_supported(Path(env)):
        return Path(env)

    local = os.environ.get("LOCALAPPDATA", "")
    candidates = [
        Path(local) / "Programs" / "Python" / "Python312" / "python.exe",
        Path(local) / "Programs" / "Python" / "Python311" / "python.exe",
        Path(local) / "Programs" / "Python" / "Python313" / "python.exe",
        Path(local) / "Programs" / "Python" / "Python310" / "python.exe",
        Path(r"C:\Python312\python.exe"),
        Path(r"C:\Python311\python.exe"),
        Path(r"C:\Python313\python.exe"),
        Path(r"C:\Python310\python.exe"),
    ]
    for path in candidates:
        if _python_supported(path):
            return path

    for name in ("python", "python3"):
        which = _which(name)
        if which and _python_supported(which):
            return which
    return None


def _which(name: str) -> Path | None:
    from shutil import which

    found = which(name)
    return Path(found) if found else None


def _create_shortcut(lnk_path: Path, target: Path, workdir: Path, icon: Path | None) -> None:
    lnk_path.parent.mkdir(parents=True, exist_ok=True)
    icon_line = f'$s.IconLocation = "{icon}";' if icon and icon.is_file() else ""
    script = f"""
$s = (New-Object -ComObject WScript.Shell).CreateShortcut('{lnk_path}')
$s.TargetPath = '{target}'
$s.WorkingDirectory = '{workdir}'
{icon_line}
$s.Description = '{APP_NAME}'
$s.Save()
"""
    subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
        check=False,
        capture_output=True,
        text=True,
    )


def install_shortcuts(exe_path: Path) -> None:
    """Ярлыки на рабочий стол и в меню Пуск с иконкой exe."""
    desktop = Path.home() / "Desktop"
    if not desktop.is_dir():
        desktop = Path(os.environ.get("USERPROFILE", str(Path.home()))) / "Desktop"
    programs = Path(os.environ.get("APPDATA", str(Path.home()))) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
    icon = exe_path  # .exe несёт свою иконку
    for folder in (desktop, programs):
        _create_shortcut(folder / f"{APP_NAME}.lnk", exe_path, exe_path.parent, icon)
    _log(f"shortcuts installed for {exe_path}")


def ensure_venv(python_bin: Path, venv: Path) -> Path:
    venv_python = venv / "Scripts" / "python.exe"
    need = True
    if venv_python.is_file() and _python_supported(venv_python):
        need = False
    if need:
        _log(f"recreating venv with {python_bin}")
        if venv.exists():
            import shutil

            shutil.rmtree(venv, ignore_errors=True)
        subprocess.run([str(python_bin), "-m", "venv", str(venv)], check=True)
    return venv / "Scripts" / "python.exe"


def install_gui_deps(venv_python: Path, pip_log: Path) -> None:
    env = os.environ.copy()
    env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    with open(pip_log, "a", encoding="utf-8") as log:
        subprocess.run(
            [str(venv_python), "-m", "pip", "install", "--upgrade", "pip"],
            stdout=log,
            stderr=subprocess.STDOUT,
            env=env,
            check=False,
        )
        subprocess.run(
            [
                str(venv_python),
                "-m",
                "pip",
                "install",
                "customtkinter>=5.2.2",
                "Pillow>=10.0.0",
                "fpdf2>=2.7.0,<3",
                "tkinterdnd2>=0.4.0",
            ],
            stdout=log,
            stderr=subprocess.STDOUT,
            env=env,
            check=False,
        )


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    root = _frozen_root()
    exe_path = Path(sys.executable).resolve() if getattr(sys, "frozen", False) else root / "native_launcher.py"

    if "--install-shortcuts" in args:
        args = [a for a in args if a != "--install-shortcuts"]
        install_shortcuts(exe_path if getattr(sys, "frozen", False) else root / "Transkribaciya.exe")
        if not args:
            _message("Ярлыки «Транскрибация» добавлены на рабочий стол и в меню Пуск.")
            return 0

    app_src = _find_app_src(root)
    if app_src is None:
        _message("Не найден main.py рядом с лаунчером. Переустановите пакет transcription-windows.zip.")
        return 1

    python_bin = _find_python()
    if python_bin is None:
        _message(
            "Для «Транскрибация» нужен Python 3.10–3.13 (лучше 3.12).\n\n"
            "1) Скачайте Python 3.12 с https://www.python.org/downloads/windows/\n"
            "2) Отметьте «Add python.exe to PATH»\n"
            "3) Снова запустите Transkribaciya.exe\n\n"
            "Python 3.14 пока не подходит (нет onnxruntime)."
        )
        return 1

    support = _support_dir()
    venv = support / "venv"
    log_dir = support / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    venv_python = ensure_venv(python_bin, venv)
    install_gui_deps(venv_python, log_dir / "pip.log")

    # Ярлыки при первом запуске exe (если ещё нет)
    if getattr(sys, "frozen", False):
        marker = support / "shortcuts.installed"
        if not marker.exists():
            try:
                install_shortcuts(exe_path)
                marker.write_text("1", encoding="utf-8")
            except Exception as exc:  # noqa: BLE001
                _log(f"shortcut install failed: {exc}")

    os.environ["PYTHONUTF8"] = "1"
    app_log = log_dir / "app.log"
    cmd = [str(venv_python), "main.py", *args]
    with open(app_log, "a", encoding="utf-8") as log:
        proc = subprocess.run(cmd, cwd=str(app_src), stdout=log, stderr=subprocess.STDOUT)
    return int(proc.returncode)


if __name__ == "__main__":
    raise SystemExit(main())
