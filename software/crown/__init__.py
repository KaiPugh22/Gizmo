"""Tarot Crown: EEG acquisition, brain-state features and card selection."""

__version__ = "0.1.0"

DISCLAIMER = (
    "The crown measures electrical activity at the scalp and maps it to a card. "
    "It reports states like calm, busy or drowsy. It does not read thoughts."
)

# macOS may evict project and venv files to iCloud; reading them then stalls for minutes.
# This notices (a stat call is instant) and fetches them in parallel instead.
from crown._evicted import heal as _heal_evicted_files

_heal_evicted_files()
