"""Terminal output: live quality bars, band powers, events and the card."""

from __future__ import annotations

import math
import re
import shutil
import sys

from crown.cards.mapping import Reading
from crown.config import QualityConfig
from crown.processing.quality import quality_label
from crown.state.features import CARD_BANDS, StateFeatures
from crown.types import ChannelQuality, Event, WindowFeatures

_ANSI = re.compile(r"\033\[[0-9;]*m")
_BARS = " ▁▂▃▄▅▆▇█"
_DEAD = "\u00d7"  # a railed channel: never render it as blank, a blank reads as a gap
_COLOURS = {"GOOD": "\033[32m", "FAIR": "\033[33m", "POOR": "\033[31m", "OFF": "\033[31m"}
_RESET = "\033[0m"


def _colour(text: str, label: str) -> str:
    if not sys.stdout.isatty():
        return text
    return f"{_COLOURS.get(label, '')}{text}{_RESET}"


def bar(value: float, lo: float = 0.0, hi: float = 1.0, width: int = 10) -> str:
    if not math.isfinite(value):
        return _DEAD * width
    frac = 0.0 if hi <= lo else (value - lo) / (hi - lo)
    frac = min(max(frac, 0.0), 1.0)
    cells = frac * width
    full = int(cells)
    rest = int((cells - full) * (len(_BARS) - 1))
    # Only add a partial block when there is one; _BARS[0] is a space, which would
    # otherwise punch a hole in the middle of the bar.
    head = _BARS[rest] if (full < width and rest > 0) else ""
    return ("█" * full + head)[:width].ljust(width, "·")


_BAND_GLYPH = {"delta": "\u03b4", "theta": "\u03b8", "alpha": "\u03b1", "beta": "\u03b2", "gamma": "\u03b3"}


def meter(score: float) -> str:
    """One character standing in for a 0-1 bar.

    Never blank. The lowest live score still gets a visible glyph, because a space
    here is indistinguishable from the space that separates the fields.
    """
    if not math.isfinite(score):
        return _DEAD
    frac = min(max(score, 0.0), 1.0)
    return _BARS[1 + int(frac * (len(_BARS) - 2))]


def quality_fields(quality: tuple[ChannelQuality, ...], cfg: QualityConfig) -> list[str]:
    """One atomic, equal-width field per channel, so columns line up (TP9 vs TP10)."""
    pad = max((len(q.channel) for q in quality), default=0)
    fields = []
    for q in quality:
        label = quality_label(q.score, cfg, q.railed)
        glyph = _DEAD if q.railed else meter(q.score)
        fields.append(_colour(f"{q.channel}{glyph}{label[0]}".ljust(pad + 2), label))
    return fields


def quality_line(quality: tuple[ChannelQuality, ...], cfg: QualityConfig) -> str:
    return " ".join(quality_fields(quality, cfg))


def band_fields(window: WindowFeatures) -> list[str]:
    return [
        f"{_BAND_GLYPH.get(band, band[:2])}{window.mean_relative(band) * 100:5.1f}"
        for band in window.relative
    ]


def band_line(window: WindowFeatures) -> str:
    return " ".join(band_fields(window))


def event_line(event: Event) -> str:
    extra = f" {event.duration * 1000:.0f} ms" if event.duration else ""
    where = f" {event.channel}" if event.channel else ""
    return f"[event] {event.kind}{where} x{event.magnitude:.1f}{extra}"


def _clip_fields(fields: list[str], width: int, prefix: str = "") -> str:
    """Join with spaces, dropping whole trailing fields that do not fit.

    Clipping a flat string splits a field mid-token and can cut an ANSI escape in
    half; dropping whole fields cannot.
    """
    plain = [_ANSI.sub("", f) for f in fields]
    total = len(prefix) + sum(len(p) for p in plain) + max(len(plain) - 1, 0)
    if total <= width:
        return prefix + " ".join(fields)
    kept: list[str] = []
    used = len(prefix)
    for field, text in zip(fields, plain):
        need = len(text) + (1 if kept else 0)
        if used + need + 1 > width:  # +1 reserves the ellipsis
            break
        kept.append(field)
        used += need
    if not kept:
        head = (prefix + (plain[0] if plain else ""))[: max(width - 1, 0)]
        return head + "\u2026"
    return prefix + " ".join(kept) + "\u2026"


def status(window: WindowFeatures, cfg: QualityConfig, prefix: str = "") -> str:
    """One compact line, clipped to the terminal so fields never split."""
    fields = quality_fields(window.quality, cfg)
    fields.append("|")
    fields.extend(band_fields(window))
    fields.append("%")
    if not window.accepted:
        fields.append(_colour(f"x {window.reject_reason}", "POOR"))
    width = shutil.get_terminal_size((120, 24)).columns - 1
    return _clip_fields(fields, max(width, 1), prefix)


def print_state(features: StateFeatures) -> None:
    print("\nBrain state, relative to your own baseline:")
    print(f"  {'band':<9} {'share':>8} {'power':>8}   z")
    for band in CARD_BANDS:
        if band not in features.relative_change_db:
            continue
        rel = features.relative_change_db[band]
        print(
            f"  {band:<9} {rel:+7.2f}dB {features.change_db[band]:+7.2f}dB "
            f"  {features.z[band]:+5.2f}   {bar(rel, -8, 8, 16)}"
        )
    if "gamma" in features.relative_change_db:
        print(
            f"  {'gamma':<9} {features.relative_change_db['gamma']:+7.2f}dB "
            f"{features.change_db['gamma']:+7.2f}dB   (muscle noise; not used)"
        )
    print("  'share' is the band's slice of 4-40 Hz and is what picks the suit.")
    print("  (delta sits outside that slice - it is drift-dominated on dry electrodes)")
    print(
        f"  stability {features.stability:.2f}   "
        f"movement {features.movement_g:.3f} g ({features.movement_change_g:+.3f} vs baseline)",
        end="",
    )
    if features.heart_rate_bpm:
        print(f"   heart rate {features.heart_rate_bpm:.0f} bpm", end="")
    print(f"\n  {features.quality_note}")


def print_card(reading: Reading) -> None:
    card = reading.card
    print("\n" + "=" * 60)
    print(f"  {card.display.upper()}")
    print("=" * 60)
    print(f"  {reading.explanation}")
    print(f"  {reading.features.summary_line()}")
    print(f"  margin {reading.margin_db:+.2f} dB over the next suit, "
          f"draw chance {reading.draw_probability:.2f}")
    print(f"  seed {reading.seed}")
    print("=" * 60)
