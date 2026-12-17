#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
APP_DIR="$ROOT_DIR/Chromance.app"
MACOS_DIR="$APP_DIR/Contents/MacOS"
RES_DIR="$APP_DIR/Contents/Resources"
ARCH="${ARCH:-$(uname -m)}"
PYTHON_BIN="${PYTHON_BIN:-$ROOT_DIR/.venv/bin/python}"
CODESIGN_IDENTITY="${CODESIGN_IDENTITY:--}"

mkdir -p "$MACOS_DIR" "$RES_DIR"

echo "1/4 Generating Chromance AppIcon.icns..."
if "$PYTHON_BIN" -c "import PIL" 2>/dev/null; then
    "$PYTHON_BIN" "$ROOT_DIR/scripts/generate_app_icon.py"
elif command -v uv >/dev/null 2>&1 && uv run --directory "$ROOT_DIR" --extra tools python -c "import PIL" 2>/dev/null; then
    uv run --directory "$ROOT_DIR" --extra tools python "$ROOT_DIR/scripts/generate_app_icon.py"
elif [[ -f "$RES_DIR/AppIcon.icns" ]]; then
    echo "   (Pillow not installed — reusing existing $RES_DIR/AppIcon.icns; run 'uv sync --extra tools' to regenerate)"
else
    echo "   WARNING: Pillow is not installed (run 'uv sync --extra tools' to generate AppIcon.icns); continuing without custom icon."
fi

echo "2/4 Writing Info.plist (App Nap / Sudden Termination disabled)..."
cat > "$APP_DIR/Contents/Info.plist" << 'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleDevelopmentRegion</key>
    <string>tr</string>
    <key>CFBundleDisplayName</key>
    <string>Chromance</string>
    <key>CFBundleExecutable</key>
    <string>Chromance</string>
    <key>CFBundleIconFile</key>
    <string>AppIcon</string>
    <key>CFBundleIdentifier</key>
    <string>com.chromance.studio</string>
    <key>CFBundleInfoDictionaryVersion</key>
    <string>6.0</string>
    <key>CFBundleName</key>
    <string>Chromance</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
    <key>CFBundleShortVersionString</key>
    <string>3.14.0</string>
    <key>CFBundleVersion</key>
    <string>14</string>
    <key>LSMinimumSystemVersion</key>
    <string>13.0</string>
    <key>NSHighResolutionCapable</key>
    <true/>
    <key>NSSupportsAutomaticTermination</key>
    <false/>
    <key>NSSupportsSuddenTermination</key>
    <false/>
    <key>NSAppTransportSecurity</key>
    <dict>
        <key>NSAllowsLocalNetworking</key>
        <true/>
    </dict>
</dict>
</plist>
PLIST

echo "3/4 Compiling native Swift 6 Cocoa + WKWebView binary (Chromance, ${ARCH})..."
swiftc -O \
  -swift-version 6 \
  -target "${ARCH}-apple-macos13.0" \
  -framework Cocoa -framework WebKit \
  "$ROOT_DIR/src/macos/ChromanceApp.swift" \
  -o "$MACOS_DIR/Chromance"
chmod +x "$MACOS_DIR/Chromance"

echo "4/4 Signing & verifying Chromance.app..."
codesign --force --deep --sign "$CODESIGN_IDENTITY" "$APP_DIR"
codesign --verify --deep --strict "$APP_DIR"

echo "Done! Built native macOS app at: $APP_DIR"
ls -lh "$MACOS_DIR/Chromance" "$RES_DIR/AppIcon.icns"
