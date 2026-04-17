#!/bin/bash

echo "
========================================
       LanShare Launcher
       Local File Sharing
========================================
"

DIR="$(cd "$(dirname "$0")" && pwd)"
PORT=8000

echo "[1/2] Shared directory (empty = current)"
read -r -p "Path: " USER_DIR
if [[ -n "$USER_DIR" ]]; then
    if [[ -d "$USER_DIR" ]]; then
        DIR="$USER_DIR"
    else
        echo "Directory not found, using current"
    fi
fi

echo ""
echo "[2/2] Port (empty = 8000)"
read -r -p "Port: " USER_PORT
if [[ -n "$USER_PORT" ]]; then
    PORT="$USER_PORT"
fi

echo ""
echo "----------------------------------------"
echo "  Directory: $DIR"
echo "  Port: $PORT"
echo "----------------------------------------"
echo ""
echo "Starting... (Ctrl+C to stop)"
echo ""

python3 lanshare.py --dir "$DIR" --port "$PORT"
