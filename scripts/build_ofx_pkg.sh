#!/usr/bin/env bash
# Build a double-clickable macOS .pkg installer for Chromance.ofx.bundle
# Installs directly into /Library/OFX/Plugins/Chromance.ofx.bundle (zero Terminal commands for end users).
# Uses --install-location "/Library/OFX/Plugins" and strips xattrs so /Library permissions are never
# altered and zero AppleDouble (._*) files appear in the BOM.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
BUILD_DIR="$ROOT_DIR/build"
BUNDLE_DIR="$BUILD_DIR/Chromance.ofx.bundle"
ARCH="${ARCH:-$(uname -m)}"
VERSION="3.14.0"
OUT_PKG="${1:-$BUILD_DIR/Chromance-OFX-v${VERSION}-beta-macOS-${ARCH}.pkg}"

if [[ ! -d "$BUNDLE_DIR" ]]; then
    echo "OpenFX bundle not found — building first..."
    "$ROOT_DIR/scripts/build_ofx_plugin.sh"
fi

# Stage under canonical physical temp dir (pwd -P) so pkgbuild never trips on /tmp symlinks or spaces/quotes
PKG_WORK="$(cd "$(mktemp -d /tmp/chromance_pkg_work.XXXXXX)" && pwd -P)"
trap 'rm -rf "$PKG_WORK"' EXIT
PKG_STAGE="$PKG_WORK/stage"
PKG_SCRIPTS="$PKG_WORK/scripts"
mkdir -p "$PKG_STAGE" "$PKG_SCRIPTS" "$(dirname "$OUT_PKG")"

# Copy without resource forks/xattrs and verify embedded Mach-O code signature
ditto --norsrc "$BUNDLE_DIR" "$PKG_STAGE/Chromance.ofx.bundle"
xattr -cr "$PKG_STAGE" 2>/dev/null || true
codesign --verify --deep --strict "$PKG_STAGE/Chromance.ofx.bundle"

# Clean any legacy EARLY_ONE.ofx.bundle or older Chromance.ofx.bundle before installing
cat > "$PKG_SCRIPTS/preinstall" << 'PRE'
#!/usr/bin/env bash
set -euo pipefail
mkdir -p /Library/OFX/Plugins
rm -rf /Library/OFX/Plugins/EARLY_ONE.ofx.bundle /Library/OFX/Plugins/Chromance.ofx.bundle
exit 0
PRE
chmod +x "$PKG_SCRIPTS/preinstall"
xattr -cr "$PKG_SCRIPTS" 2>/dev/null || true

COMP_PKG="$PKG_WORK/Chromance-OFX-component.pkg"
TMP_OUT_PKG="$PKG_WORK/out.pkg"
rm -f "$OUT_PKG"

# Disable bundle relocation if pkgbuild --analyze detects any relocatable bundle (bash 3.2 set -u safe)
PLIST_PATH="$PKG_WORK/ofx_component.plist"
COPYFILE_DISABLE=1 pkgbuild --analyze --root "$PKG_STAGE" "$PLIST_PATH" >/dev/null
if /usr/libexec/PlistBuddy -c "Print :0:BundleIsRelocatable" "$PLIST_PATH" >/dev/null 2>&1; then
    /usr/libexec/PlistBuddy -c "Set :0:BundleIsRelocatable false" "$PLIST_PATH"
    COPYFILE_DISABLE=1 pkgbuild \
        --root "$PKG_STAGE" \
        --component-plist "$PLIST_PATH" \
        --scripts "$PKG_SCRIPTS" \
        --identifier "com.chromance.ofx.hk.pkg" \
        --version "$VERSION" \
        --install-location "/Library/OFX/Plugins" \
        "$COMP_PKG"
else
    COPYFILE_DISABLE=1 pkgbuild \
        --root "$PKG_STAGE" \
        --scripts "$PKG_SCRIPTS" \
        --identifier "com.chromance.ofx.hk.pkg" \
        --version "$VERSION" \
        --install-location "/Library/OFX/Plugins" \
        "$COMP_PKG"
fi

# Wrap into a clean macOS Distribution .pkg restricted to host architecture & local system domain
DIST_XML="$PKG_WORK/ofx_distribution.xml"
cat > "$DIST_XML" << XML
<?xml version="1.0" encoding="utf-8"?>
<installer-gui-script minSpecVersion="2">
    <title>Chromance HK OpenFX 1.4 (v${VERSION}-beta)</title>
    <options customize="never" require-scripts="false" hostArchitectures="${ARCH}"/>
    <domains enable_anywhere="false" enable_currentUserHome="false" enable_localSystem="true"/>
    <choices-outline>
        <line choice="default">
            <line choice="com.chromance.ofx.hk.pkg"/>
        </line>
    </choices-outline>
    <choice id="default"/>
    <choice id="com.chromance.ofx.hk.pkg" visible="false">
        <pkg-ref id="com.chromance.ofx.hk.pkg"/>
    </choice>
    <pkg-ref id="com.chromance.ofx.hk.pkg" version="${VERSION}" onConclusion="none">Chromance-OFX-component.pkg</pkg-ref>
</installer-gui-script>
XML

COPYFILE_DISABLE=1 productbuild \
    --distribution "$DIST_XML" \
    --package-path "$PKG_WORK" \
    "$TMP_OUT_PKG"

mv "$TMP_OUT_PKG" "$OUT_PKG"
echo "Built macOS installer package: $OUT_PKG"
ls -lh "$OUT_PKG"
