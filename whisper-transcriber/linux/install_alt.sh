#!/usr/bin/env bash
# Установка «Транскрибация» в ~/.local для Alt Linux (и других Linux).
# Не трогает macOS/.app/DMG.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
if [[ -f "${ROOT}/app_src/main.py" ]]; then
  SRC="${ROOT}/app_src"
elif [[ -f "${ROOT}/../main.py" ]]; then
  SRC="$(cd "${ROOT}/.." && pwd)"
else
  echo "Не найдены исходники приложения (app_src/main.py)." >&2
  exit 1
fi

DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
BIN_HOME="${XDG_BIN_HOME:-$HOME/.local/bin}"
APP_HOME="${DATA_HOME}/transkribaciya"
APP_DIR="${APP_HOME}/app"
DESKTOP_DIR="${DATA_HOME}/applications"
ICON_SRC=""

mkdir -p "${APP_HOME}" "${APP_DIR}" "${DESKTOP_DIR}" "${BIN_HOME}"

echo "→ Копирую приложение в ${APP_DIR}"
rm -rf "${APP_DIR}"
mkdir -p "${APP_DIR}"
if command -v rsync >/dev/null 2>&1; then
  rsync -a \
    --exclude '.venv' \
    --exclude '__pycache__' \
    --exclude 'dist' \
    --exclude '.git' \
    --exclude 'testdata' \
    --exclude 'macos' \
    --exclude 'windows' \
    --exclude 'linux' \
    "${SRC}/" "${APP_DIR}/"
else
  cp -a "${SRC}/." "${APP_DIR}/"
fi

# Лаунчер рядом с данными
install -m 0755 "${ROOT}/run.sh" "${APP_HOME}/run.sh"
# run.sh из пакета ожидает app_src — сделаем symlink
rm -rf "${APP_HOME}/app_src"
ln -sfn "${APP_DIR}" "${APP_HOME}/app_src"

# Обёртка в ~/.local/bin
cat > "${BIN_HOME}/transkribaciya" <<EOF
#!/usr/bin/env bash
exec "${APP_HOME}/run.sh" "\$@"
EOF
chmod 0755 "${BIN_HOME}/transkribaciya"

ICON_PATH="audio-x-generic"
if [[ -f "${APP_DIR}/resources/AppIcon-256.png" ]]; then
  ICON_SRC="${APP_DIR}/resources/AppIcon-256.png"
  mkdir -p "${DATA_HOME}/icons/hicolor/256x256/apps"
  cp "${ICON_SRC}" "${DATA_HOME}/icons/hicolor/256x256/apps/transkribaciya.png"
  ICON_PATH="${DATA_HOME}/icons/hicolor/256x256/apps/transkribaciya.png"
fi

cat > "${DESKTOP_DIR}/transkribaciya.desktop" <<EOF
[Desktop Entry]
Type=Application
Version=1.0
Name=Транскрибация
Comment=Локальная транскрибация видео и аудио (Whisper)
Exec=${APP_HOME}/run.sh
Icon=${ICON_PATH}
Terminal=false
Categories=AudioVideo;Audio;Utility;
StartupNotify=true
EOF
chmod 0644 "${DESKTOP_DIR}/transkribaciya.desktop"

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "${DESKTOP_DIR}" >/dev/null 2>&1 || true
fi

echo
echo "Готово."
echo "  Запуск:  transkribaciya   или   ${APP_HOME}/run.sh"
echo "  Меню:    «Транскрибация» (может появиться после перелогина)"
echo "  Данные:  ${APP_HOME}"
echo
echo "Системные пакеты (если ещё нет):"
echo "  su - -c 'apt-get install python3 python3-module-venv python3-module-tkinter python3-module-pip ffmpeg'"
