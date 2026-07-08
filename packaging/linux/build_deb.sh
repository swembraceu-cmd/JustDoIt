#!/usr/bin/env bash
set -euo pipefail

APP_ID="justdoit"
APP_NAME="JustDoIt"
VERSION="${1:-1.0.0}"
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
BUILD_DIR="$ROOT_DIR/build/linux-deb"
DIST_DIR="$ROOT_DIR/dist"
DEB_ROOT="$BUILD_DIR/debroot"
VENV_DIR="$BUILD_DIR/venv"
ICON_FILE="$BUILD_DIR/justdoit.ico"

rm -rf "$BUILD_DIR"
mkdir -p "$BUILD_DIR" "$DIST_DIR"

PYTHON_BIN="${PYTHON_BIN:-}"
if [[ -z "$PYTHON_BIN" ]]; then
  if command -v python3.7 >/dev/null 2>&1; then
    PYTHON_BIN="python3.7"
  else
    PYTHON_BIN="python3"
  fi
fi

PYTHON_VERSION="$($PYTHON_BIN - <<'PY'
import sys
print(f"{sys.version_info.major}.{sys.version_info.minor}")
PY
)"

if ! "$PYTHON_BIN" - <<'PY'
import sys
raise SystemExit(0 if sys.version_info >= (3, 7) else 1)
PY
then
  echo "Python 3.7 or newer is required. Current: $PYTHON_VERSION"
  echo "On Ubuntu 18.04, install python3.7 and python3.7-venv, then rerun this script."
  exit 1
fi

echo "Using Python: $PYTHON_BIN ($PYTHON_VERSION)"
"$PYTHON_BIN" -m venv "$VENV_DIR"
PY_VERSION="$($VENV_DIR/bin/python - <<'PY'
import sys
print(f"{sys.version_info.major}.{sys.version_info.minor}")
PY
)"
echo "Venv Python: $PY_VERSION"
if ! "$VENV_DIR/bin/python" - <<'PY'
import sys
raise SystemExit(0 if sys.version_info >= (3, 7) else 1)
PY
then
  echo "The virtual environment is Python $PY_VERSION, but this build script expects Python 3.7+."
  echo "Install python3.7-venv and rerun with: PYTHON_BIN=python3.7 ./packaging/linux/build_deb.sh 1.0.0"
  exit 1
fi

if [[ "$PY_VERSION" == "3.7" ]]; then
  "$VENV_DIR/bin/python" -m pip install "pip<24.1" "setuptools<69" wheel
  "$VENV_DIR/bin/python" -m pip install -r "$ROOT_DIR/requirements.txt" "pyinstaller==5.13.2"
else
  "$VENV_DIR/bin/python" -m pip install --upgrade pip
  "$VENV_DIR/bin/python" -m pip install -r "$ROOT_DIR/requirements.txt" pyinstaller
fi

"$VENV_DIR/bin/python" -m PyInstaller \
  --noconfirm \
  --clean \
  --windowed \
  --name "$APP_ID" \
  --icon "$ROOT_DIR/justdoit.ico" \
  --add-data "$ROOT_DIR/justdoit.ico:." \
  "$ROOT_DIR/main.py"

# Use the target system's fontconfig. Bundling Ubuntu 18.04's older
# libfontconfig can fail on UOS when parsing newer /etc/fonts XML rules.
find "$ROOT_DIR/dist/$APP_ID" -type f \( \
  -name "libfontconfig.so*" -o \
  -name "libfreetype.so*" \
\) -print -delete || true

cp "$ROOT_DIR/justdoit.ico" "$ICON_FILE"

mkdir -p \
  "$DEB_ROOT/DEBIAN" \
  "$DEB_ROOT/usr/lib/$APP_ID" \
  "$DEB_ROOT/usr/bin" \
  "$DEB_ROOT/usr/share/applications" \
  "$DEB_ROOT/usr/share/pixmaps"

cp -a "$ROOT_DIR/dist/$APP_ID/." "$DEB_ROOT/usr/lib/$APP_ID/"
install -m 0644 "$ICON_FILE" "$DEB_ROOT/usr/share/pixmaps/$APP_ID.ico"
ln -s "../lib/$APP_ID/$APP_ID" "$DEB_ROOT/usr/bin/$APP_ID"

cat > "$DEB_ROOT/usr/share/applications/$APP_ID.desktop" <<EOF_DESKTOP
[Desktop Entry]
Type=Application
Name=$APP_NAME
Comment=Desktop todo list
Exec=$APP_ID
Icon=/usr/share/pixmaps/justdoit.ico
Terminal=false
Categories=Office;Utility;
StartupWMClass=$APP_ID
EOF_DESKTOP

cat > "$DEB_ROOT/DEBIAN/control" <<EOF_CONTROL
Package: $APP_ID
Version: $VERSION
Section: utils
Priority: optional
Architecture: amd64
Depends: libc6, libx11-6, libtcl8.6, libtk8.6, libfontconfig1, libfreetype6
Maintainer: JustDoIt
Description: JustDoIt desktop task manager
 A lightweight desktop todo application.
EOF_CONTROL

chmod 0755 "$DEB_ROOT/usr/lib/$APP_ID/$APP_ID"
dpkg-deb -Zxz --build "$DEB_ROOT" "$DIST_DIR/${APP_ID}_${VERSION}_amd64.deb"

echo "Built: $DIST_DIR/${APP_ID}_${VERSION}_amd64.deb"
