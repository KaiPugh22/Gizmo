"""An animated eye driven by the wearer's own eye muscles.

Blinks come from crown.processing.blinks: forehead minus ear on each side, and the
two sides must agree, so all four sensors need contact and one noisy electrode
cannot fake a blink. The lid closes as far as the blink is large against this
wearer's normal blinks, starting about 0.55-0.6 s after the blink (up to ~0.8 s),
the time the detector waits so each blink is judged once. Sideways eye movements
come from crown.processing.glance (~0.15 s after the movement): the iris flicks that
way and drifts back. The Muse cannot show where the eyes rest (its headset removes
held levels; MUSE_TEST.md 2026-10-24), so the eye never claims to. The old
held-gaze tracker (crown.processing.eog, --gaze) is kept for the custom board.

The honesty rule the rest of this project follows applies to the drawing too:
when the gaze estimate has no confidence the eye shows a hollow ring, not a
centred pupil, and the status line says so, rather than wandering convincingly
and meaning nothing.
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass

from crown.outputs.plot import _ensure_qt_plugin_path

_HINT = (
    "the eye GUI needs the Qt extras:  uv pip install -e '.[plot]'\n"
    "If they are installed and Qt will not start, see the note in software/crown/outputs/plot.py"
)


@dataclass
class EyeState:
    """Gaze is DISCRETE: -1/0/+1 per axis, plus `known`.

    `known=False` is rendered as a visually distinct third state, not as a
    centred eye. A centred eye is a positive claim - on a real recording where
    one electrode explained 95% of the horizontal channel, that claim would have
    been false 100% of the time.

    `gaze_tracked=False` (what run_eye uses unless --gaze) draws an ordinary eye: no
    claim about where the wearer is looking is made, and the status line says so. Its
    iris moves only by `glance_x` - a flick towards a glance, which then drifts back.
    """

    gaze_x: int = 0
    gaze_y: int = 0
    known: bool = False
    gaze_tracked: bool = True
    glance_x: float = 0.0  # -1 (wearer's left) .. +1 (right), from glances only
    lid: float = 0.0  # 0 open, 1 shut
    status: str = "waiting for signal"
    detail: str = ""
    contact_ok: bool = False


class BlinkDepth:
    """How far the lid closes for a blink: its size against this wearer's full blinks.

    The reference is the 2nd-largest blink of the last `memory_s` (10 min), so a stretch of
    small events cannot drag it down (eye movements under closed lids were 41-127 uV against
    200-420 uV blinks on 2026-10-23/24) and one outlier cannot inflate it. Anything from
    `knee` of the reference up closes the lid fully - ordinary blinks scatter by 20-25%,
    and scaling them linearly left 61% of clear blinks visibly short of closing. Below the
    knee the lid closes in proportion. Until 3 blinks are known, a `prior` stands in.
    """

    def __init__(self, memory_s: float = 600.0, min_depth: float = 0.12, knee: float = 0.75,
                 prior_uv: float = 200.0) -> None:
        self.memory_s, self.min_depth, self.knee, self.prior_uv = memory_s, min_depth, knee, prior_uv
        self._seen: list[tuple[float, float]] = []

    def __call__(self, t: float, amplitude_uv: float) -> float:
        self._seen = [(s, a) for s, a in self._seen if s >= t - self.memory_s] + [(t, amplitude_uv)]
        reference = sorted(a for _, a in self._seen)[-2] if len(self._seen) >= 3 else self.prior_uv
        ratio = amplitude_uv / max(reference, 1e-6)
        return 1.0 if ratio >= self.knee else max(self.min_depth, ratio / self.knee)


class GlanceMotion:
    """Where the iris is, from the glances: a flick to the side, a hold, a drift back.

    A glance is a movement, not a position, so the eye never claims to know where the
    wearer is looking: it always settles back at centre. A glance opposite to the last
    outbound one within LOOK_BACK_S is the look back - the iris returns to centre rather
    than crossing to the other side. (Judged by time, not by where the iris is drawn: people
    hold a look 2.5-3.5 s and the iris is home after ~2 s, so a position rule fired 1 time in
    28.) Returns what it showed: 'left', 'right' or 'back'.
    """

    FLICK_S, HOLD_S, RETURN_S, LOOK_BACK_S = 0.08, 0.8, 1.2, 3.5

    def __init__(self) -> None:
        self._start = -1e9
        self._from = 0.0
        self._to = 0.0
        self._out_dir = 0
        self._out_at = -1e9

    def glance(self, now: float, direction: int) -> str:
        here = self.x(now)
        back = direction == -self._out_dir and now - self._out_at <= self.LOOK_BACK_S
        self._start, self._from = now, here
        if back:
            self._to, self._out_dir = 0.0, 0
            return "back"
        self._to, self._out_dir, self._out_at = 0.8 * direction, direction, now
        return "right" if direction > 0 else "left"

    def x(self, now: float) -> float:
        dt = now - self._start
        if dt < self.FLICK_S:
            return self._from + (self._to - self._from) * dt / self.FLICK_S
        if self._to == 0.0 or dt < self.FLICK_S + self.HOLD_S:
            return self._to
        back = (dt - self.FLICK_S - self.HOLD_S) / self.RETURN_S
        if back >= 1.0:
            return 0.0
        return self._to * (1.0 - back * back * (3 - 2 * back))  # smoothstep back to centre

    def active(self, now: float) -> bool:
        return now - self._start < self.FLICK_S + self.HOLD_S


def build_eye(parent_state: EyeState):
    """Create the widget class lazily, so importing this module needs no Qt."""
    _ensure_qt_plugin_path()
    try:
        from PyQt6.QtCore import QPointF, QRectF, Qt
        from PyQt6.QtGui import (QBrush, QColor, QFont, QPainter, QPainterPath, QPen,
                                 QRadialGradient)
        from PyQt6.QtWidgets import QWidget
    except ImportError as err:  # pragma: no cover
        raise SystemExit(f"{_HINT}\n({err})") from err

    class EyeWidget(QWidget):
        BG = QColor("#0d0a14")
        SCLERA = QColor("#efe7da")
        SCLERA_SHADOW = QColor("#cbbfae")
        IRIS_OUTER = QColor("#8a5a1f")
        IRIS_INNER = QColor("#e8a63c")
        PUPIL = QColor("#120d08")
        LID = QColor("#1b1324")
        LASH = QColor("#2a1d38")
        TEXT = QColor("#8d82a3")
        UNKNOWN = QColor("#5a5270")
        DIM = QColor("#4b4360")

        def __init__(self, state: EyeState) -> None:
            super().__init__()
            self.state = state
            self.setWindowTitle("Tarot Crown - third eye")
            self.setMinimumSize(640, 440)
            self.setStyleSheet("background:#0d0a14;")

        # -- geometry ------------------------------------------------------
        def _eye_rect(self) -> QRectF:
            w, h = self.width(), self.height() - 70
            side = min(w * 0.72, h * 0.95)
            return QRectF((w - side) / 2, (h - side * 0.62) / 2 + 10, side, side * 0.62)

        def _lens_path(self, rect: QRectF) -> QPainterPath:
            """An almond: two quadratic curves meeting at the corners."""
            path = QPainterPath()
            left = QPointF(rect.left(), rect.center().y())
            right = QPointF(rect.right(), rect.center().y())
            path.moveTo(left)
            path.quadTo(QPointF(rect.center().x(), rect.top()), right)
            path.quadTo(QPointF(rect.center().x(), rect.bottom()), left)
            path.closeSubpath()
            return path

        # -- painting ------------------------------------------------------
        def paintEvent(self, _event) -> None:  # noqa: N802
            s = self.state
            p = QPainter(self)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.fillRect(self.rect(), self.BG)

            rect = self._eye_rect()
            lens = self._lens_path(rect)
            p.save()
            p.setClipPath(lens)

            # sclera, with a little shading so it reads as a sphere
            grad = QRadialGradient(rect.center(), rect.width() * 0.55)
            grad.setColorAt(0.0, self.SCLERA)
            grad.setColorAt(1.0, self.SCLERA_SHADOW)
            p.fillRect(rect, QBrush(grad))

            # The iris steps to one of three positions per axis - never a smooth
            # interpolation, because the amplitude readback is biased and only the
            # SIGN of the deflection is trustworthy.
            # On screen the eye mirrors the wearer: a glance to their left moves it to the left.
            travel_x = rect.width() * 0.19 * (s.gaze_x if s.known else (0 if s.gaze_tracked else s.glance_x))
            travel_y = rect.height() * 0.24 * (s.gaze_y if s.known else 0)
            centre = QPointF(rect.center().x() + travel_x, rect.center().y() - travel_y)
            iris_r = rect.height() * 0.42

            if s.known or not s.gaze_tracked:
                ig = QRadialGradient(centre, iris_r)
                ig.setColorAt(0.0, self.IRIS_INNER)
                ig.setColorAt(1.0, self.IRIS_OUTER)
                p.setBrush(QBrush(ig))
                p.setPen(Qt.PenStyle.NoPen)
                p.drawEllipse(centre, iris_r, iris_r)
                p.setBrush(QBrush(self.PUPIL))
                p.drawEllipse(centre, iris_r * 0.42, iris_r * 0.42)
                p.setBrush(QBrush(QColor(255, 255, 255, 170)))
                p.drawEllipse(QPointF(centre.x() - iris_r * 0.35, centre.y() - iris_r * 0.4),
                              iris_r * 0.16, iris_r * 0.16)
            else:
                # UNKNOWN: a hollow, desaturated ring with no pupil and no
                # catchlight. Deliberately not a centred eye - it must not be
                # mistakable for "looking straight at you".
                p.setBrush(Qt.BrushStyle.NoBrush)
                pen = QPen(self.UNKNOWN, max(2.0, iris_r * 0.09))
                pen.setStyle(Qt.PenStyle.DashLine)
                p.setPen(pen)
                p.drawEllipse(rect.center(), iris_r * 0.8, iris_r * 0.8)
                p.setPen(QPen(self.UNKNOWN, max(1.5, iris_r * 0.06)))
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    p.drawLine(
                        QPointF(rect.center().x() + dx * iris_r * 0.95,
                                rect.center().y() + dy * iris_r * 0.95),
                        QPointF(rect.center().x() + dx * iris_r * 1.15,
                                rect.center().y() + dy * iris_r * 1.15),
                    )

            # eyelids close over the top of everything. The almond's edges are a quarter of the
            # rect in from top and bottom, so the lids start there: otherwise a partial blink
            # (the lid closes as far as the blink is big) would not show below ~40%.
            lid = max(0.0, min(1.0, s.lid))
            if lid > 0.001:
                h = rect.height()
                upper = QRectF(rect)
                upper.setHeight(h * (0.25 + 0.3 * lid))  # meets the lower lid 60% of the way down
                p.setBrush(QBrush(self.LID))
                p.drawRect(upper)
                lower = QRectF(rect)
                lower.setTop(rect.bottom() - h * (0.25 + 0.2 * lid))
                p.drawRect(lower)
            p.restore()

            # lash line
            p.setPen(self.LASH)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(lens)

            # status
            p.setPen(self.TEXT if s.contact_ok else self.DIM)
            p.setFont(QFont("Helvetica", 13))
            p.drawText(QRectF(0, self.height() - 58, self.width(), 24),
                       Qt.AlignmentFlag.AlignCenter, s.status)
            p.setPen(self.DIM)
            p.setFont(QFont("Helvetica", 10))
            p.drawText(QRectF(0, self.height() - 34, self.width(), 20),
                       Qt.AlignmentFlag.AlignCenter, s.detail)
            p.end()

    return EyeWidget(parent_state)


def run_eye(runner, cfg, seconds: float | None = None, show_debug: bool = False,
            threshold_uv: float | None = None, horiz_sign: float | None = None,
            gaze: bool = False, grab_dir: str | None = None, log_path: str | None = None,
            glance: bool = True) -> int:
    """Open the eye and drive it from the source until the window is closed.

    By default the lid follows blinks (closing as far as the blink is large against this
    wearer's full blinks) and the iris flicks towards glances (software/crown/processing/glance.py);
    `glance=False` keeps the iris still. `gaze=True` is the old held-level tracker, which
    cannot work on the Muse (its headset removes held levels; MUSE_TEST.md 2026-10-24). `grab_dir` saves a frame there at the
    darkest point of each blink, which is how a run is checked without watching it.
    `log_path` gets one CSV row per lid closure, double blink and glance: the wall-clock
    time the eye reacted, the event's own time in the signal, and its size.
    """
    import csv
    import os
    import time
    from collections import deque

    _ensure_qt_plugin_path()
    from PyQt6.QtCore import QTimer
    from PyQt6.QtWidgets import QApplication

    from crown.processing.blinks import BlinkConfig, BlinkStream, DoubleBlinkTracker
    from crown.processing.glance import GlanceDetector
    from crown.processing.quality import quality_label

    channels = runner.source.eeg_channels
    fs = runner.source.eeg_sample_rate
    blinks = BlinkStream(channels, fs, BlinkConfig())
    doubles = DoubleBlinkTracker()
    eog = None
    if gaze:
        from crown.processing.eog import EogConfig, EogTracker
        eog = EogTracker(channels, fs, EogConfig())
        if threshold_uv is not None and horiz_sign is not None:
            eog.set_calibration(threshold_uv, horiz_sign)
    # Blink detection on a Muse needs the ear sensors too (forehead minus ear).
    needed = ("AF7", "AF8", "TP9", "TP10") if blinks.mode == "reference-free" else ("AF7", "AF8")
    glances = GlanceDetector(channels, fs) if glance and not gaze and blinks.mode == "reference-free" else None
    depth = BlinkDepth()
    motion = GlanceMotion()
    last_glance = {"shown": ""}

    state = EyeState(gaze_tracked=gaze)
    app = QApplication.instance() or QApplication(sys.argv)
    widget = build_eye(state)
    widget.show()

    started = time.time()
    blink_anim: list[tuple[float, float, float]] = []  # (start, duration, depth 0-1)
    counts = {"blinks": 0, "doubles": 0, "glances": 0, "grabbed": 0}
    # A blink alone can rail an ear channel (a 300 uV ear-pattern blink trips the excursion
    # test, so the window reads OFF), so windows holding a blink do not count towards
    # contact. Blinks are known ~0.6-0.8 s late, so a window is judged once it is 1 s old;
    # contact is "lost" when a channel reads OFF in most of the last ~8 s of judged windows.
    contact = {"seen": False, "bad": (), "history": {c: deque(maxlen=32) for c in needed},
               "pending": deque(), "blinks": deque(maxlen=64), "newest": 0.0}
    if grab_dir:
        os.makedirs(grab_dir, exist_ok=True)
    log_file = open(log_path, "w", newline="") if log_path else None
    log = csv.writer(log_file) if log_file else None
    if log:
        log.writerow(["wall", "t", "kind", "amplitude_uv", "gap_s", "depth", "shown", "ear_uv", "threshold_uv"])

    def step() -> None:
        now = time.time()
        out = runner.step()
        for imu in out.imu:
            blinks.push_imu(imu)
            if glances is not None:
                glances.push_imu(imu)
        for chunk in out.eeg:
            contact["newest"] = float(chunk.timestamps[-1])
            for g in glances.push(chunk.data, chunk.timestamps) if glances is not None else []:
                # With a sensor off, what passes for a glance is the contact moving: don't show it.
                shown = "not shown (contact lost)" if contact["bad"] else motion.glance(now, g.direction)
                if not contact["bad"]:
                    last_glance["shown"] = shown
                    counts["glances"] += 1
                if log:
                    log.writerow([f"{now:.3f}", f"{g.t:.3f}", "glance_right" if g.direction > 0 else "glance_left",
                                  f"{g.amplitude_uv:.0f}", "", "", shown, f"{g.ear_uv:.0f}", f"{g.threshold_uv:.0f}"])
                    log_file.flush()
            for b in blinks.push(chunk.data, chunk.timestamps):
                contact["blinks"].append(b.t)
                counts["blinks"] += 1
                pair = doubles.push(b)
                if pair is not None:
                    counts["doubles"] += 1
                deep = depth(b.t, b.amplitude_uv)
                if log:
                    log.writerow([f"{now:.3f}", f"{b.t:.3f}", "blink", f"{b.amplitude_uv:.0f}", "", f"{deep:.2f}"])
                    if pair is not None:
                        log.writerow([f"{now:.3f}", f"{b.t:.3f}", "double_blink", f"{b.amplitude_uv:.0f}",
                                      f"{pair[1].t - pair[0].t:.3f}"])
                    log_file.flush()
                # A real blink lasts 100-400 ms; animate at least long enough to see.
                blink_anim.append((now, max(b.duration_s, 0.12), deep))
                if eog is not None:
                    eog.note_blink(b.t, b.duration_s)
            if eog is None:
                continue
            est = eog.push(chunk.data, chunk.timestamps)
            if est is not None:
                state.gaze_x, state.gaze_y = est.x, est.y
                state.known = est.known
                label = est.direction
                if blink_anim:
                    state.status = "blinking"
                elif label == "unknown":
                    state.status = "cannot tell where you are looking"
                elif label == "centre":
                    state.status = "looking straight ahead"
                else:
                    state.status = f"looking {label}"
                bits = [f"{counts['blinks']} blinks"]
                if est.reason:
                    bits.append(est.reason)
                if show_debug:
                    bits += [f"h {est.horiz_uv:+.0f}uV", f"v {est.vert_uv:+.0f}uV"]
                state.detail = "   ".join(bits)

        contact["pending"].extend(out.windows)
        while contact["pending"] and contact["pending"][0].t_end <= contact["newest"] - 1.0:
            window = contact["pending"].popleft()
            contact["seen"] = True
            if any(window.t_end - 2.0 <= t <= window.t_end for t in contact["blinks"]):
                continue
            for q in window.quality:
                if q.channel in needed:
                    contact["history"][q.channel].append(
                        quality_label(q.score, cfg.quality, q.railed) == "OFF")
            contact["bad"] = tuple(c for c, h in contact["history"].items() if h and sum(h) > len(h) / 2)
            state.contact_ok = not contact["bad"]
            if contact["bad"] and not blink_anim:
                state.status = f"contact lost on {', '.join(contact['bad'])} - reseat it"
                state.known = False

        if eog is None:
            state.glance_x = motion.x(now)
            if blink_anim:
                deepest = max(a[2] for a in blink_anim)
                state.status = "blinking" if deepest >= 0.5 else "eyelid flicker"
            elif not contact["seen"]:
                state.status = "waiting for signal"
            elif contact["bad"]:
                state.status = f"contact lost on {', '.join(contact['bad'])} - reseat it"
            elif motion.active(now) and last_glance["shown"]:
                state.status = f"eyes moved {last_glance['shown']}"
            elif glances is not None:
                state.status = "shows blinks and sideways eye movements - not where you are looking"
            else:
                state.status = "blinks when you blink - gaze is not tracked"
            nb, nd, ng = counts["blinks"], counts["doubles"], counts["glances"]
            state.detail = (f"{nb} blink{'' if nb == 1 else 's'}   {nd} double blink{'' if nd == 1 else 's'}"
                            + (f"   {ng} glance{'' if ng == 1 else 's'}" if glances is not None else ""))

        # lid animation: a quick close and a slower open, like a real blink, as deep as the blink
        lid = 0.0
        for anim in list(blink_anim):
            start, dur, deep = anim
            phase = (now - start) / max(dur * 2.2, 0.16)
            if phase >= 1.0:
                blink_anim.remove(anim)
                continue
            lid = max(lid, deep * math.sin(math.pi * min(phase, 1.0)) ** 0.7)
        state.lid = lid

        widget.update()
        if grab_dir and lid > 0.95 * max((a[2] for a in blink_anim), default=1.0) and counts["grabbed"] < counts["blinks"]:
            counts["grabbed"] = counts["blinks"]
            widget.grab().save(os.path.join(grab_dir, f"blink-{counts['blinks']:03d}.png"))
        if widget.isHidden() or (seconds is not None and now - started >= seconds):
            app.quit()

    timer = QTimer()
    timer.timeout.connect(step)
    timer.start(16)  # ~60 fps, and polls the source often enough to stay current
    app.exec()
    if log_file:
        log_file.close()
    return 0


def calibrate_gaze(runner, cfg, say: bool = False, reps: int = 6) -> int:
    """Measure whether horizontal gaze is recoverable on THIS wearer.

    This is the go/no-go measurement the whole gaze feature hangs on: the one
    number nobody can derive from theory is microvolts of (AF8-AF7)/2 per degree
    of gaze on this headset, on this head. A forward dipole model spans a factor
    of 2.2, which straddles "works" and "physically impossible".

    Protocol: repeated centre -> hard left -> centre -> hard right holds, eyes
    only, head still. Reports the sustained HORIZ offset of a held side look.
    """
    import subprocess
    import time

    import numpy as np

    from crown.processing.eog import EogConfig, EogTracker

    def cue(text: str) -> None:
        print(f"\r  >>> {text.upper():<28}", end="", flush=True)
        if say:
            try:
                subprocess.Popen(["say", text], stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL)
            except OSError:
                pass

    tracker = EogTracker(runner.source.eeg_channels, runner.source.eeg_sample_rate,
                         EogConfig(require_calibration=False))
    samples: dict[str, list[float]] = {"centre": [], "left": [], "right": []}
    contact_fails = 0

    print(f"\nGaze calibration: {reps} rounds of centre / left / right, 3 s each.")
    print("Move your EYES only - keep your head still. Hard glances, not polite ones.\n")
    time.sleep(1.5)

    for rep in range(reps):
        for phase in ("centre", "left", "centre", "right"):
            cue(f"look {phase}" if phase != "centre" else "centre")
            deadline = time.time() + 3.0
            collected: list[float] = []
            while time.time() < deadline:
                out = runner.step()
                for chunk in out.eeg:
                    est = tracker.push(chunk.data, chunk.timestamps)
                    if est is None:
                        continue
                    if not est.contact_ok:
                        contact_fails += 1
                    # Only the last 1.5 s of each hold: the first is the saccade
                    # and the settling, not the held position.
                    if time.time() > deadline - 1.5:
                        collected.append(est.horiz_uv)
                time.sleep(0.01)
            if collected:
                samples[phase].append(float(np.median(collected)))
        print(f"\r  round {rep + 1}/{reps} done" + " " * 24)

    print()
    if min(len(samples["left"]), len(samples["right"])) < 3:
        print("Not enough data - the stream dropped out. Check contact and retry.")
        return 1

    c = float(np.median(samples["centre"]))
    l = float(np.median(samples["left"])) - c
    r = float(np.median(samples["right"])) - c
    swing = (abs(l) + abs(r)) / 2.0
    spread_l = float(np.std(samples["left"]))
    spread_r = float(np.std(samples["right"]))

    print(f"  left hold  : {l:+7.1f} uV   (spread {spread_l:.1f})")
    print(f"  right hold : {r:+7.1f} uV   (spread {spread_r:.1f})")
    print(f"  mean swing : {swing:7.1f} uV")
    if contact_fails:
        print(f"  NOTE: the contact gate rejected {contact_fails} windows during this run")

    if np.sign(l) == np.sign(r):
        print("\n  FAIL: left and right moved the SAME way. That is not an eye signal -")
        print("  it is one electrode drifting. Reseat AF7 and AF8 and try again.")
        return 2

    sign = -1.0 if r < 0 else 1.0  # right must read positive
    threshold = max(20.0, swing * 0.5)

    print()
    if swing >= 60:
        verdict = ("PASS - build left/centre/right. The swing clears the measured "
                   "36-45 uV detection floor comfortably.")
        code = 0
    elif swing >= 30:
        verdict = ("MARGINAL - discrete glance gestures only, with a long dwell. "
                   "Do not expect continuous tracking.")
        code = 0
    else:
        verdict = ("FAIL - abandon gaze on this geometry and ship blinks only. "
                   "The swing is at the noise floor; any direction shown would be invented.")
        code = 2
    print(f"  {verdict}")
    print(f"\n  threshold_uv: {threshold:.0f}")
    print(f"  horiz_sign:   {sign:+.0f}")
    print("\n  Put those under `eog:` in config.yaml, or pass --threshold/--sign to `crown eye`.")
    return code
