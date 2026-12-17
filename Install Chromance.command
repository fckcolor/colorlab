#!/usr/bin/env bash
# Double-click in Finder to build & install Chromance (OpenFX 1.4 + Chromance.app)
set -u
ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT_DIR"
"$ROOT_DIR/install.sh"
STATUS=$?
if [[ $STATUS -ne 0 ]]; then
    echo ""
    echo "Installation stopped with error code $STATUS."
    read -r -p "Press Enter to close this window..." _
fi
exit $STATUS
