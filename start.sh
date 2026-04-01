#!/bin/bash
# Start Home Assistant Core
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
HA_VENV="$SCRIPT_DIR/.ha_venv"
HA_CONFIG="$SCRIPT_DIR/ha_config"

if [ ! -d "$HA_VENV" ]; then
    echo "Run ./setup.sh first"
    exit 1
fi

echo "Starting Home Assistant..."
echo "Dashboard: http://localhost:8123"
echo "Press Ctrl+C to stop"
echo ""

source "$HA_VENV/bin/activate"
hass -c "$HA_CONFIG"
