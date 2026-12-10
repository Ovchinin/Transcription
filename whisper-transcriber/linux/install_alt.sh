#!/usr/bin/env bash
# Установка «Транскрибация» в ~/.local для Alt Linux (и других Linux).
# Иконки hicolor + .desktop в меню приложений. Не трогает macOS/.app/DMG.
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
ICONS_BASE="${DATA_HOME}/icons/hicolor"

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

install -m 0755 "${ROOT}/run.sh" "${APP_HOME}/run.sh"
rm -rf "${APP_HOME}/app_src"
ln -sfn "${APP_DIR}" "${APP_HOME}/app_src"

cat > "${BIN_HOME}/transkribaciya" <<EOF
#!/usr/bin/env bash
exec "${APP_HOME}/run.sh" "\$@"
EOF
chmod 0755 "${BIN_HOME}/transkribaciya"

# Иконки для меню (имя темы: transkribaciya)
install_icon() {
  local size="$1"
  local src="${APP_DIR}/resources/AppIcon-${size}.png"
  if [[ ! -f "$src" ]]; then
    return 0
  fi
  local dest_dir="${ICONS_BASE}/${size}x${size}/apps"
  mkdir -p "${dest_dir}"
  cp "$src" "${dest_dir}/transkribaciya.png"
}

for size in 16 32 48 64 128 256 512; do
  install_icon "$size"
done

# Fallback 48 из 64, если generate_icon ещё не писал 48
if [[ ! -f "${ICONS_BASE}/48x48/apps/transkribaciya.png" && -f "${APP_DIR}/resources/AppIcon-64.png" ]]; then
  mkdir -p "${ICONS_BASE}/48x48/apps"
  cp "${APP_DIR}/resources/AppIcon-64.png" "${ICONS_BASE}/48x48/apps/transkribaciya.png"
fi

ICON_NAME="transkribaciya"
if [[ ! -f "${ICONS_BASE}/256x256/apps/transkribaciya.png" ]]; then
  ICON_NAME="audio-x-generic"
fi

cat > "${DESKTOP_DIR}/transkribaciya.desktop" <<EOF
[Desktop Entry]
Type=Application
Version=1.0
Name=Транскрибация
GenericName=Transcription
Comment=Локальная транскрибация видео и аудио (Whisper)
Exec=${APP_HOME}/run.sh
Icon=${ICON_NAME}
Terminal=false
Categories=AudioVideo;Audio;Utility;
Keywords=whisper;transcription;видео;аудио;текст;
StartupNotify=true
StartupWMClass=Транскрибация
EOF
chmod 0644 "${DESKTOP_DIR}/transkribaciya.desktop"

# Ярлык на рабочий стол (если каталог есть)
DESKTOP_PATH="${XDG_DESKTOP_DIR:-$HOME/Desktop}"
if [[ ! -d "${DESKTOP_PATH}" && -d "$HOME/Рабочий стол" ]]; then
  DESKTOP_PATH="$HOME/Рабочий стол"
fi
if [[ -d "${DESKTOP_PATH}" ]]; then
  cp "${DESKTOP_DIR}/transkribaciya.desktop" "${DESKTOP_PATH}/transkribaciya.desktop"
  chmod 0755 "${DESKTOP_PATH}/transkribaciya.desktop" || true
  # Пометить как доверенный на GNOME/KDE где возможно
  if command -v gio >/dev/null 2>&1; then
    gio set "${DESKTOP_PATH}/transkribaciya.desktop" metadata::trusted true 2>/dev/null || true
  fi
fi

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "${DESKTOP_DIR}" >/dev/null 2>&1 || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
  gtk-update-icon-cache -f -t "${ICONS_BASE}" >/dev/null 2>&1 || true
fi

echo
echo "Готово."
echo "  Запуск:  transkribaciya   или   ${APP_HOME}/run.sh"
echo "  Меню:    «Транскрибация» (иконка приложения)"
if [[ -d "${DESKTOP_PATH:-}" ]]; then
  echo "  Стол:    ${DESKTOP_PATH}/transkribaciya.desktop"
fi
echo "  Данные:  ${APP_HOME}"
echo
echo "Системные пакеты (если ещё нет):"
echo "  su - -c 'apt-get install python3 python3-module-venv python3-module-tkinter python3-module-pip ffmpeg'"
