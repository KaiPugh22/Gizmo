"""PlatformIO pre-build hook: refuse to build on a stale pin header.

A stale src/board_pins.h means the firmware would drive the previous board's pads, which
on this board can mean driving a servo rail during a reading. Cheap to check, so check.
"""

import subprocess
import sys
from pathlib import Path

Import("env")  # noqa: F821  - injected by SCons

# SCons runs this with exec(), so there is no __file__ to work from.
PROJECT = Path(env.subst("$PROJECT_DIR"))  # noqa: F821
TOOLS = PROJECT / "tools"

# The file this checks against lives in the full project repository, outside bc_eye. A copy
# of bc_eye on its own (the submission) cannot check it, so it says so and builds anyway.
SOURCES = [PROJECT.parent.parent.parent / "hardware" / "electronics" / "gpio_alloc.json"]
missing = [p for p in SOURCES if not p.exists()]
if missing:
    print("pin map check: skipped, not in this copy: " + ", ".join(p.name for p in missing))
else:
    result = subprocess.run(
        [sys.executable, str(TOOLS / "gen_pins.py"), "--check"],
        capture_output=True,
        text=True,
    )
    sys.stderr.write(result.stderr)
    if result.returncode != 0:
        print("*** board_pins.h is out of date. Run: python tools/gen_pins.py")
        env.Exit(1)  # noqa: F821
    else:
        print(result.stdout.strip())
