#!/bin/bash
# Stop Home Assistant Core
echo "Stopping Home Assistant..."
pkill -f "hass -c" 2>/dev/null && echo "Stopped" || echo "Not running"
