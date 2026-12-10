#!/usr/bin/env bash
# Сборка tarball для Linux / Alt Linux (install_alt.sh + run.sh + app_src).
# Не затрагивает DMG / macOS.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DIST="${ROOT}/dist"
STAGE="${DIST}/transcription-linux"
TAR_PATH="${DIST}/transcription-linux.tar.gz"

rm -rf "${STAGE}"
mkdir -p "${STAGE}/app_src"

cp "${ROOT}/linux/run.sh" "${STAGE}/"
cp "${ROOT}/linux/install_alt.sh" "${STAGE}/"
cp "${ROOT}/linux/README.txt" "${STAGE}/"
cp "${ROOT}/linux/transkribaciya.desktop.in" "${STAGE}/"
chmod +x "${STAGE}/run.sh" "${STAGE}/install_alt.sh"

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
    --exclude 'scripts' \
    --exclude 'tests' \
    "${ROOT}/" "${STAGE}/app_src/"
else
  COPY_ROOT="${ROOT}" COPY_DEST="${STAGE}/app_src" python3 - <<'PY'
import os, pathlib, shutil
root = pathlib.Path(os.environ["COPY_ROOT"])
dest = pathlib.Path(os.environ["COPY_DEST"])
skip = {".venv", "__pycache__", "dist", ".git", "testdata", "macos", "windows", "linux", "scripts", "tests"}
for path in root.iterdir():
    if path.name in skip:
        continue
    target = dest / path.name
    if path.is_dir():
        shutil.copytree(path, target, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".venv"))
    else:
        shutil.copy2(path, target)
PY
fi

rm -rf "${STAGE}/app_src/tests"

rm -f "${TAR_PATH}"
tar -C "${DIST}" -czf "${TAR_PATH}" "transcription-linux"

echo "Готово: ${TAR_PATH}"
ls -lh "${TAR_PATH}"
