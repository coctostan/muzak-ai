#!/bin/bash
# ===========================================
# Muzak AI - Full Setup
# Installs Home Assistant Core + sync tools
# ===========================================
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

echo "=========================================="
echo "  Muzak AI Setup"
echo "=========================================="

# -------------------------------------------
# Prerequisites: Homebrew, Python 3.12+, ffmpeg
# -------------------------------------------

# Install Homebrew if missing
if ! command -v brew &> /dev/null; then
    echo ""
    echo "Installing Homebrew (Mac package manager)..."
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

    # Add brew to PATH for this session (Apple Silicon vs Intel)
    if [ -f /opt/homebrew/bin/brew ]; then
        eval "$(/opt/homebrew/bin/brew shellenv)"
    elif [ -f /usr/local/bin/brew ]; then
        eval "$(/usr/local/bin/brew shellenv)"
    fi
fi
echo "[ok] Homebrew"

# Install or upgrade Python 3.12+ if needed
NEED_PYTHON=false
if ! command -v python3 &> /dev/null; then
    NEED_PYTHON=true
else
    PYTHON_VERSION=$(python3 --version 2>&1 | grep -oE '[0-9]+\.[0-9]+')
    PYTHON_MAJOR=$(echo "$PYTHON_VERSION" | cut -d. -f1)
    PYTHON_MINOR=$(echo "$PYTHON_VERSION" | cut -d. -f2)
    if [ "$PYTHON_MAJOR" -lt 3 ] || ([ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -lt 12 ]); then
        NEED_PYTHON=true
    fi
fi

if [ "$NEED_PYTHON" = true ]; then
    echo ""
    echo "Installing Python 3.12..."
    brew install python@3.12

    # Use the brew-installed Python
    PYTHON_CMD="$(brew --prefix python@3.12)/bin/python3.12"
    if [ ! -f "$PYTHON_CMD" ]; then
        PYTHON_CMD="$(brew --prefix)/bin/python3.12"
    fi
else
    PYTHON_CMD="python3"
fi

PYTHON_VERSION=$($PYTHON_CMD --version 2>&1 | grep -oE '[0-9]+\.[0-9]+')
echo "[ok] Python $PYTHON_VERSION"

# Install ffmpeg if missing (needed by some HA media components)
if ! command -v ffmpeg &> /dev/null; then
    echo ""
    echo "Installing ffmpeg (needed for media playback)..."
    brew install ffmpeg
fi
echo "[ok] ffmpeg"

# -------------------------------------------
# 1. Home Assistant Core venv
# -------------------------------------------
echo ""
echo "[1/4] Setting up Home Assistant Core..."
HA_VENV="$SCRIPT_DIR/.ha_venv"

if [ ! -d "$HA_VENV" ]; then
    "$PYTHON_CMD" -m venv "$HA_VENV"
    echo "  Created venv at .ha_venv"
fi

source "$HA_VENV/bin/activate"
pip install -q --upgrade pip wheel

# Install HA Core
pip install -q homeassistant

echo "  Home Assistant Core installed"

# -------------------------------------------
# 2. Sync script venv (separate to avoid conflicts)
# -------------------------------------------
echo ""
echo "[2/4] Setting up sync script..."
SYNC_VENV="$SCRIPT_DIR/.sync_venv"

if [ ! -d "$SYNC_VENV" ]; then
    "$PYTHON_CMD" -m venv "$SYNC_VENV"
fi

"$SYNC_VENV/bin/pip" install -q --upgrade pip
"$SYNC_VENV/bin/pip" install -q -r requirements.txt

echo "  Sync dependencies installed"

# -------------------------------------------
# 3. HA config directory
# -------------------------------------------
echo ""
echo "[3/4] Setting up HA config..."
HA_CONFIG="$SCRIPT_DIR/ha_config"
mkdir -p "$HA_CONFIG"

# Only copy our base config if HA hasn't been initialized yet
if [ ! -f "$HA_CONFIG/configuration.yaml" ]; then
    cp "$SCRIPT_DIR/ha_config_templates/configuration.yaml" "$HA_CONFIG/configuration.yaml" 2>/dev/null || true
    echo "  Config templates copied"
else
    echo "  HA config already exists"
fi

# -------------------------------------------
# 4. Muzak config
# -------------------------------------------
echo ""
echo "[4/4] Checking muzak config..."
if [ ! -f "$SCRIPT_DIR/config.yaml" ]; then
    cp "$SCRIPT_DIR/config.example.yaml" "$SCRIPT_DIR/config.yaml"
    echo "  Created config.yaml — EDIT THIS with your values"
else
    echo "  config.yaml exists"
fi

deactivate

echo ""
echo "=========================================="
echo "  Setup complete!"
echo "=========================================="
echo ""
echo "NEXT STEPS:"
echo ""
echo "  1. Start Home Assistant:"
echo "     ./start.sh"
echo ""
echo "  2. Open http://localhost:8123 in your browser"
echo "     - Create an account (first time only)"
echo "     - HA will auto-discover your Sonos speakers"
echo "     - Add Cambridge Audio integration:"
echo "       Settings → Devices → Add Integration → Cambridge Audio"
echo "       Enter your CXN v2's IP address"
echo ""
echo "  3. Create a Long-Lived Access Token:"
echo "     Profile (bottom-left) → Security → Long-Lived Access Tokens"
echo "     Copy the token into config.yaml → home_assistant.token"
echo ""
echo "  4. Set up Google Sheets access (one-time OAuth, no service account):"
echo "     - Go to https://console.cloud.google.com/apis/credentials"
echo "     - Create an OAuth 2.0 Client ID (type: Desktop app)"
echo "     - Download the JSON, save as: $SCRIPT_DIR/client_secret.json"
echo "     - Enable Google Sheets API: https://console.cloud.google.com/apis/library/sheets.googleapis.com"
echo "     - First run of sync_and_play.sh will open browser to log in"
echo ""
echo "  5. Edit config.yaml with your device entity IDs and Sheet ID"
echo ""
echo "  6. Sync your playlist and play:"
echo "     ./sync_and_play.sh"
