"""Electrooculography: lid movement and eye position from the frontal channels.

The eye is an electrical dipole - the cornea sits positive relative to the
retina - so moving it shifts a potential field across the face. On a Muse the
two kinds of movement separate by symmetry:

    VERT  = (AF7 + AF8) / 2     lids and vertical gaze: both sides move together
    HORIZ = (AF8 - AF7) / 2     left/right: the sides move in OPPOSITE directions

HORIZ is REFERENCE-FREE by construction. Every Muse channel is V(site)-V(Fpz),
so the Fpz term cancels in the difference. That is why - unlike VERT, and unlike
blinks.py - the temporal common mode must NOT be subtracted from it; measured,
doing so raises the HORIZ noise floor by 74-144%.

Design decisions here are measurements, not preferences:
  * No high-pass. DC is removed with an 8 s running MEDIAN, which a blink cannot
    drag. A 4.4x sensitivity gain over a 0.3 Hz filter, and numerically safer.
  * Average 0.75 s; never edge-detect. An edge detector is destroyed by a blink
    whose two lids are not simultaneous - measured at 10.3 phantom glances/min
    with a 50 ms lid lag, which blinks.py correctly still treats as one blink.
  * Sign and symmetry, not amplitude. The amplitude readback is biased (40.6 uV
    returned for a 30 uV injection, 74.8 for 90), so only the sign is usable.
    The output is therefore DISCRETE: left, centre, right, or abstain.
  * A contact gate, because no algorithm fixes a dead electrode. On a real
    recording labelled "good contact", 95.5% of HORIZ was explained by AF8
    alone - a mirror of VERT measuring nothing, passing every symmetry test.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

import numpy as np
from scipy import signal

EOG_LOWPASS_HZ = 12.0
AVERAGE_S = 0.75  # 6-37x longer than any plausible lid lag
MEDIAN_S = 8.0  # running-median DC removal
CONTACT_S = 20.0  # the contact statistics need a long window to be stable:
# measured over 4.5 s they are noisy enough to pass a recording where one
# electrode explains 95% of HORIZ, which is exactly the case they exist to catch.


@dataclass
class GazeEstimate:
    """A discrete direction, or an explicit refusal to guess."""

    x: int  # -1 left, 0 centre, +1 right
    y: int  # -1 down, 0 centre, +1 up
    known: bool  # False = cannot tell; the GUI must render this distinctly
    horiz_uv: float
    vert_uv: float
    blinking: bool = False
    contact_ok: bool = True
    calibrated: bool = False
    reason: str = ""  # why it abstained

    @property
    def direction(self) -> str:
        if self.blinking:
            return "blink"
        if not self.known:
            return "unknown"
        parts = []
        if self.y > 0:
            parts.append("up")
        elif self.y < 0:
            parts.append("down")
        if self.x > 0:
            parts.append("right")
        elif self.x < 0:
            parts.append("left")
        return "-".join(parts) if parts else "centre"


@dataclass
class EogConfig:
    """Thresholds. The amplitude ones are placeholders until calibration runs."""

    threshold_uv: float = 40.0  # sustained HORIZ for a call; measured range 36-45
    vert_threshold_uv: float = 90.0
    min_symmetry: float = 0.30  # the mirror of blinks.py's test
    min_balance: float = 0.45  # min(rms7,rms8)/max(...): is HORIZ a real difference?
    max_solo_r2: float = 0.80  # can one channel alone explain HORIZ?
    blink_freeze_s: float = 0.40
    horiz_sign: float = 1.0  # flipped by calibration if the wearer's polarity differs
    require_calibration: bool = True  # never claim a direction uncalibrated


class EogTracker:
    """Streaming, discrete eye-direction estimate with an explicit abstain."""

    def __init__(
        self,
        channels: tuple[str, ...],
        sample_rate: float,
        cfg: EogConfig | None = None,
    ) -> None:
        self.cfg = cfg or EogConfig()
        self.fs = sample_rate
        try:
            self.i_left = channels.index("AF7")
            self.i_right = channels.index("AF8")
        except ValueError as err:
            raise ValueError(
                f"EOG needs AF7 and AF8; this source has {', '.join(channels)}"
            ) from err
        self.i_temporal = [i for i, c in enumerate(channels) if c in ("TP9", "TP10")]

        nyq = sample_rate / 2
        self._sos = signal.butter(
            2, min(EOG_LOWPASS_HZ, nyq * 0.95) / nyq, btype="lowpass", output="sos"
        )
        self._zi: np.ndarray | None = None
        self._avg_n = int(AVERAGE_S * sample_rate)
        self._med_n = int(MEDIAN_S * sample_rate)
        self._h = deque(maxlen=self._med_n)
        self._v = deque(maxlen=self._med_n)
        self._contact_n = int(CONTACT_S * sample_rate)
        self._l = deque(maxlen=self._contact_n)
        self._r = deque(maxlen=self._contact_n)
        self._blink_until = 0.0
        self._last_t = 0.0
        self.calibrated = not self.cfg.require_calibration

    # -- feeding ------------------------------------------------------------
    def push(self, data: np.ndarray, timestamps: np.ndarray) -> GazeEstimate | None:
        if data.shape[1] == 0:
            return None
        temporal = (
            data[self.i_temporal].mean(axis=0) if self.i_temporal else np.zeros(data.shape[1])
        )
        block = np.vstack([data[self.i_left], data[self.i_right], temporal])
        if self._zi is None:
            self._zi = signal.sosfilt_zi(self._sos)[:, None, :] * block[:, 0][None, :, None]
        filt, self._zi = signal.sosfilt(self._sos, block, axis=1, zi=self._zi)
        left, right, common = filt[0], filt[1], filt[2]

        # VERT needs the common mode removed (a reference shift fakes vertical gaze).
        # HORIZ must NOT have it removed - the reference already cancels in the
        # difference, and subtracting it only adds the temporal channels' noise.
        self._h.extend((right - left) / 2.0 * self.cfg.horiz_sign)
        self._v.extend((left + right) / 2.0 - common)
        self._l.extend(left)
        self._r.extend(right)
        self._last_t = float(timestamps[-1])
        if len(self._h) < self._avg_n * 2:
            return None

        h_arr = np.fromiter(self._h, float)
        v_arr = np.fromiter(self._v, float)
        # Running median, not a mean or an EMA: a blink cannot drag a median.
        h = float(np.mean(h_arr[-self._avg_n :]) - np.median(h_arr))
        v = float(np.mean(v_arr[-self._avg_n :]) - np.median(v_arr))

        contact_ok, contact_note = self._contact(h_arr)
        blinking = self._last_t < self._blink_until

        x = y = 0
        known = False
        reason = ""
        if blinking:
            reason = "blinking"
        elif not contact_ok:
            reason = contact_note
        elif self.cfg.require_calibration and not self.calibrated:
            reason = "not calibrated - run crown eye --calibrate"
        else:
            sym, sign_ok = self._symmetry()
            if abs(h) >= self.cfg.threshold_uv and sign_ok and sym >= self.cfg.min_symmetry:
                x = 1 if h > 0 else -1
                known = True
            elif abs(v) >= self.cfg.vert_threshold_uv:
                y = 1 if v > 0 else -1
                known = True
            elif abs(h) < self.cfg.threshold_uv * 0.5 and abs(v) < self.cfg.vert_threshold_uv * 0.5:
                known = True  # confidently centred
            else:
                reason = "below threshold"

        return GazeEstimate(
            x=x, y=y, known=known, horiz_uv=h, vert_uv=v, blinking=blinking,
            contact_ok=contact_ok, calibrated=self.calibrated, reason=reason,
        )

    # -- gates --------------------------------------------------------------
    def _contact(self, h_arr: np.ndarray) -> tuple[bool, str]:
        """Is HORIZ a genuine difference, or one electrode talking to itself?"""
        n = min(len(self._l), self._contact_n)
        if n < int(self.fs * 5):
            return False, "measuring contact"
        l = np.fromiter(self._l, float)[-n:]
        r = np.fromiter(self._r, float)[-n:]
        rms_l, rms_r = float(np.std(l)), float(np.std(r))
        balance = min(rms_l, rms_r) / max(rms_l, rms_r, 1e-9)
        var_h = float(np.var(h_arr[-n:])) or 1e-9
        solo = max(1 - np.var(l / 2) / var_h, 1 - np.var(r / 2) / var_h)
        if balance < self.cfg.min_balance:
            return False, f"one frontal channel dominates (balance {balance:.2f})"
        if solo > self.cfg.max_solo_r2:
            return False, f"one channel explains HORIZ (R2 {solo:.2f})"
        return True, ""

    def _symmetry(self) -> tuple[float, bool]:
        """Sign and symmetry over the averaging window - the mirror of blinks.py."""
        n = self._avg_n
        l = np.fromiter(self._l, float)[-n:]
        r = np.fromiter(self._r, float)[-n:]
        d_l = float(np.mean(l) - np.median(np.fromiter(self._l, float)))
        d_r = float(np.mean(r) - np.median(np.fromiter(self._r, float)))
        sym = min(abs(d_l), abs(d_r)) / max(abs(d_l), abs(d_r), 1e-9)
        return sym, np.sign(d_l) != np.sign(d_r)

    def note_blink(self, t: float, duration: float) -> None:
        self._blink_until = max(self._blink_until, t + duration + self.cfg.blink_freeze_s)

    def set_calibration(self, threshold_uv: float, sign: float) -> None:
        self.cfg.threshold_uv = threshold_uv
        self.cfg.horiz_sign = sign
        self.calibrated = True
