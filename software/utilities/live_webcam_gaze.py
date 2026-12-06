"""Live webcam gaze: a ring on the screen where you are looking, from the laptop camera alone.

    ~/.local/share/crown-gaze-venv/bin/python software/utilities/live_webcam_gaze.py

Run it from Terminal.app or iTerm: the camera permission belongs to whichever app launches it. No
Muse is needed, and nothing is recorded or saved.
1. About 40 s full screen, the same calibration cue_webcam_gaze.py records with: 9 dots with the head
   still, eyes on one dot while the head turns slowly, then 5 check dots that measure the error.
2. The window goes, and a ring floats over whatever you do, where the webcam thinks you are looking.
   Its radius is the median error on the check dots, so about half the time your gaze is inside it.
   It dims while you blink, look off the screen or turn your head far, and goes when your face does.
3. Enter in the terminal calibrates again (do it after moving your chair), Ctrl-C quits.

The map follows head turns, not the head moving closer or sideways, so stay roughly where you
calibrated. The ring shows over ordinary windows, not over apps in macOS full-screen mode. This is
the same gaze estimate that labels the Muse sessions, so it is also a quick look at how far to
trust those labels.
--dry-run checks the flow and the maths with a simulated face, no camera or window (about a minute).
"""
from __future__ import annotations

import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))  # software/, for `crown`
import argparse
import math
import os
import random
import signal
import sys
import threading
import time
import warnings

import numpy as np

import cue_webcam_gaze as cw  # noqa: E402  (puts the repo on the path, for crown.outputs.plot)
import webcam_gaze as wg

LOST_S = 1.0  # unusable this long and the ring goes, not just dims
MIN_RING_PX = 30.0
DEFAULT_ERROR_DEG = 3.0  # the ring's size when no check dot was usable
EAR = (wg.COLUMNS.index('ear_l'), wg.COLUMNS.index('ear_r'))


class Stage(cw.Stage):
    def save(self) -> None:
        pass  # nothing is kept


class Calibration(wg.Session):
    """The calibration just shown, in memory: a Session without the files behind it."""

    def __init__(self, log: dict, rows: np.ndarray) -> None:
        self.dir, self.name, self.cues = '', 'live', log
        self.cam = {name: rows[:, i] for i, name in enumerate(wg.COLUMNS)}


def calibration(st: Stage, rng: random.Random):
    yield from cw.intro(st, 'Calibration, about 40 seconds.\n\nKeep your head still and follow the dot with your eyes.', 4.0)
    yield from cw.dot_block(st, 'dots_still', rng.sample(cw.GRID, len(cw.GRID)), cw.DOT_S)
    yield from cw.intro(st, 'Keep your eyes on the dot, and slowly turn your head\nleft and right until it moves on.', 4.0)
    yield from cw.dot_block(st, 'head_turn', [(0.0, 0.0)], cw.TURN_S)
    yield from cw.intro(st, 'Head still again. Eyes only.', 2.5)
    yield from cw.dot_block(st, 'check_start', rng.sample(cw.CHECK, 5), cw.DOT_S)


def to_deg(screen: dict, x_px: float, y_px: float, distance: float) -> tuple[float, float]:
    return wg.dot_deg(Calibration({'screen': screen}, np.zeros((0, len(wg.COLUMNS)))),
                      {'x_px': x_px, 'y_px': y_px}, distance)


def to_px(screen: dict, yaw: float, pitch: float, distance: float) -> tuple[float, float]:
    """dot_deg backwards: degrees from the screen's centre to a point on it."""
    x = screen['width_px'] / 2 + distance * math.tan(math.radians(yaw)) * screen['width_px'] / screen['width_mm']
    y = screen['height_px'] / 2 - distance * math.tan(math.radians(pitch)) * screen['height_px'] / screen['height_mm']
    return x, y


class OneEuro:
    """Casiez's 1-euro filter: smooths hard while the eye holds, barely at all through a saccade."""

    def __init__(self, min_cutoff: float = 0.7, beta: float = 0.04, d_cutoff: float = 1.0) -> None:
        self.min_cutoff, self.beta, self.d_cutoff = min_cutoff, beta, d_cutoff
        self.x: float | None = None
        self.dx, self.t = 0.0, 0.0

    @staticmethod
    def _alpha(dt: float, cutoff: float) -> float:
        return 1.0 / (1.0 + 1.0 / (2 * math.pi * cutoff * dt))

    def __call__(self, x: float, t: float) -> float:
        if self.x is None:
            self.x, self.t = x, t
            return x
        dt = max(t - self.t, 1e-3)
        self.dx += self._alpha(dt, self.d_cutoff) * ((x - self.x) / dt - self.dx)
        self.x += self._alpha(dt, self.min_cutoff + self.beta * abs(self.dx)) * (x - self.x)
        self.t = t
        return self.x


