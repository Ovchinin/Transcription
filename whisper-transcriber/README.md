# Транскрибация

Локальное приложение: **видео → читаемый русский текст** (Whisper / faster-whisper).  
**macOS** — установка через **`.dmg`**. **Windows** и **Linux / Alt** — отдельные пакеты, без влияния на DMG.

Иконка: двухцветная 2D «видео → текст».

## Скачать

Откройте [Releases](https://github.com/Ovchinin/Transcription/releases) репозитория **Transcription**.

| ОС | Файл | Как поставить |
|----|------|----------------|
| **macOS** | `transcription.dmg` | Открыть DMG → перетащить **Транскрибация** в Applications |
| **Windows** | `transcription-windows.zip` | Python 3.12 (PATH) → распаковать → `Transkribaciya.cmd` |
| **Alt / Linux** | `transcription-linux.tar.gz` | python3+tkinter+ffmpeg → `./install_alt.sh` или `./run.sh` |

Актуальная версия ядра: **v1.5.0** (порты; macOS-приложение совместимо с путём v1.4.9).

При первом запуске приложение само предложит **бесплатно установить Whisper** после подтверждения.

Если macOS блокирует запуск:  
**Системные настройки → Конфиденциальность и безопасность → Всё равно открыть**.

> CI: `Build macOS DMG` / `Build Windows ZIP` / `Build Linux / Alt tarball`.  
> Вручную: Actions → нужный workflow → Run workflow → скачать artifact.

## Что умеет

- **Зона-дроп:** перетащите один видео/аудиофайл (или кнопка **Выбрать**)
- Поля **Источник** и **Результат**, модели Whisper, панель **«Установленные модели»**
- «Сохранить как…»: `.txt`, `.md`, `.doc`, `.pdf`, `.rtf`, `.html`
- Прогресс, локально, без облака

## Сборка у себя

```bash
# macOS DMG (только на Mac)
chmod +x scripts/build_dmg.sh macos/Transkribaciya
./scripts/build_dmg.sh

# Windows ZIP (любая ОС с bash/rsync/zip или python)
./scripts/build_windows_zip.sh

# Linux / Alt tarball
./scripts/build_linux_tarball.sh
```

## Разработка

```bash
# macOS
./scripts/run_mac.sh

# Linux / Alt
./linux/run.sh

# Windows (PowerShell из каталога windows/ при исходниках на уровень выше)
./windows/Transkribaciya.cmd
```

## Требования

- **Python 3.10–3.13** (лучше **3.12**). **3.14 не подходит** (нет `onnxruntime`)
- macOS 12+ / Windows 10+ / Alt Linux (или другой Linux с tkinter)
- Homebrew / системный ffmpeg **не обязательны** на macOS/Windows (приложение скачает). На Linux удобнее пакет `ffmpeg`.

Документы: [`docs/TZ-v1.4.8.md`](../docs/TZ-v1.4.8.md), [`docs/TZ-v1.5.0-ports.md`](../docs/TZ-v1.5.0-ports.md), [`docs/ports-windows-alt.md`](../docs/ports-windows-alt.md).
