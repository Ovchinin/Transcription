# ТЗ-дополнение: порты Windows и Alt Linux (v1.5.0)

База продукта: **v1.4.9** (зона-дроп) + handoff `docs/TZ-v1.4.8.md`, `docs/drag-drop-zone.md`.  
Это дополнение **не заменяет** macOS-ТЗ: macOS остаётся эталоном UX.

## 1. Цель

Дать устанавливаемый/запускаемый бинарь или понятный installer на **Windows** и пакет/скрипт на **Alt Linux** с тем же ядром транскрибации. Новые сборки **изолированы** от DMG.

## 2. Не трогать (регресс macOS)

- Поведение GUI / лаунчера `.app` / `scripts/build_dmg.sh` / логика job `Build macOS DMG` (кроме текста release notes о других ОС).
- Путь данных macOS Application Support.
- Сценарий установки через DMG.

## 3. Windows

- Артефакт: `transcription-windows.zip`
- Вход: `Transkribaciya.cmd` → `launcher.ps1`
- Python 3.10–3.13 (рекомендуется 3.12 с python.org + PATH)
- venv + логи в `%LOCALAPPDATA%\Transkribaciya`
- Whisper/ffmpeg — из приложения после согласия (как на Mac)
- Drop: tkinterdnd2 при успешной установке GUI-deps

## 4. Alt Linux / Linux

- Артефакт: `transcription-linux.tar.gz`
- `install_alt.sh` → `~/.local/share/transkribaciya` + `.desktop` + `~/.local/bin/transkribaciya`
- Либо `./run.sh` без меню
- Системные пакеты: python3, venv, tkinter, pip, ffmpeg
- Данные: XDG `~/.local/share/transkribaciya`

## 5. CI

Отдельные workflows на `v*` / `workflow_dispatch`:

- `build-dmg.yml` → DMG (macOS runner)
- `build-windows.yml` → ZIP
- `build-linux.yml` → tar.gz + smoke `install_alt.sh`

## 6. Acceptance

| # | Сценарий | Ожидание |
|---|----------|----------|
| 1 | Сборка/запуск macOS пути без изменений по смыслу | DMG/лаунчер как раньше |
| 2 | Windows ZIP распакован + Python 3.12 | GUI стартует, --check/установка deps |
| 3 | Alt: install_alt после системных пакетов | Ярлык + run.sh, те же поля Источник/Результат/Модель |
| 4 | Артефакты релиза | DMG, ZIP, tar.gz — разные файлы |
