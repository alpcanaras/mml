#!/bin/sh
# Word list for the Wend solver: wordfreq-based list from
# github.com/kocagozhkn/linkedin-games-solver (list data: CC BY-SA 4.0, Robyn Speer's wordfreq).
set -e
cd "$(dirname "$0")/.."
mkdir -p data/downloads
curl -fsSL https://raw.githubusercontent.com/kocagozhkn/linkedin-games-solver/HEAD/wend-words.js -o data/downloads/wend-words.js
echo "saved data/downloads/wend-words.js"
