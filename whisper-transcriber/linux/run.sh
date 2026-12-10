#!/usr/bin/env bash
# Запуск «Транскрибация» на Linux / Alt (dev или из распакованного tarball).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
# Из linux/ в дереве репо — исходники на уровень выше; из пакета — app_src рядом.
if [[ -f "${ROOT}/app_src/main.py" ]]; then
  APP_SRC="${ROOT}/app_src"
elif [[ -f "${ROOT}/../main.py" ]]; then
  APP_SRC="$(cd "${ROOT}/.." && pwd)"
elif [[ -f "${ROOT}/main.py" ]]; then
  APP_SRC="${ROOT}"
else
  echo "Не найден main.py. Запускайте из пакета transcription-linux или из репозитория." >&2
  exit 1
fi

DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
SUPPORT="${DATA_HOME}/transkribaciya"
VENV="${SUPPORT}/venv"
LOG_DIR="${SUPPORT}/logs"
mkdir -p "${SUPPORT}" "${LOG_DIR}"

export PYTHONUTF8=1
export LANG="${LANG:-ru_RU.UTF-8}"

python_is_supported() {
  local bin="$1"
  [[ -x "$bin" ]] || return 1
  "$bin" - <<'PY' 2>/dev/null
import sys
raise SystemExit(0 if (3, 10) <= sys.version_info[:2] <= (3, 13) else 1)
PY
}

find_python() {
  if [[ -n "${TRANSKRIBACIYA_PYTHON:-}" ]] && python_is_supported "${TRANSKRIBACIYA_PYTHON}"; then
    echo "${TRANSKRIBACIYA_PYTHON}"
    return
  fi
  local c
  for c in python3.12 python3.11 python3.13 python3.10 python3; do
    if command -v "$c" >/dev/null 2>&1 && python_is_supported "$(command -v "$c")"; then
      command -v "$c"
      return
    fi
  done
  return 1
}

if ! PYTHON_BIN="$(find_python)"; then
  cat >&2 <<EOF
Нужен Python 3.10–3.13 (лучше 3.12) с tkinter.

Alt Linux:
  su - -c 'apt-get install python3 python3-module-venv python3-module-tkinter python3-module-pip ffmpeg'

Ubuntu/Debian:
  sudo apt-get install python3 python3-venv python3-tk ffmpeg
EOF
  exit 1
fi

if [[ ! -x "${VENV}/bin/python" ]] || ! python_is_supported "${VENV}/bin/python"; then
  rm -rf "${VENV}"
  "${PYTHON_BIN}" -m venv "${VENV}"
fi

# shellcheck disable=SC1091
source "${VENV}/bin/activate"
python -m pip install --upgrade pip >>"${LOG_DIR}/pip.log" 2>&1 || true
python -m pip install \
  "customtkinter>=5.2.2" "Pillow>=10.0.0" "fpdf2>=2.7.0,<3" "tkinterdnd2>=0.4.0" \
  >>"${LOG_DIR}/pip.log" 2>&1 || true

cd "${APP_SRC}"
exec python main.py "$@"
