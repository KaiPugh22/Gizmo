"""Validation: eyes-open / eyes-closed alpha test.

Closing the eyes should raise occipital-ish alpha, strongest at TP9/TP10 on a
Muse. If this does not show up, the rig is not measuring EEG properly and
nothing downstream can be trusted.
"""

from __future__ import annotations

import sys
import time
from dataclasses import dataclass, field

import numpy as np
from scipy import stats

from crown.config import Config
from crown.outputs import console
from crown.runner import Runner
from crown.types import WindowFeatures

POSTERIOR = ("TP9", "TP10")
_ERASE = "\033[K" if sys.stdout.isatty() else "   "


@dataclass
class AlphaResult:
    open_alpha: np.ndarray = field(repr=False)  # (windows, channels) relative alpha
    closed_alpha: np.ndarray = field(repr=False)
    channels: tuple[str, ...] = ()
    posterior_change_pct: float = 0.0
    posterior_change_db: float = 0.0  # absolute alpha power change, the robust measure
    p_value: float = 1.0
    per_channel_pct: dict[str, float] = field(default_factory=dict)
    passed: bool = False
    threshold_pct: float = 20.0

    def report(self) -> str:
        lines = [
            "",
            "Eyes-closed alpha test",
            "-" * 46,
            f"  windows: {self.open_alpha.shape[0]} open, {self.closed_alpha.shape[0]} closed",
            "",
        ]
        for i, channel in enumerate(self.channels):
            o = float(np.mean(self.open_alpha[:, i])) * 100
            c = float(np.mean(self.closed_alpha[:, i])) * 100
            mark = "*" if channel in POSTERIOR else " "
            lines.append(
                f" {mark}{channel:>5}  open {o:5.1f}%  closed {c:5.1f}%  "
                f"change {self.per_channel_pct[channel]:+6.1f}%"
            )
        lines += [
            "",
            f"  posterior (TP9/TP10) relative change: {self.posterior_change_pct:+.1f}%",
            f"  posterior absolute alpha change:      {self.posterior_change_db:+.2f} dB",
            f"  Welch t-test p = {self.p_value:.4g}",
            "",
            f"  {'PASS' if self.passed else 'FAIL'}: "
            + (
                f"alpha rose by more than {self.threshold_pct:.0f}% with eyes closed."
                if self.passed
                else "no clear alpha increase. Check contact, sit still, and try again "
                "in a dimmer room."
            ),
            "-" * 46,
        ]
        return "\n".join(lines)


def _alpha_matrix(windows: list[WindowFeatures], key: str = "relative") -> np.ndarray:
    clean = [w for w in windows if w.accepted]
    if not clean:
        return np.empty((0, 0))
    source = (w.relative if key == "relative" else w.absolute for w in clean)
    return np.array([s["alpha"] for s in source])


def run_alpha_test(
    runner: Runner,
    cfg: Config,
    cycles: int = 3,
    block_seconds: float = 10.0,
    settle_seconds: float = 2.0,
    threshold_pct: float = 20.0,
    quiet: bool = False,
) -> AlphaResult:
    """Alternate eyes open / eyes closed and compare relative alpha."""
    collected: dict[str, list[WindowFeatures]] = {"open": [], "closed": []}
    channels = runner.source.eeg_channels

    def block(label: str, prompt: str) -> None:
        if not quiet:
            print(f"\n  {prompt}")
        runner.source.set_condition(label)  # no-op for a real headset
        started = time.time()
        bucket: list[WindowFeatures] = []

        def on_output(out) -> None:
            elapsed = time.time() - started
            for window in out.windows:
                # Skip the first couple of seconds so the transition is not counted.
                if elapsed >= settle_seconds:
                    bucket.append(window)
                if not quiet:
                    print(
                        "\r" + console.status(window, cfg.quality, f"  {elapsed:4.1f}s  ") + _ERASE,
                        end="",
                        flush=True,
                    )
            if runner.osc is not None:
                runner.osc.phase(f"alpha-{label}", max(0.0, block_seconds - elapsed))

        runner.run(on_output, seconds=block_seconds)
        if not quiet:
            print()
        collected[label].extend(bucket)

    for cycle in range(cycles):
        if not quiet:
            print(f"\nCycle {cycle + 1} of {cycles}")
        block("open", "EYES OPEN - look at one spot, stay still.")
        block("closed", "EYES CLOSED - keep still, breathe normally.")

    open_m = _alpha_matrix(collected["open"])
    closed_m = _alpha_matrix(collected["closed"])
    open_abs = _alpha_matrix(collected["open"], "absolute")
    closed_abs = _alpha_matrix(collected["closed"], "absolute")
    if open_m.size == 0 or closed_m.size == 0:
        raise RuntimeError("not enough clean windows - check contact quality and hold still")

    per_channel: dict[str, float] = {}
    for i, channel in enumerate(channels):
        o = float(np.mean(open_m[:, i]))
        c = float(np.mean(closed_m[:, i]))
        per_channel[channel] = (c - o) / o * 100 if o > 0 else 0.0

    posterior_idx = [i for i, c in enumerate(channels) if c in POSTERIOR] or list(range(len(channels)))
    o_post = open_m[:, posterior_idx].mean(axis=1)
    c_post = closed_m[:, posterior_idx].mean(axis=1)
    change = (c_post.mean() - o_post.mean()) / o_post.mean() * 100 if o_post.mean() > 0 else 0.0
    p = float(stats.ttest_ind(c_post, o_post, equal_var=False).pvalue)

    change_db = 0.0
    if open_abs.size and closed_abs.size:
        o_db = float(np.mean(open_abs[:, posterior_idx]))
        c_db = float(np.mean(closed_abs[:, posterior_idx]))
        if o_db > 0 and c_db > 0:
            change_db = 10.0 * np.log10(c_db / o_db)

    return AlphaResult(
        open_alpha=open_m,
        closed_alpha=closed_m,
        channels=channels,
        posterior_change_pct=float(change),
        posterior_change_db=float(change_db),
        p_value=p,
        per_channel_pct=per_channel,
        passed=bool(change >= threshold_pct and p < 0.05),
        threshold_pct=threshold_pct,
    )