class Pointer:
    """Rows in, a smoothed point on the screen out, with how far to trust it: 'ok', 'unsure' or 'lost'."""

    def __init__(self, gmap: dict, distance: float, screen: dict, ear_ref: float, error_deg: float) -> None:
        self.gmap, self.distance, self.screen, self.ear_ref = gmap, distance, screen, ear_ref
        mm = distance * math.tan(math.radians(error_deg))
        self.radius = max(MIN_RING_PX, mm * screen['width_px'] / screen['width_mm'])
        self.fx, self.fy = OneEuro(), OneEuro()
        self.x: float | None = None
        self.y: float | None = None
        self.state, self.seen = 'lost', -math.inf

    def update(self, row: list[float]) -> None:
        t = row[0]
        ear = (row[EAR[0]] + row[EAR[1]]) / 2
        if row[1] and ear >= wg.BLINK_RATIO * self.ear_ref:
            g = wg.apply_map({k: np.array([v]) for k, v in zip(wg.COLUMNS, row)}, self.gmap)
            yaw, pitch = float(g['gaze_yaw'][0]), float(g['gaze_pitch'][0])
            if math.isfinite(yaw) and math.isfinite(pitch):
                x, y = to_px(self.screen, self.fx(yaw, t), self.fy(pitch, t), self.distance)
                self.x = min(max(x, 0.0), self.screen['width_px'])
                self.y = min(max(y, 0.0), self.screen['height_px'])
                trusted = (abs(g['head_yaw'][0]) <= wg.MAX_HEAD_YAW and abs(g['head_pitch'][0]) <= wg.MAX_HEAD_PITCH
                           and abs(g['eye_yaw'][0]) <= self.gmap['eye_range_deg'] + wg.EYE_RANGE_MARGIN
                           and (self.x, self.y) == (x, y))
                self.state, self.seen = ('ok' if trusted else 'unsure'), t
                return
        self.state = 'unsure' if t - self.seen < LOST_S else 'lost'


def calibrate(log: dict, rows: np.ndarray) -> tuple[Pointer | None, str]:
    s = Calibration(log, rows)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', RuntimeWarning)  # an empty calibration says so below
        distance, source = wg.distance_mm(s)
        gmap = wg.fit_gaze_map(s, distance) if len(rows) else {'ok': False, 'problems': ['the camera gave no frames']}
        if not gmap['ok']:
            return None, 'Calibration did not take: ' + '; '.join(gmap['problems']) + '.'
        check = wg.check_error(s, gmap, wg.apply_map(s.cam, gmap), distance).get('check_start')
        ear = (s.cam['ear_l'] + s.cam['ear_r']) / 2
        ear_ref = float(np.nanmedian(ear[s.cam['face'] > 0]))
    error = check['median_deg'] if check else DEFAULT_ERROR_DEG
    pointer = Pointer(gmap, distance, log['screen'], ear_ref, error)
    if not check:
        return pointer, (f'Calibrated, but no check dot was usable, so the error is unknown: the ring is set to '
                         f'{DEFAULT_ERROR_DEG:.0f} deg.')
    text = (f'Calibrated. On {check["n"]} check dots it was off by a median {error:.1f} deg: about '
            f'{distance * math.tan(math.radians(error)) / 10:.1f} cm on the screen, with you {distance / 10:.0f} cm '
            f'away ({source}). That is the ring\'s radius, so about half the time your gaze is inside it.')
    if error > wg.MAX_CHECK_ERROR_DEG:
        text += '\nThat is poor. Press Enter to calibrate again, with light on your face and your head still for the dots.'
    return pointer, text


class Rows(threading.Thread):
    """Camera frames to rows shaped like webcam.csv, in memory only: all of them while calibrating, else the latest."""

    def __init__(self, cap, estimator) -> None:
        super().__init__(daemon=True)
        self.cap, self.estimator = cap, estimator
        self.latest: list[float] | None = None
        self._kept: list[list[float]] | None = None
        self._lock = threading.Lock()
        self._stop_event = threading.Event()

    def run(self) -> None:
        while not self._stop_event.is_set():
            if not self.cap.grab():
                time.sleep(0.005)
                continue
            t = time.time()
            ok, frame = self.cap.retrieve()
            if not ok:
                continue
            row = self.estimator(frame, t)
            with self._lock:
                self.latest = row
                if self._kept is not None:
                    self._kept.append(row)

    def keep(self) -> None:
        with self._lock:
            self._kept = []

    def kept(self) -> np.ndarray:
        with self._lock:
            rows, self._kept = self._kept or [], None
        return np.array(rows, dtype=float).reshape(-1, len(wg.COLUMNS))

    def stop(self) -> None:
        self._stop_event.set()
        self.join(timeout=2)


