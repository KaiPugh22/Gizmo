#!/bin/bash
# The executable inside "BC-EYE Calibrate.app". Its whole job is to get a real Terminal
# window up with calibrate.py running in it, because the calibration is a conversation:
# it speaks cues, it waits for the electrodes to be re-wet, and it asks before writing to
# the board. A .app that ran it headlessly would be a .app that could not ask.
#
# Assembled by software/utilities/make_app.sh - edit that and this, not the copy in ~/Applications.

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
for f in software/utilities/calibrate.py software/utilities/fit.py software/utilities/blink_capture.py software/utilities/gazecal.py; do
  flags=$(stat -f %f "$PROJECT/$f" 2>/dev/null || echo 0)
  if [ ! -s "$PROJECT/$f" ] || [ $(( flags & 0x40000000 )) -ne 0 ]; then
    MISSING="$MISSING $f"
  fi
done
if [ -n "$MISSING" ]; then
  osascript -e "display alert \"BC-EYE Calibrate\" message \"These files are not on disk yet (still in iCloud, not on disk):$MISSING

Open the project folder in Finder, wait for the download arrows to clear, then try again.\" as critical"
  exit 1
fi

if [ ! -x "$PYTHON" ]; then
  osascript -e "display alert \"BC-EYE Calibrate\" message \"The Python environment is missing:

$PYTHON

Rebuild it, then run software/utilities/make_app.sh again.\" as critical"
  exit 1
fi

# Terminal needs a single quoted command. The trailing read keeps the window up on
# failure, so an error message is still readable instead of vanishing with the shell.
CMD="cd '$PROJECT' && '$PYTHON' software/utilities/calibrate.py; echo; echo '  --- finished. Press Return to close. ---'; read -r _"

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
  osascript -e "display alert \"BC-EYE Calibrate\" message \"Could not open a Terminal window.

If you declined the permission prompt, allow BC-EYE Calibrate to control Terminal in System Settings > Privacy & Security > Automation, then try again.\" as critical"
  exit 1
fi
