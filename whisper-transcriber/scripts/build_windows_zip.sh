#!/usr/bin/env bash
# Сборка portable ZIP для Windows.
# Если рядом есть dist/Transkribaciya.exe (с Windows CI) — кладёт его в архив.
# Не затрагивает DMG / macOS.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DIST="${ROOT}/dist"
STAGE="${DIST}/transcription-windows"
ZIP_PATH="${DIST}/transcription-windows.zip"
EXE_SRC="${TRANSKRIBACIYA_EXE:-${DIST}/Transkribaciya.exe}"

rm -rf "${STAGE}"
mkdir -p "${STAGE}/app_src"

cp "${ROOT}/windows/Transkribaciya.cmd" "${STAGE}/"
cp "${ROOT}/windows/launcher.ps1" "${STAGE}/"
cp "${ROOT}/windows/README.txt" "${STAGE}/"
cp "${ROOT}/windows/native_launcher.py" "${STAGE}/" 2>/dev/null || true

if [[ -f "${EXE_SRC}" ]]; then
  cp "${EXE_SRC}" "${STAGE}/Transkribaciya.exe"
  echo "→ Включён Transkribaciya.exe ($(wc -c < "${EXE_SRC}" | tr -d ' ') bytes)"
else
  echo "→ Transkribaciya.exe нет — ZIP только с .cmd/.ps1 (собери exe на Windows CI)"
fi

# Иконка для ярлыков / справки
if [[ -f "${ROOT}/resources/AppIcon.ico" ]]; then
  mkdir -p "${STAGE}/resources"
  cp "${ROOT}/resources/AppIcon.ico" "${STAGE}/resources/"
  cp "${ROOT}/resources/AppIcon-256.png" "${STAGE}/resources/" 2>/dev/null || true
fi

copy_app_src() {
  local dest="$1"
  # На Windows CI rsync часто нет; пути передаём через env (не ${var@Q} — ломает Git Bash).
  if command -v rsync >/dev/null 2>&1 && [[ "$(uname -s)" != MINGW* && "$(uname -s)" != MSYS* && "$(uname -s)" != CYGWIN* ]]; then
    rsync -a \
      --exclude '.venv' \
      --exclude '__pycache__' \
      --exclude 'dist' \
      --exclude '.git' \
      --exclude 'testdata' \
      --exclude 'macos' \
      --exclude 'windows' \
      --exclude 'linux' \
      --exclude 'scripts' \
      --exclude 'tests' \
      "${ROOT}/" "${dest}/"
  else
    COPY_ROOT="${ROOT}" COPY_DEST="${dest}" python3 - <<'PY'
import os, pathlib, shutil
root = pathlib.Path(os.environ["COPY_ROOT"])
dest = pathlib.Path(os.environ["COPY_DEST"])
skip = {".venv", "__pycache__", "dist", ".git", "testdata", "macos", "windows", "linux", "scripts", "tests"}
for path in root.iterdir():
    if path.name in skip or path.name.endswith(".pyc"):
        continue
    target = dest / path.name
    if path.is_dir():
        shutil.copytree(path, target, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".venv"))
    else:
        shutil.copy2(path, target)
PY
  fi
}

copy_app_src "${STAGE}/app_src"
rm -rf "${STAGE}/app_src/tests"

rm -f "${ZIP_PATH}"
(
  cd "${DIST}"
  if command -v zip >/dev/null 2>&1; then
    zip -r -q "transcription-windows.zip" "transcription-windows"
  else
    python3 - <<'PY'
import pathlib, zipfile
dist = pathlib.Path(".")
stage = dist / "transcription-windows"
zip_path = dist / "transcription-windows.zip"
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
    for path in stage.rglob("*"):
        if path.is_file():
            zf.write(path, path.relative_to(dist).as_posix())
print("wrote", zip_path.resolve())
PY
  fi
)

echo "Готово: ${ZIP_PATH}"
ls -lh "${ZIP_PATH}"
