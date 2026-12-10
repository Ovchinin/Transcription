# Транскрибация

Локальная **транскрибация видео и аудио** в читаемый русский текст (Whisper).  
macOS — **`.dmg`** (без App Store). Windows и Alt Linux — **отдельные** пакеты.

Лендинг: [ovchinin.github.io/Transcription](https://ovchinin.github.io/Transcription/) · код: [`whisper-transcriber/`](whisper-transcriber/).

## Скачать

1. Откройте [последний релиз](https://github.com/Ovchinin/Transcription/releases/latest)
2. Выберите файл под вашу ОС:

| ОС | Артефакт |
|----|----------|
| macOS | `transcription.dmg` |
| Windows | `transcription-windows.zip` |
| Alt / Linux | `transcription-linux.tar.gz` |

3. Установка:
   - **macOS:** открыть DMG → перетащить **Транскрибация** в Applications
   - **Windows:** Python 3.12 с [python.org](https://www.python.org/downloads/windows/) (Add to PATH) → распаковать ZIP → `Transkribaciya.cmd`
   - **Alt Linux:** `python3` + `tkinter` + `ffmpeg` → `./install_alt.sh` (см. `linux/README.txt` в архиве)

## Что умеет (кратко)

- Зона-дроп для одного видео/аудиофайла + кнопка «Выбрать»
- Папка результата, модели Whisper, панель установленных моделей
- Сохранить как txt / md / doc / pdf / rtf / html · прогресс · локально

Порты: [`docs/ports-windows-alt.md`](docs/ports-windows-alt.md). Подробности приложения — [`whisper-transcriber/README.md`](whisper-transcriber/README.md).
