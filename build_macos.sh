#!/bin/bash

# KDIXync MacOS Build Script
# This script builds a standalone MacOS .app bundle

set -e

echo "🏗️  KDIXync MacOS Build Script"
echo "================================"

# Check if pyinstaller is installed
if ! command -v pyinstaller &> /dev/null; then
    echo "❌ PyInstaller not found. Installing..."
    pip install pyinstaller
fi

# Clean previous build artifacts
echo "🧹 Cleaning previous build artifacts..."
rm -rf build dist KDIXync.app

# Run PyInstaller
echo "📦 Building MacOS application bundle..."
pyinstaller KDIXync.spec

# Check if build was successful
if [ -d "dist/KDIXync.app" ]; then
    echo "✅ Build successful!"
    echo "📍 Application location: dist/KDIXync.app"
    echo ""
    echo "To run the app:"
    echo "  open dist/KDIXync.app"
    echo ""
    echo "To create a DMG (optional):"
    echo "  hdiutil create -volname KDIXync -srcfolder dist/KDIXync.app -ov -format UDZO KDIXync.dmg"
else
    echo "❌ Build failed. Please check the output above for errors."
    exit 1
fi
