#!/usr/bin/env bash
# install.sh — Install niri-anim-switcher
set -euo pipefail  # Strict mode: exit on error, undefined vars, pipe failures

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP="niri-anim-switcher.py"
DEST_BIN="$HOME/.local/bin/niri-anim-switcher"
DEST_DESKTOP="$HOME/.local/share/applications/niri-anim-switcher.desktop"
ICON_NAME="preferences-system-windows"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

info() { echo -e "${GREEN}==>${NC} $1"; }
warn() { echo -e "${YELLOW}!=${NC} $1"; }
error() { echo -e "${RED}✗${NC} $1"; exit 1; }

info "niri Animation Switcher Installer"
echo ""

# Check python3
if ! command -v python3 &>/dev/null; then
    error "python3 not found. Please install Python 3."
fi

# Check PyGObject
if ! python3 -c "import gi" 2>/dev/null; then
    error "PyGObject (python3-gi) not found.\n  Install with:\n    Arch:   sudo pacman -S python-gobject\n    Ubuntu: sudo apt install python3-gi python3-gi-cairo\n    Fedora: sudo dnf install python3-gobject"
fi

# Check git if we might clone later
if ! command -v git &>/dev/null; then
    warn "git not found. You won't be able to clone the animation collection."
fi

# Create bin directory
mkdir -p "$HOME/.local/bin"

# Copy and set executable
cp "$SCRIPT_DIR/$APP" "$DEST_BIN"
chmod +x "$DEST_BIN"
info "Installed to $DEST_BIN"

# Create .desktop entry (overwrite if exists)
mkdir -p "$HOME/.local/share/applications"
cat > "$DEST_DESKTOP" <<EOF
[Desktop Entry]
Name=Niri Animation Switcher
Comment=Switch niri window animations from niri-animation-collection
Exec=$DEST_BIN
Icon=$ICON_NAME
Terminal=false
Type=Application
Categories=Settings;System;
Keywords=niri;wayland;animation;shader;
StartupNotify=true
EOF
info "Desktop entry created at $DEST_DESKTOP"

# Ensure ~/.local/bin is in PATH
if [[ ":$PATH:" != *":$HOME/.local/bin:"* ]]; then
    warn "\$HOME/.local/bin not in PATH. Add this to your shellrc:\n  export PATH=\"\$HOME/.local/bin:\$PATH\""
fi

# Offer to clone the collection
ANIM_DIR="$HOME/.config/niri/niri-animation-collection"
if [ ! -d "$ANIM_DIR" ]; then
    echo ""
    read -rp "⬇  Clone niri-animation-collection now? [Y/n] " yn
    case "${yn:-Y}" in
        [Yy]*)
            if command -v git &>/dev/null; then
                git clone --depth=1 https://github.com/jgarza9788/niri-animation-collection "$ANIM_DIR"
                info "Cloned to $ANIM_DIR"
            else
                error "git not available. Install git first or clone manually."
            fi
            ;;
        *)
            info "Skipped. You can clone later from the app."
            ;;
    esac
fi

echo ""
info "All done! Run with: niri-anim-switcher"
echo "  Or search 'Niri Animation Switcher' in your app launcher."