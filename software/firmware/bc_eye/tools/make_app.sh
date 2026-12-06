#!/bin/bash
# Build the BC-EYE apps into ~/Applications, so each is one click from the launcher:
#
#   BC-EYE             a real window over both tools - the one to use
#   BC-EYE Calibrate   the Terminal-window version, kept as a fallback
#   BC-EYE Flash       the Terminal-window version, kept as a fallback
#
# The two Terminal ones are kept because the GUI runs the same Python underneath, and
# when the thing being diagnosed is that Python, a shell is where you want to be.
#
# ~/Applications rather than /Applications on purpose: no admin password, and Spotlight
# and Launchpad index it just the same.
#
# The bundles are generated rather than committed because they carry absolute paths to
# this checkout and its virtualenv, and those differ per machine. Re-run this after
# moving the project or rebuilding .venv.
#
#   software/utilities/make_app.sh            all three
#   software/utilities/make_app.sh gui        just the window
#   software/utilities/make_app.sh calibrate  just that one
#   software/utilities/make_app.sh flash
set -eu

HERE="$(cd "$(dirname "$0")" && pwd)"
PROJECT="$(cd "$HERE/.." && pwd)"

PYTHON="$PROJECT/.venv/bin/python3"
if [ ! -x "$PYTHON" ]; then
  PYTHON="$(command -v python3)"
  echo "note: no .venv in $PROJECT - using $PYTHON."
  echo "      BC-EYE Flash is stdlib-only and will work; BC-EYE Calibrate needs"
  echo "      numpy and scipy, so install them there or rebuild .venv."
fi

# name | launcher script | bundle id suffix | icon word | what it says in Finder
build_app() {
  local display="$1" launcher="$2" ident="$3" blurb="$4"
  local appdir="$HOME/Applications/$display.app"

  rm -rf "$appdir"
  mkdir -p "$appdir/Contents/MacOS" "$appdir/Contents/Resources"

  sed -e "s|__PROJECT__|$PROJECT|g" -e "s|__PYTHON__|$PYTHON|g" \
      "$HERE/mac_app/$launcher" > "$appdir/Contents/MacOS/run"
  chmod +x "$appdir/Contents/MacOS/run"

  cat > "$appdir/Contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleName</key><string>$display</string>
  <key>CFBundleDisplayName</key><string>$display</string>
  <key>CFBundleIdentifier</key><string>com.kai.bceye.$ident</string>
  <key>CFBundleVersion</key><string>1</string>
  <key>CFBundleShortVersionString</key><string>1.0</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleExecutable</key><string>run</string>
  <key>CFBundleIconFile</key><string>icon</string>
  <key>LSMinimumSystemVersion</key><string>12.0</string>
  <!-- No window of its own: it drives Terminal. Without this it sits in the Dock as a
       second, permanently blank application. -->
  <key>LSUIElement</key><true/>
  <key>NSHumanReadableCopyright</key><string>$blurb</string>
  <!-- The work happens in Terminal, so macOS attributes the camera and serial prompts
       there. Declared anyway so the reason is visible wherever they are attributed. -->
  <key>NSCameraUsageDescription</key>
  <string>BC-EYE uses the webcam to see when you actually blink, so the board's blink detector can be fitted against something other than a guess.</string>
  <key>NSAppleEventsUsageDescription</key>
  <string>$display opens a Terminal window to run in.</string>
</dict>
</plist>
PLIST

  if [ -f "$HERE/mac_app/$ident.icns" ]; then
    cp "$HERE/mac_app/$ident.icns" "$appdir/Contents/Resources/icon.icns"
  fi

  # Clear the quarantine bit and nudge Launch Services, or the first double-click gets a
  # "damaged application" dialog and the icon takes minutes to appear in Launchpad.
  xattr -cr "$appdir" 2>/dev/null || true
  touch "$appdir"
  /System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister \
    -f "$appdir" 2>/dev/null || true

  echo "built: $appdir"
}

