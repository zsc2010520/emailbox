#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
D="${1:?build directory}"
ID="${SIGN_ID:--}"
SIGN=(-f -s "$ID")
LABEL=local
if [[ "$ID" != - ]]; then
    SIGN+=(--options runtime --timestamp)
    LABEL=signed
fi
STAGE=$(mktemp -d "$D/stage.XXXXXX")
APP="$STAGE/Emailbox.app"
C="$APP/Contents"
mkdir -p "$C/MacOS" "$C/Resources" "$D/icon.iconset"
swift Icon.swift "$D/icon.iconset"
iconutil -c icns "$D/icon.iconset" -o "$C/Resources/Emailbox.icns"
swiftc -O -parse-as-library -target arm64-apple-macos13.0 Emailbox.swift -o "$C/MacOS/Emailbox"
ditto "$D/dist-arm/EmailboxMCP" "$C/Resources/EmailboxMCP"
cat >"$C/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<plist version="1.0"><dict>
<key>CFBundleIdentifier</key><string>com.supanchor.emailbox</string>
<key>CFBundleName</key><string>Emailbox</string>
<key>CFBundleExecutable</key><string>Emailbox</string>
<key>CFBundleIconFile</key><string>Emailbox</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>0.2.0</string>
<key>CFBundleVersion</key><string>3</string>
<key>LSMinimumSystemVersion</key><string>13.0</string>
<key>CFBundleDevelopmentRegion</key><string>zh_CN</string>
<key>NSHighResolutionCapable</key><true/>
</dict></plist>
PLIST
xattr -cr "$APP"
R="$C/Resources/EmailboxMCP"
if [[ "$ID" != - ]]; then
    find "$R" -type f \( -name '*.dylib' -o -name '*.so' \) -exec codesign "${SIGN[@]}" {} \;
    codesign "${SIGN[@]}" "$R/_internal/Python.framework/Versions/3.13"
fi
codesign "${SIGN[@]}" --identifier com.supanchor.emailbox.mcp "$R/EmailboxMCP"
codesign "${SIGN[@]}" "$APP"
codesign --verify --deep --strict --verbose=2 "$APP"
ln -s /Applications "$STAGE/Applications"
cd "$D"
FILE="Emailbox-0.2.0-macOS-arm64-$LABEL.dmg"
hdiutil create -ov -fs HFS+ -format UDZO -volname "Emailbox" -srcfolder "$STAGE" "$FILE"
if [[ "$ID" != - ]]; then
    codesign -s "$ID" --timestamp "$FILE"
fi
shasum -a 256 "$FILE" >"$FILE.sha256"
echo "$APP"
