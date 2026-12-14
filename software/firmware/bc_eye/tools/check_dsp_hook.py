# SCons pre-script: refuse to build on a stale lib/crown_dsp/src/dsp_params.h.
#
# dsp_params.h carries config.yaml's tuning and the filter coefficients derived from it. A
# stale one means the board is reading with thresholds the laptop no longer uses, which is
# exactly the kind of drift that produces plausible, wrong numbers.
import subprocess
import sys
from pathlib import Path

Import("env")  # noqa: F821

PROJECT = Path(env.subst("$PROJECT_DIR"))  # noqa: F821
TOOLS = PROJECT / "tools"

# The file this checks against lives in the full project repository, outside bc_eye. A copy
# of bc_eye on its own (the submission) cannot check it, so it says so and builds anyway.
SOURCES = [PROJECT.parent.parent.parent / "config.yaml",
           PROJECT.parent.parent / "crown" / "processing" / "blinks.py",
           PROJECT.parent.parent / "crown" / "cards" / "deck.json"]
missing = [p for p in SOURCES if not p.exists()]
if missing:
    print("DSP parameter check: skipped, not in this copy: " + ", ".join(p.name for p in missing))
else:
    result = subprocess.run(
        [sys.executable, str(TOOLS / "gen_dsp.py"), "--check"],
        capture_output=True, text=True,
    )
    sys.stdout.write(result.stdout)
    sys.stderr.write(result.stderr)
    if result.returncode != 0:
        env.Exit(1)  # noqa: F821
