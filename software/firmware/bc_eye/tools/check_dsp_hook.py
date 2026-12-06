# SCons pre-script: refuse to build on a stale lib/crown_dsp/src/dsp_params.h.
#
# dsp_params.h carries config.yaml's tuning and the filter coefficients derived from it. A
# stale one means the board is reading with thresholds the laptop no longer uses, which is
# exactly the kind of drift that produces plausible, wrong numbers.
import subprocess
import sys
from pathlib import Path

Import("env")  # noqa: F821

TOOLS = Path(env.subst("$PROJECT_DIR")) / "tools"  # noqa: F821
result = subprocess.run(
    [sys.executable, str(TOOLS / "gen_dsp.py"), "--check"],
    capture_output=True, text=True,
)
sys.stdout.write(result.stdout)
sys.stderr.write(result.stderr)
if result.returncode != 0:
    env.Exit(1)  # noqa: F821