class FakeCamera:
    """--dry-run: 30 empty frames a second."""

    def grab(self) -> bool:
        time.sleep(1 / 30)
        return True

    def retrieve(self):
        return True, None

    def release(self) -> None:
        pass


class FakeFace:
    """--dry-run: rows from a simulated face, gaze and head set from outside. Each eye's iris rests off
    centre, and the head carries 0.8 of its turn into gaze, as real ones do."""

    def __init__(self) -> None:
        self.gaze, self.head = (0.0, 0.0), 0.0
        self.rng = np.random.default_rng(0)

    def __call__(self, frame, t: float) -> list[float]:
        (yaw, pitch), noise = self.gaze, self.rng.normal(0, 0.004, 2)
        ex = (yaw - 3.0 - 0.8 * self.head) / 120 + noise[0]
        ey = (pitch + 5.0) / 150 + noise[1]
        return [t, 1.0, ex + 0.08, ey, 60.0, 0.3, ex - 0.06, ey, 60.0, 0.3, self.head, 0.0, 0.0, 0.0, 0.0, -55.0]


def run(capture: Rows, distance: float | None, face: FakeFace | None) -> None:
    from crown.outputs.plot import _ensure_qt_plugin_path
    _ensure_qt_plugin_path()
    from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer
    from PyQt6.QtGui import QColor, QFont, QPainter, QPen
    from PyQt6.QtWidgets import QApplication, QWidget

    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setQuitOnLastWindowClosed(False)
    screen = app.primaryScreen()
    geometry, physical = screen.geometry(), screen.physicalSize()
    if physical.width() <= 0 or physical.height() <= 0:
        sys.exit('the screen does not report its size in mm, so degrees cannot be turned into pixels')
    rng = random.Random()

    class Ui:
        st: Stage | None = None
        steps = None
        pointer: Pointer | None = None
        mode = ''  # 'calibrating', 'failed' or 'live'
        area: tuple | None = None
        last_t = 0.0
    ui = Ui()

    def quit_now(*_) -> None:
        app.quit()

    signal.signal(signal.SIGINT, quit_now)

    class Window(QWidget):
        def paintEvent(self, event) -> None:
            st = ui.st
            p = QPainter(self)
            p.fillRect(self.rect(), QColor(16, 16, 20))
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            if st and st.dot:
                centre = QPointF(*st.dot)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(235, 235, 235))
                p.drawEllipse(centre, 14, 14)
                p.setBrush(QColor(200, 40, 40))
                p.drawEllipse(centre, 4, 4)
            if st and st.text:
                p.setPen(QPen(QColor(200, 200, 205)))
                p.setFont(QFont('Helvetica', 24))
                p.drawText(QRectF(self.rect()).adjusted(80, 0, -80, 0),
                           int(Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap), st.text)

        def keyPressEvent(self, event) -> None:
            if event.key() == Qt.Key.Key_Escape:
                quit_now()
            elif ui.mode == 'failed' and event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
                start()

    class Overlay(QWidget):
        def paintEvent(self, event) -> None:
            ptr = ui.pointer
            if ptr is None or ptr.x is None or ptr.state == 'lost':
                return
            p = QPainter(self)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            centre = self.mapFromGlobal(QPointF(geometry.x() + ptr.x, geometry.y() + ptr.y))
            alpha = 220 if ptr.state == 'ok' else 70
            p.setPen(QPen(QColor(255, 90, 60, alpha), 3))
            p.setBrush(QColor(255, 90, 60, alpha // 6))
            p.drawEllipse(centre, ptr.radius, ptr.radius)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(255, 90, 60, alpha))
            p.drawEllipse(centre, 5, 5)

    window = Window()
    window.setCursor(Qt.CursorShape.BlankCursor)
    overlay = Overlay()
    overlay.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool
                           | Qt.WindowType.WindowTransparentForInput | Qt.WindowType.WindowDoesNotAcceptFocus)
    for attribute in ('WA_TranslucentBackground', 'WA_ShowWithoutActivating', 'WA_MacAlwaysShowToolWindow'):
        overlay.setAttribute(getattr(Qt.WidgetAttribute, attribute))
    overlay.setGeometry(geometry)

    def present() -> None:
        if ui.st.visible and not window.isVisible():
            window.showFullScreen()
            window.raise_()
            window.activateWindow()
        elif not ui.st.visible and window.isVisible():
            window.showNormal()
            window.hide()

    def start() -> None:
        ui.st = Stage('', geometry.width(), geometry.height(), physical.width(), physical.height(), distance)
        if ui.area:
            ui.st.area = ui.area
        ui.steps, ui.mode, ui.pointer = calibration(ui.st, rng), 'calibrating', None
        overlay.hide()
        capture.keep()
        present()
        QTimer.singleShot(800, step)  # let the full-screen switch settle before the first dot

    def step() -> None:
        if ui.mode != 'calibrating':
            return
        if window.isVisible():
            area = window.geometry()
            ui.st.area = ui.area = (area.x(), area.y(), area.width(), area.height())
        try:
            wait = next(ui.steps)
        except StopIteration:
            finish()
            return
        present()
        window.update()
        QTimer.singleShot(max(1, int(wait * 1000)), step)

    def finish() -> None:
        ui.pointer, text = calibrate(ui.st.log, capture.kept())
        print(f'\n{text}', flush=True)
        if ui.pointer is None:
            ui.mode = 'failed'
            ui.st.show(f'{text}\n\nPress Enter to try again, or Esc to quit.')
            window.update()
            return
        while cw.enter_pressed():  # a stray Enter from during the dots is not a request to start again
            pass
        ui.mode = 'live'
        ui.st.visible = False
        present()
        overlay.show()
        print('The ring is live. Enter here calibrates again, Ctrl-C quits.', flush=True)

    def poll() -> None:
        try:
            if ui.mode == 'live' and capture.latest is not None and capture.latest[0] != ui.last_t:
                row = capture.latest
                ui.last_t = row[0]
                ui.pointer.update(row)
                overlay.update()
            if ui.mode in ('live', 'failed') and cw.enter_pressed():
                start()
            if face is not None:
                drive()
        except Exception as err:  # noqa: BLE001 - an exception here would abort Qt with the camera open
            print(f'\nstopped: {err!r}')
            app.quit()

    dry = {'targets': [(0.2, 0.25), (0.8, 0.3), (0.5, 0.75), (0.15, 0.85), (0.85, 0.8)], 'i': 0, 'since': 0.0,
           'errors': []}

    def drive() -> None:
        """--dry-run: point the simulated eyes at each dot, then at known points, and see where the ring lands."""
        now = time.time()
        if ui.mode == 'calibrating':
            st = ui.st
            if st.dot:
                face.gaze = to_deg(st.log['screen'], st.area[0] + st.dot[0], st.area[1] + st.dot[1], 550.0)
            phase = st.log['phases'][-1] if st.log['phases'] else {}
            turning = phase.get('name') == 'head_turn' and 'end' not in phase
            face.head = 20.0 * math.sin(2 * math.pi * now / 6.0) if turning else 0.0
        elif ui.mode == 'live':
            sc = ui.st.log['screen']
            fx, fy = dry['targets'][dry['i']]
            if not dry['since']:
                dry['since'] = now
                face.head = rng.uniform(-10, 10)
                face.gaze = to_deg(sc, fx * sc['width_px'], fy * sc['height_px'], 550.0)
            elif now - dry['since'] > 1.5:
                ptr = ui.pointer
                miss = math.hypot(ptr.x - fx * sc['width_px'], ptr.y - fy * sc['height_px'])
                dry['errors'].append(miss)
                print(f'  looking at ({fx:.2f}, {fy:.2f}) of the screen, head {face.head:+.0f} deg: ring {miss:.0f} px off, '
                      f'{ptr.state}, radius {ptr.radius:.0f} px')
                dry['i'], dry['since'] = dry['i'] + 1, 0.0
                if dry['i'] == len(dry['targets']):
                    print(f'dry run: the ring sat a median {np.median(dry["errors"]):.0f} px from where the eyes looked')
                    app.quit()
        elif ui.mode == 'failed':
            app.quit()

    timer = QTimer()
    timer.timeout.connect(poll)
    timer.start(15)
    start()
    app.exec()
    timer.stop()
    overlay.hide()
    window.hide()


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--camera', type=int, default=0, help='1 if the iPhone (Continuity Camera) takes 0')
    p.add_argument('--distance-cm', type=float, default=None, help='eye to screen, if you measured it')
    p.add_argument('--dry-run', action='store_true', help='simulated face, no camera or window')
    args = p.parse_args()

    face = None
    if args.dry_run:
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        face = FakeFace()
        cap, estimator = FakeCamera(), face
    else:
        cap = wg.open_camera(args.camera)
        estimator = wg.FaceGaze()
        wg.preflight(cap, estimator)
    capture = Rows(cap, estimator)
    capture.start()
    try:
        run(capture, args.distance_cm * 10 if args.distance_cm else None, face)
    finally:
        capture.stop()
        cap.release()


if __name__ == '__main__':
    main()
