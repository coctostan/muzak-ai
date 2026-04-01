#!/bin/bash
# Sync Google Sheet playlist and play on all devices
# This is the main command your friend runs.
#
# Usage:
#   ./sync_and_play.sh              # Play everything
#   ./sync_and_play.sh --stop       # Stop all
#   ./sync_and_play.sh --list       # See what would play
#   ./sync_and_play.sh --shuffle    # Shuffle albums

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
SYNC_VENV="$SCRIPT_DIR/.sync_venv"

if [ ! -d "$SYNC_VENV" ]; then
    echo "Run ./setup.sh first"
    exit 1
fi

"$SYNC_VENV/bin/python" "$SCRIPT_DIR/sync_playlist.py" "$@"
