#!/bin/bash
# The executable inside "BC-EYE Flash.app". Opens a Terminal window running flash.py.
#
# Assembled by software/utilities/make_app.sh - edit that and this, not the copy in ~/Applications.
#
# A Terminal window and not a silent background flash, for two reasons: the build output
# is the only diagnosis you get when a build fails, and flashing the worn build is a
# one-way door that has to be typed out before it happens.

PROJECT="__PROJECT__"
PYTHON="__PYTHON__"

# ~/Documents is iCloud-synced and files get evicted. An evicted file is NOT zero bytes -
# macOS keeps its full logical size in the directory entry and marks it "dataless"
# (SF_DATALESS, 0x40000000), which is exactly why a size test sails straight past one.
# Reading it then BLOCKS with no message at all. So check the flag, not the size.
# `brctl download` only requests the download; it does not wait for it.
if command -v brctl >/dev/null 2>&1; then
  brctl download "$PROJECT" >/dev/null 2>&1
fi

MISSING=""
for f in software/utilities/flash.py platformio.ini src/main.cpp; do
  flags=$(stat -f %f "$PROJECT/$f" 2>/dev/null || echo 0)
  if [ ! -s "$PROJECT/$f" ] || [ $(( flags & 0x40000000 )) -ne 0 ]; then
    MISSING="$MISSING $f"
  fi
done
if [ -n "$MISSING" ]; then
  osascript -e "display alert \"BC-EYE Flash\" message \"These files are not on disk yet (still in iCloud, not on disk):$MISSING

Open the project folder in Finder, wait for the download arrows to clear, then try again.\" as critical"
  exit 1
fi

# flash.py is stdlib-only on purpose, so fall back to the system Python rather than
# refusing to flash because the numpy/scipy virtualenv is the thing that is broken. The
# way out of a bad flash is another flash.
if [ ! -x "$PYTHON" ]; then
  PYTHON="$(command -v python3)"
fi
if [ ! -x "$PYTHON" ]; then
  osascript -e "display alert \"BC-EYE Flash\" message \"No python3 on this machine.\" as critical"
  exit 1
fi

CMD="cd '$PROJECT' && '$PYTHON' software/utilities/flash.py; echo; echo '  --- finished. Press Return to close. ---'; read -r _"

# Checked, not fired and forgotten. If the Automation prompt was declined, or Terminal
# cannot be driven, osascript fails and the app would otherwise do nothing whatsoever -
# a double-click with no window and no explanation.
if ! osascript <<APPLESCRIPT >/dev/null 2>&1
tell application "Terminal"
    activate
    do script "$CMD"
end tell
APPLESCRIPT
then
  osascript -e "display alert \"BC-EYE Flash\" message \"Could not open a Terminal window.

If you declined the permission prompt, allow BC-EYE Flash to control Terminal in System Settings > Privacy & Security > Automation, then try again.\" as critical"
  exit 1
fi
