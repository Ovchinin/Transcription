# ТЗ / handoff: «Транскрибация» v1.4.8

Документ для переноса контекста в новый чат. Описывает продукт на теге **`v1.4.8`** (репозиторий `Ovchinin/Transcription`).  
**Актуальный релиз с зоной-дроп:** **`v1.4.9`** — см. также `docs/drag-drop-zone.md`.  
**Порты Windows / Alt Linux:** **`v1.5.0`** — см. `docs/TZ-v1.5.0-ports.md`, `docs/ports-windows-alt.md` (macOS DMG не заменяется).

**Скачать DMG:** https://github.com/Ovchinin/Transcription/releases/tag/v1.4.9  
**Лендинг:** репозиторий `Ovchinin/Ovchinin.github.io` (редирект/лендинг продукта Transcription).  
**Имя приложения:** Транскрибация (`CFBundleIdentifier`: `io.ovchinin.transkribaciya`).

---

## 1. Назначение продукта

macOS-приложение (не App Store): **локальная** транскрибация видео/аудио в **читаемый русский текст** через **faster-whisper** (Systran CT2-модели).

- Без облака: аудио не уходит на сервер.
- Установка через **DMG** → Applications.
- Whisper / ffmpeg ставятся **из приложения** после согласия пользователя (Homebrew не обязателен).
- Монетизация в коде пока не внедрена (исторически обсуждались разовый платёж / лицензия).

---

## 2. Пользовательский сценарий

1. Пользователь ставит `.app` из DMG.
2. При запуске лаунчер готовит venv в Application Support, ставит GUI-зависимости.
3. GUI предлагает согласие на установку Whisper + ffmpeg (если ещё нет).
4. Выбор **источника** (видео/аудио), **папки результата**, **модели**.
5. «Транскрибировать» → прогресс (%, скорость, ETA) → текст в панели результата.
6. Копирование / «Сохранить как…» (txt, md, doc, pdf, rtf, html).
7. Опционально: панель «Установленные модели» — версии, проверка обновлений, удаление, ручное обновление.

---

## 3. Главный экран (GUI)

Стек UI: **CustomTkinter** + тема Editorial (тёплый камень / уголь), файл `app/theme.py`.

### 3.1 Поля формы

| Подпись | Контрол | Кнопка справа | Размер кнопки |
|--------|---------|---------------|---------------|
| **Источник** | readonly entry пути к файлу | **Выбрать** | 104×36 |
| **Результат** | editable entry папки | **Куда** | 104×36 |
| **Модель** | кастомный dropdown (не CTkOptionMenu) | **Установленные модели** | 168×36 |

- Подписи: «Источник» / «Результат» / «Модель» (не «Файл»/«Папка»).
- Правые края кнопок строк **выровнены** (per-row layout: каждая строка — host frame с полем + кнопкой).
- Поля Источник/Результат **растягиваются** до своей кнопки (`_sync_path_entry_widths`).
- Dropdown модели уже (~340px), справа спейсер + кнопка моделей.
- Подсказка под результатом: результат по умолчанию в `.txt`.
- Под моделью: описание размера/времени скачивания + статус «Уже на диске» / «Скачается при первом запуске» (предложения с **заглавной**).
- «Больше о моделях» — раскрываемая легенда.
- Чекбокс: уведомление об окончании операции.
- Действия: **Отмена** (96×36), **Транскрибировать** (primary, 168×36).

### 3.2 Прогресс и результат

- Статус стадии, progress bar, 0% / скорость / осталось.
- Панель «Результат работы».
- **Скопировать результат** (PIL-иконка), **Сохранить как…**.

### 3.3 Dropdown моделей (важно)

- Реализован как `CTkToplevel` + `overrideredirect`, не нативный OptionMenu.
- Фон окна **прозрачный** (`systemTransparent`), чтобы не было белых углов за скруглением.
- Строки — Frame+Label; hover через **Motion** (CTkButton hover на overrideredirect macOS ненадёжен).
- Закрытие по клику снаружи с задержкой arm (~200ms), без FocusOut-автозакрытия (иначе меню «мигает»).
- Выбранная строка: `muted_surface`; hover как у secondary buttons.

### 3.4 Панель «Установленные модели»

Файл `app/models_panel.py`:

