#!/bin/bash
# Install a LaunchAgent so HA starts automatically on login.
# Run once after setup.sh

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PLIST_NAME="com.muzakai.homeassistant"
PLIST_PATH="$HOME/Library/LaunchAgents/${PLIST_NAME}.plist"

cat > "$PLIST_PATH" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>${PLIST_NAME}</string>
    <key>ProgramArguments</key>
    <array>
        <string>${SCRIPT_DIR}/.ha_venv/bin/hass</string>
        <string>-c</string>
        <string>${SCRIPT_DIR}/ha_config</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>StandardOutPath</key>
    <string>${SCRIPT_DIR}/ha_stdout.log</string>
    <key>StandardErrorPath</key>
    <string>${SCRIPT_DIR}/ha_stderr.log</string>
</dict>
</plist>
EOF

launchctl load "$PLIST_PATH"

echo "Home Assistant will now start automatically on login."
echo "Logs: ${SCRIPT_DIR}/ha_stdout.log"
echo ""
echo "To disable: launchctl unload $PLIST_PATH"
echo "To re-enable: launchctl load $PLIST_PATH"
