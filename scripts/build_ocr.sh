#!/bin/sh
# Build the text-recognition helper (Apple Vision, macOS only).
set -e
cd "$(dirname "$0")/.."
mkdir -p bin
swiftc -O tools/ocr.swift -o bin/ocr
echo "built bin/ocr"