- Список скачанных моделей: имя, short SHA версии, размер, бейдж «текущая».
- **Проверить обновления** (только уже установленные; нужен интернет).
- При наличии обновлений: кнопки скачивания (PIL-иконка) + «Скачать и обновить все».
- Удаление: PIL trash-иконка (не Unicode ⌫).
- Обновление: **staging** → проверка → замена; при сбое старая модель на диске сохраняется.
- Без `grab_set` (иначе залипает hover у кнопки-открывателя).
- Secondary-кнопки после диалогов сбрасывают hover (`_reset_secondary_button`).

### 3.5 Версии моделей

- Это **не semver**, а **SHA коммита** Hugging Face (`refs/main` / `snapshots/<sha>`).
- Реестр: `~/Library/Application Support/Транскрибация/whisper-models/installed.json`.
- Модели, скачанные до реестра: SHA читается с диска и мигрирует в registry.
- UI показывает короткий SHA (7 символов) или «неизвестна».

---

## 4. Модели Whisper

Репозитории HF (`app/models_info.py`):

| Имя | HF repo | Ориентир размера |
|-----|---------|------------------|
| tiny | Systran/faster-whisper-tiny | ~75 МБ |
| base | Systran/faster-whisper-base | ~150 МБ |
| small | Systran/faster-whisper-small | ~500 МБ |
| medium | Systran/faster-whisper-medium | ~1.5 ГБ |
| large-v3 | Systran/faster-whisper-large-v3 | ~3 ГБ |

Кэш: `~/Library/Application Support/Транскрибация/whisper-models/`.

---

## 5. Архитектура кода

Корень приложения: `whisper-transcriber/`.

| Файл | Роль |
|------|------|
| `main.py` | Точка входа; CLI `--check` / `--install` / `--cli` |
| `app/gui.py` | Главное окно, dropdown, прогресс, экспорт UI |
| `app/engine.py` | Транскрибация, загрузка модели, `redownload_model` (staging) |
| `app/models_info.py` | Метаданные моделей, registry, HF revision, promote staging |
| `app/models_panel.py` | UI установленных моделей |
| `app/installer.py` | Проверка/установка pip deps + ffmpeg |
| `app/setup_dialog.py` | Согласие на установку Whisper |
| `app/ffmpeg_tools.py` | Поиск/скачивание ffmpeg, извлечение аудио |
| `app/export.py` | Сохранить как (txt/md/doc/pdf/rtf/html) |
| `app/punctuation_ru.py` | Постобработка русской пунктуации |
| `app/settings.py` | `settings.json` в Application Support |
| `app/theme.py` | Цвета, кнопки, шрифт (Avenir Next и fallback) |
| `macos/Transkribaciya` | bash-лаунчер `.app` |
| `macos/Info.plist` | Bundle meta (сейчас 1.4.8 / build 51) |
| `scripts/build_dmg.sh` | Сборка `.app` + DMG |
| `.github/workflows/build-dmg.yml` | CI: тег `v*` → release + `transcription.dmg` |

### 5.1 Application Support

`~/Library/Application Support/Транскрибация/`:

- `venv/` — Python-окружение приложения (живёт между обновлениями `.app`)
- `whisper-models/` — веса + `installed.json`
- `settings.json`
- `logs/app.log`, `logs/launcher.log`, `logs/pip.log`

### 5.2 Лаунчер (`macos/Transkribaciya`)

- Ищет Python **3.10–3.13** (на Apple Silicon предпочитает `/opt/homebrew`).
- Пересоздаёт venv при: отсутствии; неподдерживаемой версии; **несовпадении arch** (x86_64 vs arm64); битом Pillow import.
- Каждый старт: pip GUI deps (`customtkinter`, `Pillow`, `fpdf2`).
- Ошибки GUI → osascript dialog + хвост `app.log`.
- Важно: при пересоздании venv **пропадает** `faster-whisper` → снова диалог установки Whisper; **модели на диске** обычно остаются.

### 5.3 Движок

- `faster-whisper.WhisperModel`, `download_root` = whisper-models.
- Записи экрана / тихий звук: усиление, смешивание дорожек, осторожный VAD.
- Язык по умолчанию `ru`.
- `redownload_model`: скачивание в `.update-staging-<name>/`, затем `promote_staged_model`.

---

## 6. Зависимости

