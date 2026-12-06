# SCons pre-script: refuse to build on a stale deck header.
#
# software/crown/cards/deck.json is the deck of record - the order of the suits, the names, and
# what each card is drawn as. lib/crown_dsp/src/dsp_deck_tables.h and src/deck_map.h are
# generated from it. A stale one means the board names a card from one deck and draws it
# from another, which is the failure that looks like working firmware.
import subprocess
import sys
from pathlib import Path

Import("env")  # noqa: F821

TOOLS = Path(env.subst("$PROJECT_DIR")) / "tools"  # noqa: F821
result = subprocess.run(
    [sys.executable, str(TOOLS / "gen_deck.py"), "--check"],
    capture_output=True, text=True,
)
sys.stdout.write(result.stdout)
sys.stderr.write(result.stderr)
if result.returncode != 0:
    env.Exit(1)  # noqa: F821