# The native window. swiftc straight to a binary - there is no Xcode project, because a
# project file would be a second place for the paths below to be wrong.
build_gui() {
  local appdir="$HOME/Applications/BC-EYE.app"
  local target="arm64-apple-macos14"

  if ! command -v swiftc >/dev/null 2>&1; then
    echo "skipping BC-EYE.app: no swiftc. Install the Xcode command line tools."
    return 0
  fi

  # Read-only check, before anything is deleted. Rebuilding over a running app removes
  # the bundle from under the live process: the old code keeps running, clicking the icon
  # just raises the stale window, and it may be mid-flash.
  if pgrep -f "BC-EYE.app/Contents/MacOS/BC-EYE" >/dev/null 2>&1; then
    echo "BC-EYE.app is running - quit it (Cmd+Q) before rebuilding."
    echo "  Rebuilding would delete the bundle under the live process."
    return 1
  fi

  rm -rf "$appdir"
  mkdir -p "$appdir/Contents/MacOS" "$appdir/Contents/Resources"

  # Built unoptimised when DEBUG=1, because -O on this file takes most of a minute.
  local opt="-O"
  [ "${DEBUG:-0}" = "1" ] && opt="-Onone"

  echo "compiling BC-EYE.app (swiftc $opt)..."
  if ! swiftc -parse-as-library -swift-version 5 -target "$target" $opt \
       -o "$appdir/Contents/MacOS/BC-EYE" "$HERE/mac_app/BCEye.swift"; then
    echo "BC-EYE.app FAILED to compile - the Terminal apps are unaffected."
    rm -rf "$appdir"
    return 1
  fi

  # The window finds the project and the interpreter through these two keys. Baking them
  # into Info.plist rather than the binary means a wrong path is visible with plutil
  # instead of needing a rebuild to inspect.
  cat > "$appdir/Contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleName</key><string>BC-EYE</string>
  <key>CFBundleDisplayName</key><string>BC-EYE</string>
  <key>CFBundleIdentifier</key><string>com.kai.bceye.gui</string>
  <key>CFBundleVersion</key><string>1</string>
  <key>CFBundleShortVersionString</key><string>1.0</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleExecutable</key><string>BC-EYE</string>
  <key>CFBundleIconFile</key><string>icon</string>
  <key>LSMinimumSystemVersion</key><string>14.0</string>
  <key>NSHighResolutionCapable</key><true/>
  <key>NSHumanReadableCopyright</key><string>Flashes and calibrates the BC-EYE board.</string>
  <key>BCEyeProject</key><string>$PROJECT</string>
  <key>BCEyePython</key><string>$PYTHON</string>
  <!-- The webcam is opened by ffmpeg under this app, so the prompt is attributed here
       rather than to Terminal as it was for the script version. -->
  <key>NSCameraUsageDescription</key>
  <string>BC-EYE uses the webcam to see when you actually blink, so the board's blink detector can be fitted against something other than a guess.</string>
</dict>
</plist>
PLIST

  if [ -f "$HERE/mac_app/gui.icns" ]; then
    cp "$HERE/mac_app/gui.icns" "$appdir/Contents/Resources/icon.icns"
  fi

  # Ad-hoc signed. Without a signature macOS refuses to persist TCC grants, so the
  # camera prompt would come back on every launch.
  codesign --force --deep --sign - "$appdir" >/dev/null 2>&1 \
    || echo "note: could not ad-hoc sign - the camera prompt may repeat each launch."

  xattr -cr "$appdir" 2>/dev/null || true
  touch "$appdir"
  /System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister \
    -f "$appdir" 2>/dev/null || true

  echo "built: $appdir"
}

WHICH="${1:-all}"

case "$WHICH" in
  all|both) build_gui || true
            build_app "BC-EYE Calibrate" "launcher.sh" "calibrate" \
                      "Records, fits and transfers BC-EYE's per-placement calibration."
            build_app "BC-EYE Flash" "flash_launcher.sh" "flash" \
                      "Builds, uploads and verifies BC-EYE firmware." ;;
  gui)      build_gui ;;
  calibrate) build_app "BC-EYE Calibrate" "launcher.sh" "calibrate" \
                       "Records, fits and transfers BC-EYE's per-placement calibration." ;;
  flash)    build_app "BC-EYE Flash" "flash_launcher.sh" "flash" \
                      "Builds, uploads and verifies BC-EYE firmware." ;;
  *) echo "usage: $0 [all|gui|calibrate|flash]"; exit 2 ;;
esac

echo "  project: $PROJECT"
echo "  python:  $PYTHON"