```
faster-whisper>=1.1.0,<2
customtkinter>=5.2.2
Pillow>=10.0.0
imageio-ffmpeg>=0.5.1
fpdf2>=2.7.0,<3
```

- Python **3.10–3.13** (рекомендуется 3.12). **3.14 не подходит** (нет onnxruntime).
- macOS 12+.

---

## 7. Релизный процесс

1. Бамп `__version__`, `Info.plist` (`CFBundleShortVersionString` + `CFBundleVersion`), README.
2. Коммит → merge в `main`.
3. Тег `vX.Y.Z` → push → Actions `Build macOS DMG` публикует release asset `transcription.dmg`.
4. Перед релизом GUI-правок: желательно smoke `tests/test_gui_path_fields_smoke.py` под xvfb (`FORCE_GUI_TEST=1`).

**Не повторять:** релиз без локальной/CI проверки GUI (был краш v1.4.8 из-за `place()` у CTkEntry — откатили, затем безопасный фикс).

---

## 8. Известные ограничения и решения

| Проблема | Решение / статус |
|----------|------------------|
| Pillow x86_64 на arm64 Mac | Лаунчер пересоздаёт venv (с v1.4.1) |
| После recreate venv снова «установить Whisper» | Ожидаемо: пакеты в venv; модели остаются |
| Белые углы dropdown | Прозрачный Toplevel |
| Hover в dropdown не работал | Motion на Frame/Label |
| Поля Источник/Результат короче кнопок | Per-row layout + sync width (v1.4.8) |
| Cancel/Open/Save в системных диалогах на EN | Системный язык macOS; попытка форсировать ru **не сработала**, откатили |
| Отступ label→поле «слишком большой» | Пользователь **остановил** доработки макета/верстки — **оставить как в v1.4.8** |

---

## 9. UX / дизайн-решения (зафиксировано)

- Editorial: без purple/glow; тёплый камень; secondary = surface + border; primary = уголь.
- Иконки кнопок (copy/check/chevron/trash/download) — **PIL**, не emoji/Unicode-глифы.
- Системные filedialog — нативные macOS (язык кнопок = язык системы).
- Не менять размеры кнопок без явного ТЗ.
- Не релизить без проверки запуска GUI.

---

## 10. Тесты

- `tests/test_models_registry.py` — registry, disk SHA, promote staging.
- `tests/test_models_info.py`, `test_export.py`, `test_ffmpeg_tools.py`, `test_punctuation_ru.py`, `test_setup_dialog.py`, `test_installer_python.py`.
- `tests/test_gui_path_fields_smoke.py` — старт окна + gap полей до кнопок (нужен DISPLAY/xvfb).

---

## 11. Связанные репозитории

- **`Ovchinin/Transcription`** — код приложения + Pages-лендинг (`index.html` в корне) + releases.
- **`Ovchinin/Ovchinin.github.io`** — отдельно; может редиректить/держать лендинг (история: TOXIN вынесен, Transcription — основной продукт).

---

## 12. Что сказать агенту в новом чате (шаблон)

```
Работай с репозиторием https://github.com/Ovchinin/Transcription
Актуальная версия продукта: v1.4.8 (main).
Прочитай docs/TZ-v1.4.8.md — полное ТЗ/handoff текущего приложения.
DMG: https://github.com/Ovchinin/Transcription/releases/tag/v1.4.8
Не меняй отступ label→поле без нового макета/согласования (пользователь остановил эту задачу).
Перед релизом GUI — smoke-тест запуска.
Задача: <описать>.
```

---

## 13. Краткая хронология v1.4.x

- **1.4.0** — панель установленных моделей; потом краш Pillow arch → **1.4.1** фикс venv.
- **1.4.2** — SHA с диска + trash icon.
- **1.4.3** — safe staged update моделей.
- **1.4.4** — dropdown не мигает; hover кнопок.
- **1.4.5** — подписи Источник/Результат + выравнивание кнопок.
- **1.4.6** — углы dropdown + (попытка ru для системных диалогов откачена ранее в другой итерации; тег 1.4.6 сейчас = polish dropdown).
- **1.4.7** — hover списка моделей + заглавные в описании.
- **1.4.8** — широкие поля Источник/Результат (safe per-row); актуальный latest.

*(Нумерация тегов на GitHub линейна; промежуточные откаты локали не держать в голове — ориентир `docs/TZ-v1.4.8.md` + latest release.)*
