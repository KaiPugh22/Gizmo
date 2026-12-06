"""The reading session: quality check, baseline, reading, seal, card."""

from __future__ import annotations

import sys
import time
from collections import deque
from dataclasses import dataclass

import numpy as np

from crown import DISCLAIMER
from crown.cards.mapping import Reading, choose_card
from crown.config import Config
from crown.outputs import console
from crown.processing.quality import quality_label
from crown.runner import Runner
from crown.state.baseline import BaselineCollector, BaselineStats
from crown.state.features import StateFeatures, summarise
from crown.types import Event, WindowFeatures

# A held "long blink" was dropped on 2026-10-23: on the Muse a held closure is invisible except
# for the re-opening, so it never registered as long (0 of 5). A double blink replaces it.
# The jaw clench is off until it is validated: no real clench has been recorded on the Muse, and
# the clench events in the recordings were head movement or steps at the Fpz reference (2 in a
# 2-minute eyes-closed test). See MUSE_TEST.md; software/utilities/cue_clench.py records the data to fix it.
SEAL_EVENTS = {"double_blink"}


def _reject_summary(windows: list[WindowFeatures]) -> str:
    """Say what actually went wrong, so the wearer knows what to change."""
    if not windows:
        return "      No windows at all - the stream stopped."
    reasons: dict[str, int] = {}
    for w in windows:
        if not w.accepted:
            key = (w.reject_reason or "unknown").split()[0]
            reasons[key] = reasons.get(key, 0) + 1
    worst = np.max([w.peak_to_peak for w in windows], axis=0)
    channels = windows[0].channels
    detail = ", ".join(f"{c} {v:.0f}" for c, v in zip(channels, worst))
    top = ", ".join(f"{k} x{n}" for k, n in sorted(reasons.items(), key=lambda kv: -kv[1])[:3])
    return (
        f"      {len(windows)} windows seen, all rejected ({top}).\n"
        f"      Worst peak-to-peak per channel (uV): {detail}\n"
        "      Large peak-to-peak with high delta means the electrodes are drifting:\n"
        "      re-wet the pads, press the centre of the forehead band down, clear hair\n"
        "      from behind the ears, and let it settle for 30-60s before starting."
    )

# Erase to end of line: does the job the trailing spaces were doing, at zero width.
_ERASE = "\033[K" if sys.stdout.isatty() else "   "


@dataclass
class SessionResult:
    baseline: BaselineStats
    features: StateFeatures
    reading: Reading
    sealed_by: str


