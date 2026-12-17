#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
OFX_SRC_DIR="$ROOT_DIR/src/ofx"
BUILD_DIR="$ROOT_DIR/build"
OBJ_DIR="$BUILD_DIR/ofx_obj"
BUNDLE_DIR="$BUILD_DIR/Chromance.ofx.bundle"
MACOS_DIR="$BUNDLE_DIR/Contents/MacOS"
TARGET_BIN="$MACOS_DIR/Chromance.ofx"
ARCH="${ARCH:-$(uname -m)}"
CODESIGN_IDENTITY="${CODESIGN_IDENTITY:--}"

if [[ "${1:-}" == "--install-only" ]]; then
    if [[ ! -d "$BUNDLE_DIR" || ! -f "$TARGET_BIN" ]]; then
        echo "ERROR: Built plugin not found at $BUNDLE_DIR. Run $0 first without --install-only." >&2
        exit 1
    fi
    echo "Installing $BUNDLE_DIR to /Library/OFX/Plugins/Chromance.ofx.bundle ..."
    mkdir -p /Library/OFX/Plugins
    # Clean legacy EARLY_ONE.ofx.bundle so Resolve shows only Chromance HK
    rm -rf /Library/OFX/Plugins/EARLY_ONE.ofx.bundle /Library/OFX/Plugins/Chromance.ofx.bundle
    cp -R "$BUNDLE_DIR" /Library/OFX/Plugins/Chromance.ofx.bundle
    echo "Installed successfully! Restart DaVinci Resolve / Nuke to load Chromance -> Chromance HK."
    exit 0
fi

rm -rf "$OBJ_DIR" "$BUNDLE_DIR" "$BUILD_DIR/EARLY_ONE.ofx.bundle" "$BUILD_DIR/ofx_host_harness"
mkdir -p "$OBJ_DIR" "$MACOS_DIR"

echo "[1/5] Compiling C++17 OpenFX 1.4 plugin (Chromance HK v3.14, ${ARCH})..."
clang++ \
  -std=c++17 \
  -O3 \
  -arch "$ARCH" \
  -mmacosx-version-min=13.0 \
  -fvisibility=hidden \
  -Wall -Wextra \
  -I"$OFX_SRC_DIR/include" \
  -I"$OFX_SRC_DIR" \
  -c "$OFX_SRC_DIR/early_one_ofx.cpp" \
  -o "$OBJ_DIR/early_one_ofx.o"

echo "[2/5] Compiling Apple Silicon Metal GPU HK kernel (${ARCH})..."
clang++ \
  -std=c++17 \
  -O3 \
  -arch "$ARCH" \
  -mmacosx-version-min=13.0 \
  -fvisibility=hidden \
  -Wall -Wextra \
  -I"$OFX_SRC_DIR" \
  -c "$OFX_SRC_DIR/early_one_metal.mm" \
  -o "$OBJ_DIR/early_one_metal.o"

echo "[3/5] Linking Chromance.ofx Mach-O bundle..."
clang++ \
  -bundle \
  -arch "$ARCH" \
  -mmacosx-version-min=13.0 \
  -fvisibility=hidden \
  "$OBJ_DIR/early_one_ofx.o" \
  "$OBJ_DIR/early_one_metal.o" \
  -framework Metal \
  -framework Foundation \
  -o "$TARGET_BIN"

cat > "$BUNDLE_DIR/Contents/Info.plist" << 'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleDevelopmentRegion</key>
    <string>English</string>
    <key>CFBundleExecutable</key>
    <string>Chromance.ofx</string>
    <key>CFBundleIdentifier</key>
    <string>com.chromance.ofx</string>
    <key>CFBundleInfoDictionaryVersion</key>
    <string>6.0</string>
    <key>CFBundleName</key>
    <string>Chromance</string>
    <key>CFBundlePackageType</key>
    <string>BNDL</string>
    <key>CFBundleShortVersionString</key>
    <string>3.14.0</string>
    <key>CFBundleVersion</key>
    <string>14</string>
</dict>
</plist>
PLIST

echo "[4/5] Building native ${ARCH} OpenFX host verification harness..."
clang++ \
  -std=c++17 \
  -O2 \
  -arch "$ARCH" \
  -mmacosx-version-min=13.0 \
  -Wall -Wextra \
  -I"$OFX_SRC_DIR/include" \
  "$OFX_SRC_DIR/ofx_host_harness.cpp" \
  -o "$BUILD_DIR/ofx_host_harness"

echo "[5/5] Signing & verifying Chromance.ofx.bundle..."
codesign --force --deep --sign "$CODESIGN_IDENTITY" "$BUNDLE_DIR"
codesign --verify --deep --strict "$BUNDLE_DIR"

echo ""
echo "Built: $BUNDLE_DIR"
echo "Exported symbols:"
nm -gU "$TARGET_BIN"
file "$TARGET_BIN"

if [[ "${1:-}" == "--install" ]]; then
    echo ""
    echo "Installing to /Library/OFX/Plugins/Chromance.ofx.bundle ..."
    mkdir -p /Library/OFX/Plugins
    rm -rf /Library/OFX/Plugins/EARLY_ONE.ofx.bundle /Library/OFX/Plugins/Chromance.ofx.bundle
    cp -R "$BUNDLE_DIR" /Library/OFX/Plugins/Chromance.ofx.bundle
    echo "Installed successfully! Restart DaVinci Resolve / Nuke to load Chromance -> Chromance HK."
fi
