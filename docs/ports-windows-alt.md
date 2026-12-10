# Порты Windows и Alt Linux (поверх ядра v1.5.0 / macOS v1.4.9+)

Цель: те же возможности ядра (видео→текст, модели, Источник/Результат, зона-дроп где возможно), **без регрессии macOS** (GUI, `macos/`, DMG, workflow `Build macOS DMG`).

## Архитектура

| Слой | Что |
|------|-----|
| **Общее** | `whisper-transcriber/app/*`, `main.py`, `requirements.txt` (faster-whisper, CustomTkinter, imageio-ffmpeg) |
| **macOS** | `macos/`, `scripts/build_dmg.sh`, `scripts/run_mac.sh`, `.github/workflows/build-dmg.yml` → `transcription.dmg` |
| **Windows** | `windows/` + `Transkribaciya.exe` (PyInstaller, иконка) в `transcription-windows.zip`; CI на `windows-latest` |
| **Linux / Alt** | `linux/install_alt.sh` → `.desktop` + hicolor-иконки в меню и на рабочий стол; `transcription-linux.tar.gz` |

Данные приложения:

- macOS: `~/Library/Application Support/Транскрибация/` (как раньше)
- Windows: `%LOCALAPPDATA%\Transkribaciya\`
- Linux: `~/.local/share/transkribaciya/` (XDG)

## Что скачать пользователю

После тега `v*` в [Releases](https://github.com/Ovchinin/Transcription/releases):

1. **macOS** — `transcription.dmg` (как в v1.4.9)
2. **Windows** — `transcription-windows.zip` → Python 3.12 → `Transkribaciya.cmd`
3. **Alt / Linux** — `transcription-linux.tar.gz` → пакеты python3+tkinter+ffmpeg → `./install_alt.sh`

Подробные шаги — в `whisper-transcriber/windows/README.txt` и `whisper-transcriber/linux/README.txt`.

## Зона-дроп

На Windows и Linux используется тот же `tkinterdnd2`, что и на macOS (лаунчер ставит пакет в venv). Если DnD недоступен в окружении — кнопка **«Выбрать»** остаётся основным путём.
