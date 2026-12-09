#!/bin/zsh
# Builds the "Door Sign" menu bar helper into ~/Applications (or the folder given: ./build_app.sh "/Applications/Door Sign.app").
# Needs Apple's command line tools (xcode-select --install). Re-run after editing DoorSign.swift or moving the
# door-sign folder: the app remembers where ./sign lives. macOS asks for Bluetooth permission again after a rebuild.
set -e
cd "${0:A:h}"
APP=${1:-$HOME/Applications/Door Sign.app}
pkill -f "$APP/Contents/MacOS/DoorSign" || true
rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS"
cat > "$APP/Contents/Info.plist" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>CFBundleName</key><string>Door Sign</string>
  <key>CFBundleIdentifier</key><string>local.door-sign</string>
  <key>CFBundleExecutable</key><string>DoorSign</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleShortVersionString</key><string>1.0</string>
  <key>LSMinimumSystemVersion</key><string>13.0</string>
  <key>LSUIElement</key><true/>
  <key>NSBluetoothAlwaysUsageDescription</key><string>Door Sign switches your LED strip over Bluetooth.</string>
  <key>SignScript</key><string>${PWD:h}/sign</string>
</dict></plist>
EOF
swiftc -O -swift-version 5 DoorSign.swift -o "$APP/Contents/MacOS/DoorSign"
codesign --force --sign - "$APP"
echo "Built $APP"
