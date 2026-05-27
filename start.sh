#!/bin/bash
cd "$(dirname "$0")"

echo "============================================"
echo "  Wikipedia x NewspaperArchive"
echo "============================================"
echo

if ! command -v python3 &>/dev/null; then
    echo "Python is not installed."
    echo "Download it from: https://www.python.org/downloads/"
    read -p "Press Enter to exit..."
    exit 1
fi

echo "Setting up... (this may take a minute the first time)"
python3 -m pip install flask anthropic -q
echo

if [ -f .api_key ]; then
    export ANTHROPIC_API_KEY=$(cat .api_key)
else
    echo "To analyze clippings, the tool needs your Anthropic API key."
    echo
    echo "  1. Go to: https://console.anthropic.com/"
    echo "  2. Sign in, click API Keys, create a key, copy it"
    echo
    read -p "Paste your API key here and press Enter: " ANTHROPIC_API_KEY
    export ANTHROPIC_API_KEY
    echo "$ANTHROPIC_API_KEY" > .api_key
    echo
    echo "Key saved -- you won't be asked again."
    echo
fi

echo "Opening http://localhost:5000 ..."
echo "(Keep this window open while you use the tool. Close it when done.)"
echo
sleep 1
open http://localhost:5000 2>/dev/null || xdg-open http://localhost:5000 2>/dev/null
python3 app.py
