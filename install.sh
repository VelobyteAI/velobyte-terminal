#!/bin/bash
# Builds the app from your copy of Ghostty, using config.toml.
#   ./install.sh                 build and install everything
#   ./install.sh --config-only   apply config.toml without touching the app
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
CONF_HOME="$HOME/.config/velobyte-terminal"
BUILD="$HERE/build"

if [ ! -e "$HERE/config.toml" ]; then
  cp "$HERE/config.example.toml" "$HERE/config.toml"
  echo "Created config.toml. Set remote.host in it, then run ./install.sh again."
  exit 1
fi

settings="$(python3 "$HERE/tools/render-config.py" "$HERE/config.toml")"
eval "$settings"
DST_APP="$INSTALL_DIR/$APP_NAME.app"

mkdir -p "$BUILD" "$HOME/.local/bin"
# Open tabs are running the old copy, so replace the file instead of rewriting it.
install -m 755 "$HERE/velo-term" "$HOME/.local/bin/velo-term.new"
mv "$HOME/.local/bin/velo-term.new" "$HOME/.local/bin/velo-term"

if [ -n "$ICON" ]; then
  python3 "$HERE/tools/make-icon.py" "$ICON" "$BUILD/AppIcon.icns" "$CONF_HOME/icon.png"
fi

if [ -n "$NERD_FONT" ] && [ ! -e "$HOME/Library/Fonts/$FONT_FILE" ]; then
  curl -sfLo "$BUILD/$NERD_FONT.zip" "https://github.com/ryanoasis/nerd-fonts/releases/latest/download/$NERD_FONT.zip"
  unzip -oqj "$BUILD/$NERD_FONT.zip" "$FONT_FILE" -d "$HOME/Library/Fonts"
fi

if [ "${1:-}" = --config-only ]; then
  echo "Applied config.toml. Reload the app's config (Cmd+Shift+,) or reopen it."
  exit 0
fi

[ -d "$SRC_APP" ] || { echo "Ghostty not found at $SRC_APP. Get it from https://ghostty.org"; exit 1; }
[ "$DST_APP" != "$SRC_APP" ] || { echo "app.name would overwrite Ghostty itself"; exit 1; }
if [ -e "$DST_APP" ] &&
  [ "$(/usr/libexec/PlistBuddy -c 'Print :CFBundleIdentifier' "$DST_APP/Contents/Info.plist" 2>/dev/null)" != "$BUNDLE_ID" ]; then
  echo "$DST_APP exists and is a different app. Change app.name in config.toml."
  exit 1
fi

if [ -e "$DST_APP" ]; then
  osascript -e "tell application id \"$BUNDLE_ID\" to quit" 2>/dev/null || true
  rm -rf "$DST_APP"
fi
mkdir -p "$INSTALL_DIR"
ditto "$SRC_APP" "$DST_APP"

PLIST="$DST_APP/Contents/Info.plist"
pb() { /usr/libexec/PlistBuddy -c "$1" "$PLIST" 2>/dev/null || true; }
if [ -n "$ICON" ]; then
  cp "$BUILD/AppIcon.icns" "$DST_APP/Contents/Resources/Ghostty.icns"
  rm -f "$DST_APP/Contents/Resources/Assets.car"
  pb "Delete :CFBundleIconName"
  pb "Set :CFBundleIconFile Ghostty.icns"
fi
pb "Delete :CFBundleDisplayName"
pb "Delete :SUFeedURL"
pb "Delete :LSEnvironment"
pb "Set :CFBundleIdentifier $BUNDLE_ID"
pb "Set :CFBundleName $APP_NAME"
pb "Add :CFBundleDisplayName string $APP_NAME"
pb "Add :LSEnvironment dict"
pb "Add :LSEnvironment:XDG_CONFIG_HOME string $CONF_HOME"
/usr/libexec/PlistBuddy -c "Print :CFBundleIdentifier" "$PLIST" | grep -qx "$BUNDLE_ID"

codesign -d --entitlements :- "$SRC_APP" >"$BUILD/entitlements.plist" 2>/dev/null
codesign --force --deep --sign - --entitlements "$BUILD/entitlements.plist" "$DST_APP"
xattr -cr "$DST_APP"
/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister -f "$DST_APP"
touch "$DST_APP"
echo "Installed $DST_APP"