class Session:
    """Drives the five phases and prints what is happening at each one."""

    def __init__(self, runner: Runner, cfg: Config, quiet: bool = False) -> None:
        self.runner = runner
        self.cfg = cfg
        self.quiet = quiet
        self._last_print = 0.0

    # -- helpers -----------------------------------------------------------
    def _say(self, text: str) -> None:
        if not self.quiet:
            print(text, flush=True)

    def _phase(self, name: str, remaining: float) -> None:
        if self.runner.osc is not None:
            self.runner.osc.phase(name, remaining)

    def _live(self, window: WindowFeatures, prefix: str) -> None:
        now = time.time()
        if self.quiet or now - self._last_print < 0.5:
            return
        self._last_print = now
        # status() already clipped to the terminal width. Padding past that makes the
        # line wrap, and then the next \r lands on the wrapped row and leaves the old
        # one stranded on screen - which reads as the pipeline stalling when it has not.
        print("\r" + console.status(window, self.cfg.quality, prefix) + _ERASE, end="", flush=True)

    # -- phase 1: contact --------------------------------------------------
    def wait_for_quality(self) -> None:
        cfg = self.cfg.session
        self._say("\n[1/5] Contact check - adjust the headset until every channel reads GOOD.")
        started = time.time()
        # (timestamp, usable) for the last `quality_settle_s` of windows.
        recent: deque[tuple[float, bool]] = deque()
        share = 0.0

        def on_output(out) -> None:
            nonlocal share
            now = time.time()
            for window in out.windows:
                # The gate must predict what the baseline needs: windows the baseline
                # would actually accept, not merely channels with a good label. A
                # drifting headset scores GOOD and then fails every baseline window.
                usable = window.accepted and all(
                    quality_label(q.score, self.cfg.quality, q.railed) in {"GOOD", "FAIR"}
                    for q in window.quality
                )
                recent.append((window.t_end, usable))
                self._live(window, f"      clean {share:4.0%}  ")
            while recent and recent[-1][0] - recent[0][0] > cfg.quality_settle_s:
                recent.popleft()
            share = (sum(1 for _, ok in recent if ok) / len(recent)) if recent else 0.0
            self._phase("quality", max(0.0, cfg.quality_timeout_s - (now - started)))

        def settled() -> bool:
            if not recent or recent[-1][0] - recent[0][0] < cfg.quality_settle_s * 0.9:
                return False
            return share >= cfg.min_accepted_share

        self.runner.run(on_output, seconds=cfg.quality_timeout_s, until=settled)
        print()
        if not settled():
            raise RuntimeError(
                f"contact never settled - only {share:.0%} of windows were clean, "
                f"{cfg.min_accepted_share:.0%} needed.\n"
                "      Re-wet the sensors, press the centre of the forehead band down,\n"
                "      clear hair from behind the ears, and let it settle before retrying."
            )
        self._say(f"      Contact is good ({share:.0%} of windows clean).")

    # -- phase 2: baseline -------------------------------------------------
    def baseline(self) -> BaselineStats:
        cfg = self.cfg.baseline
        self._say(f"\n[2/5] Baseline - {cfg.seconds:.0f}s, eyes open, still, looking at one spot.")
        collector = BaselineCollector(min_windows=cfg.min_accepted_windows)
        started = time.time()
        seen: list[WindowFeatures] = []

        def on_output(out) -> None:
            for window in out.windows:
                seen.append(window)
                collector.add(window)
                remaining = cfg.seconds - (time.time() - started)
                self._live(window, f"      {max(remaining, 0):4.1f}s left  ")
            self._phase("baseline", max(0.0, cfg.seconds - (time.time() - started)))

        self.runner.run(on_output, seconds=cfg.seconds)
        print()
        try:
            stats = collector.finalize()
        except RuntimeError as err:
            raise RuntimeError(f"{err}\n{_reject_summary(seen)}") from err
        self._say(f"      Baseline captured from {stats.n_windows} clean windows.")
        return stats

    # -- phases 3 and 4: reading and seal ----------------------------------
    def reading(self, baseline: BaselineStats) -> tuple[list[WindowFeatures], list[Event], str, float]:
        cfg = self.cfg.session
        self._say(
            f"\n[3/5] Reading - eyes closed, still, for up to {cfg.reading_seconds:.0f}s.\n"
            f"      After {cfg.min_reading_seconds:.0f}s you can seal it early: open your eyes and double-blink."
        )
        windows: list[WindowFeatures] = []
        events: list[Event] = []
        started = time.time()
        sealed_by = ""

        def on_output(out) -> None:
            nonlocal sealed_by
            windows.extend(out.windows)
            events.extend(out.events)
            elapsed = time.time() - started
            for event in out.events:
                if event.kind in SEAL_EVENTS and not sealed_by:
                    if elapsed >= cfg.min_reading_seconds:
                        sealed_by = event.kind
                    else:  # say so, rather than ignore it: the wearer opened their eyes for this
                        self._say(f"\n      ({event.kind.replace('_', ' ')} seen at {elapsed:.0f}s - too early, "
                                  f"sealing opens at {cfg.min_reading_seconds:.0f}s; close your eyes)")
            for window in out.windows:
                self._live(window, f"      {elapsed:4.1f}s  ")
            self._phase("reading", max(0.0, cfg.reading_seconds - elapsed))

        self.runner.run(
            on_output, seconds=cfg.reading_seconds, until=lambda: bool(sealed_by)
        )
        print()
        if not sealed_by:
            self._say(f"\n[4/5] Seal - open your eyes and double-blink to close the reading "
                      f"({cfg.seal_timeout_s:.0f}s).")
            seal_started = time.time()

            def wait_for_seal(out) -> None:
                nonlocal sealed_by
                events.extend(out.events)
                for event in out.events:
                    if event.kind in SEAL_EVENTS and not sealed_by:
                        sealed_by = event.kind
                self._phase("seal", max(0.0, cfg.seal_timeout_s - (time.time() - seal_started)))

            self.runner.run(wait_for_seal, seconds=cfg.seal_timeout_s, until=lambda: bool(sealed_by))
            if not sealed_by:
                sealed_by = "timeout"
        self._say(f"      Sealed by {sealed_by}.")
        return windows, events, sealed_by, started

    # -- the whole flow ----------------------------------------------------
    def run(self) -> SessionResult:
        self._say(f"\n{DISCLAIMER}")
        self.wait_for_quality()
        t_baseline = time.time()
        stats = self.baseline()
        baseline_motion = self.runner.pipeline.motion(since=t_baseline) if self.runner.pipeline else None
        baseline_hr = baseline_motion.heart_rate_bpm if baseline_motion else None
        baseline_movement = baseline_motion.movement_g if baseline_motion else 0.0
        windows, events, sealed_by, t_reading = self.reading(stats)

        self._say("\n[5/5] Reading the state.")
        assert self.runner.pipeline is not None
        motion = self.runner.pipeline.motion(since=t_reading)
        features = summarise(
            windows,
            stats,
            self.cfg.cards,
            motion,
            events=events,
            baseline_hr=baseline_hr,
            baseline_movement_g=baseline_movement,
        )
        reading = choose_card(features, self.cfg.cards)

        if not self.quiet:
            console.print_state(features)
            console.print_card(reading)
        if self.runner.osc is not None:
            self.runner.osc.state(features)
            self.runner.osc.card(reading)
        if self.runner.recorder is not None:
            try:
                self.runner.recorder.write_meta(
                    {
                        "source": self.runner.source.name,
                        "channels": list(self.runner.source.eeg_channels),
                        "sample_rate": self.runner.source.eeg_sample_rate,
                        "baseline": stats.to_dict(),
                        "features": features.to_dict(),
                        "reading": reading.to_dict(),
                        "sealed_by": sealed_by,
                    }
                )
            except OSError as err:  # a disk problem must not lose a finished reading
                self._say(f"      (could not write session.json: {err})")
        return SessionResult(stats, features, reading, sealed_by)
