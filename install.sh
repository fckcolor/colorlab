#!/usr/bin/env bash
# Chromance — 1-Click Installer for macOS Apple Silicon (EN / TR)
# Sets up Python environment, builds Chromance.ofx.bundle + Chromance.app,
# installs OpenFX plugin into /Library/OFX/Plugins/ via macOS admin dialog,
# and launches Chromance.app.
set -euo pipefail

# Ensure Homebrew & user-local uv/Python paths are available when launched from Finder (.command)
export PATH="/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin:$HOME/.cargo/bin:$PATH"

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
NO_OPEN=0
SKIP_OFX_INSTALL=0
CHECK_ONLY=0

for arg in "$@"; do
    case "$arg" in
        --no-open)          NO_OPEN=1 ;;
        --skip-ofx-install) SKIP_OFX_INSTALL=1 ;;
        --check-only)       CHECK_ONLY=1 ;;
        -h|--help)
            echo "Usage: ./install.sh [--no-open] [--skip-ofx-install] [--check-only]"
            exit 0
            ;;
        *)
            echo "Unknown option: $arg" >&2
            exit 2
            ;;
    esac
done

echo "============================================================"
echo "  Chromance v3.14.0-beta — macOS Apple Silicon Installer"
echo "============================================================"
echo ""

if [[ "$(uname -s)" != "Darwin" ]]; then
    echo "ERROR: Chromance OpenFX + Metal GPU requires macOS (Apple Silicon)." >&2
    exit 1
fi

ARCH="$(uname -m)"
if [[ "$ARCH" != "arm64" ]]; then
    echo "WARNING: Detected architecture '$ARCH'. Chromance Metal GPU is optimized for Apple Silicon (arm64)."
fi

# 1. Verify Xcode Command Line Tools (use xcode-select -p so macOS /usr/bin/clang++ stub doesn't fool us)
if ! xcode-select -p >/dev/null 2>&1 || ! command -v clang++ >/dev/null 2>&1 || ! command -v swiftc >/dev/null 2>&1; then
    echo "ERROR: Xcode Command Line Tools (clang++ / swiftc) are required." >&2
    echo "Run:  xcode-select --install" >&2
    exit 1
fi

if [[ "$CHECK_ONLY" -eq 1 ]]; then
    echo "[check-only] Prerequisites OK: macOS ($ARCH), clang++, swiftc."
    exit 0
fi

# 2. Python virtual environment setup (prefers uv, falls back cleanly to python3 venv + pip)
echo "[1/4] Setting up Python environment (.venv)..."
cd "$ROOT_DIR"
if command -v uv >/dev/null 2>&1; then
    uv sync --extra dev --extra tools
elif command -v python3 >/dev/null 2>&1; then
    if [[ ! -x "$ROOT_DIR/.venv/bin/python" ]]; then
        python3 -m venv "$ROOT_DIR/.venv"
    fi
    "$ROOT_DIR/.venv/bin/python" -m pip install --upgrade pip >/dev/null
    "$ROOT_DIR/.venv/bin/python" -m pip install -e ".[dev,tools]"
else
    echo "ERROR: Neither 'uv' nor 'python3' was found." >&2
    echo "Install uv (recommended):  curl -LsSf https://astral.sh/uv/install.sh | sh" >&2
    exit 1
fi

# 3. Build & sign OpenFX 1.4 plugin (C++17 + Metal GPU + ARM64 harness)
echo ""
echo "[2/4] Building & signing Chromance.ofx.bundle (OpenFX 1.4 + Metal GPU)..."
"$ROOT_DIR/scripts/build_ofx_plugin.sh"

# 4. Build & sign native Swift 6 Chromance.app
echo ""
echo "[3/4] Building & signing native Swift 6 Chromance.app..."
"$ROOT_DIR/scripts/build_macos_app.sh"

# 5. Install Chromance.ofx.bundle into /Library/OFX/Plugins/
echo ""
if [[ "$SKIP_OFX_INSTALL" -eq 1 ]]; then
    echo "[4/4] Skipping /Library/OFX/Plugins installation (--skip-ofx-install)."
else
    echo "[4/4] Installing Chromance.ofx.bundle into /Library/OFX/Plugins/ ..."
    echo "      macOS will prompt once for administrator permission."
    INSTALL_OK=0
    if command -v osascript >/dev/null 2>&1 && [[ -z "${SSH_CONNECTION:-}" ]]; then
        OSA_OUT=""
        if OSA_OUT="$(osascript \
            -e 'use scripting additions' \
            -e 'on run argv' \
            -e 'set cmd to (quoted form of (item 1 of argv)) & " --install-only"' \
            -e 'do shell script cmd with administrator privileges' \
            -e 'end run' \
            "$ROOT_DIR/scripts/build_ofx_plugin.sh" 2>&1)"; then
            INSTALL_OK=1
            if [[ -n "$OSA_OUT" ]]; then
                printf '%s\n' "$OSA_OUT"
            fi
        elif [[ "$OSA_OUT" == *"(-128)"* || "$OSA_OUT" == *"canceled"* || "$OSA_OUT" == *"iptal"* ]]; then
            echo "Installation canceled at the administrator password prompt." >&2
            echo "You can finish installing the OpenFX plugin later by running:" >&2
            echo "  sudo \"$ROOT_DIR/scripts/build_ofx_plugin.sh\" --install-only" >&2
            exit 1
        fi
    fi
    if [[ "$INSTALL_OK" -eq 0 ]]; then
        echo "Falling back to Terminal sudo prompt..."
        sudo "$ROOT_DIR/scripts/build_ofx_plugin.sh" --install-only
    fi
fi

echo ""
echo "============================================================"
echo "  Chromance Installed Successfully! / Kurulum Tamamlandı!"
echo "============================================================"
echo "  • OpenFX Plugin : /Library/OFX/Plugins/Chromance.ofx.bundle"
echo "  • Studio App    : $ROOT_DIR/Chromance.app"
echo "  • Next step     : Restart DaVinci Resolve → Color → Effects → Chromance → Chromance HK"
echo ""

if [[ "$NO_OPEN" -eq 0 ]]; then
    open "$ROOT_DIR/Chromance.app"
fi
