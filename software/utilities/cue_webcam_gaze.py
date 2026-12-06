"""Record Muse and webcam together, passively: put the Muse on, start this, then carry on as normal.

    ~/.local/share/crown-gaze-venv/bin/python software/utilities/cue_webcam_gaze.py

Run it from Terminal.app or iTerm, not an editor terminal: BLE dies there, and the camera permission
belongs to whichever app launches this.
1. The terminal holds the Muse connection until contact is good (a minute at most; Enter starts anyway).
2. About 40 s full screen. This is the only cued part, there because the webcam's gaze map needs it:
     dots_still   head still, eyes follow 9 dots: iris to degrees
     head_turn    eyes on one dot while the head turns slowly: head pose against iris, over a wide range
     check_start  5 dots the map never sees: the calibration error, in degrees
3. The window goes. Use the laptop, look around, talk to someone, for as long as you like (--minutes,
   60 by default). Nothing is asked of you: every moment is labelled from what the webcam saw, and
   moments it could not see clearly are flagged and left out, not guessed.
4. Enter in the terminal stops with a last 7 s check (did the calibration drift?). Ctrl-C stops at once.

Clocks are aligned afterwards from natural blinks, which the webcam and the Muse both see, and checked
against head turns. Writes eeg.csv and friends, webcam.csv (numbers only; video only with --save-video),
cues.json, gaze.csv and eye_moves.csv to data/recordings/<stamp>-webgaze, then prints the calibration
error, the sync offset and how much of the session has usable labels. Score with
software/utilities/score_webcam_gaze.py, which needs two sessions: one to fit, one held out.
--dry-run checks the flow with no headset, camera, window or sound, at 20x speed.
"""
from __future__ import annotations

import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))  # software/, for `crown`
import argparse
import json
import os
import random
import select
import signal
import subprocess
import sys
import threading
import time
from datetime import datetime

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
sys.path.insert(0, ROOT)

import webcam_gaze as wg  # noqa: E402  (software/utilities/ is on the path when this runs as a script)

CROWN_PYTHON = os.path.expanduser('~/.local/share/crown-venv/bin/python')
DOT_S = 1.3
TURN_S = 12.0
GRID = [(x, y) for y in (-1.0, 0.0, 1.0) for x in (-1.0, 0.0, 1.0)]
CHECK = [(-0.5, -0.5), (0.5, -0.5), (-0.5, 0.5), (0.5, 0.5), (-0.75, 0.0), (0.75, 0.0), (0.0, -0.75), (0.0, 0.75)]
MARGIN = 0.88  # dots stop this far towards the edge of the screen


class Stage:
    """What the window shows, and the log of what it showed and when."""

    def __init__(self, directory: str, width: int, height: int, width_mm: float, height_mm: float,
                 distance_mm: float | None) -> None:
        self.dir = directory
        self.area = (0, 0, width, height)  # the window on the screen; a notch makes it shorter
        self.dot: tuple[float, float] | None = None
        self.text = ''
        self.visible = True
        self.stop = ''  # 'enter', 'now' or 'time' once the free part should end
        self.log = {'record_start_wallclock': time.time(), 'distance_mm': distance_mm,
                    'screen': {'width_px': width, 'height_px': height, 'width_mm': width_mm, 'height_mm': height_mm},
                    'phases': [], 'dots': []}

    def show(self, text: str = '') -> None:
        self.text, self.dot, self.visible = text, None, True

    def begin(self, name: str) -> None:
        self.log['phases'].append({'name': name, 'start': time.time()})

    def end(self) -> None:
        self.log['phases'][-1]['end'] = time.time()
        self.save()

    def dot_on(self, point: tuple[float, float], phase: str) -> None:
        self.dot_off()
        left, top, width, height = self.area
        x = width / 2 * (1 + MARGIN * point[0])
        y = height / 2 * (1 - MARGIN * point[1])
        self.dot, self.text = (x, y), ''
        self.log['dots'].append({'phase': phase, 'start': time.time(), 'x_px': left + x, 'y_px': top + y})

    def dot_off(self) -> None:
        if self.log['dots'] and 'end' not in self.log['dots'][-1]:
            self.log['dots'][-1]['end'] = time.time()
        self.dot = None

    def save(self) -> None:
        with open(os.path.join(self.dir, 'cues.json'), 'w') as f:
            json.dump(self.log, f, indent=1)


def intro(st: Stage, text: str, seconds: float = 3.5):
    st.show(text)
    yield seconds


def dot_block(st: Stage, name: str, points: list, hold: float):
    st.begin(name)
    for point in points:
        st.dot_on(point, name)
        yield hold
    st.dot_off()
    st.end()


def enter_pressed() -> bool:
    if not sys.stdin.isatty():
        return False
    ready, _, _ = select.select([sys.stdin], [], [], 0)
    if ready:
        sys.stdin.readline()
    return bool(ready)


def script(st: Stage, minutes: float, rng: random.Random, timeout_stop: str):
    yield from intro(st, 'Calibration, about 40 seconds.\n\nKeep your head still and follow the dot with your eyes.', 5.0)
    yield from dot_block(st, 'dots_still', rng.sample(GRID, len(GRID)), DOT_S)
    yield from intro(st, 'Keep your eyes on the dot, and slowly turn your head\nleft and right until it moves on.', 4.0)
    yield from dot_block(st, 'head_turn', [(0.0, 0.0)], TURN_S)
    yield from intro(st, 'Head still again. Eyes only.', 2.5)
    yield from dot_block(st, 'check_start', rng.sample(CHECK, 5), DOT_S)

    st.visible = False
    print('\n\nCalibrated. Carry on as normal: use the laptop, look around, whatever you like.'
          '\nPress Enter here to stop with a 7-second check, or Ctrl-C to stop now.\n', flush=True)
    st.begin('free')
    until = time.time() + minutes * 60
    while not st.stop:
        yield 1.0
        if enter_pressed():
            st.stop = 'enter'
        elif time.time() >= until:
            st.stop = timeout_stop
    st.end()
    if st.stop == 'enter':  # nobody may be watching when the time runs out, so only on request
        yield from intro(st, 'Last check. Head still, eyes only.', 2.5)
        yield from dot_block(st, 'check_end', rng.sample(CHECK, 5), DOT_S)
    st.show('Done.')
    yield 0.5


def run_window(make_stage, seconds_scale: float, muse) -> Stage:
    """The window, shown full screen during the cued parts and hidden in between."""
    from crown.outputs.plot import _ensure_qt_plugin_path
    _ensure_qt_plugin_path()
    from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer
    from PyQt6.QtGui import QColor, QFont, QPainter, QPen
    from PyQt6.QtWidgets import QApplication, QWidget

    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setQuitOnLastWindowClosed(False)
    screen = app.primaryScreen()
    geometry, physical = screen.geometry(), screen.physicalSize()
    st, steps = make_stage(geometry.width(), geometry.height(), physical.width(), physical.height())

    def interrupted(*_) -> None:  # Ctrl-C: stop at once. The Muse recorder gets it too, and stops.
        st.stop = 'now'
        app.quit()

    signal.signal(signal.SIGINT, interrupted)

    class Window(QWidget):
        def paintEvent(self, event) -> None:
            p = QPainter(self)
            p.fillRect(self.rect(), QColor(16, 16, 20))
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            if st.dot:
                centre = QPointF(*st.dot)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(235, 235, 235))
                p.drawEllipse(centre, 14, 14)
                p.setBrush(QColor(200, 40, 40))
                p.drawEllipse(centre, 4, 4)
            if st.text:
                p.setPen(QPen(QColor(200, 200, 205)))
                p.setFont(QFont('Helvetica', 30))
                p.drawText(QRectF(self.rect()), int(Qt.AlignmentFlag.AlignCenter), st.text)

        def keyPressEvent(self, event) -> None:
            if event.key() == Qt.Key.Key_Escape:
                interrupted()

    window = Window()
    window.setCursor(Qt.CursorShape.BlankCursor)

    def present() -> None:
        if st.visible and not window.isVisible():
            window.showFullScreen()
            window.raise_()
            window.activateWindow()
        elif not st.visible and window.isVisible():
            window.showNormal()
            window.hide()

    def step() -> None:
        if muse.poll() is not None:
            print('\nthe Muse recording stopped, so the session stops here')
            app.quit()
            return
        area = window.geometry()
        if window.isVisible():
            st.area = (area.x(), area.y(), area.width(), area.height())
        try:
            wait = next(steps)
        except StopIteration:
            app.quit()
            return
        except Exception as err:  # noqa: BLE001 - an exception here would abort Qt and strand the Muse
            print(f'\nthe session stopped: {err!r}')
            app.quit()
            return
        present()
        window.update()
        QTimer.singleShot(max(1, int(wait * 1000 * seconds_scale)), step)

    present()
    QTimer.singleShot(800, step)  # let the full-screen switch settle before the first dot
    app.exec()
    st.dot_off()
    if st.log['phases'] and 'end' not in st.log['phases'][-1]:
        st.log['phases'][-1]['end'] = time.time()
        st.log['phases'][-1]['aborted'] = True
    st.save()
    return st


class FakeCapture(threading.Thread):
    """--dry-run: rows in the shape of webcam.csv, no camera."""

    def __init__(self, directory: str) -> None:
        super().__init__(daemon=True)
        self.dir = directory
        self.last_face = time.time()
        self.frames = 0
        self._stop_event = threading.Event()

    def run(self) -> None:
        rng = np.random.default_rng(0)
        with open(os.path.join(self.dir, 'webcam.csv'), 'w') as f:
            f.write(','.join(wg.COLUMNS) + '\n')
            while not self._stop_event.wait(1 / 30):
                self.last_face = time.time()
                row = rng.normal([0, 0, 90, 0.3, 0, 0, 90, 0.3, 0, 0, 0, 0, 0, -55], 0.01)
                f.write(f'{self.last_face:.6f},1,' + ','.join(f'{v:.5f}' for v in row) + '\n')
                self.frames += 1

    def stop(self) -> None:
        self._stop_event.set()
        self.join(timeout=2)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--label', default='webgaze')
    p.add_argument('--minutes', type=float, default=60.0, help='stop by itself after this long')
    p.add_argument('--camera', type=int, default=0)
    p.add_argument('--distance-cm', type=float, default=None, help='eye to screen, if you measured it')
    p.add_argument('--save-video', action='store_true', help='also keep the video (off by default)')
    p.add_argument('--crown-python', default=CROWN_PYTHON)
    p.add_argument('--dry-run', action='store_true', help='synthetic Muse, no camera, no window, 20x speed')
    p.add_argument('--out-root', default=os.path.join(ROOT, 'data', 'recordings'))
    args = p.parse_args()

    directory = os.path.join(args.out_root, f"{datetime.now().strftime('%Y%m%d-%H%M%S')}-{args.label}")
    if args.dry_run:
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        cap, estimator = None, None
    else:
        cap = wg.open_camera(args.camera)
        estimator = wg.FaceGaze()
        wg.preflight(cap, estimator)

    limit = args.minutes * 60 + 180  # the calibration and the last check fit inside this
    command = [args.crown_python, '-m', 'crown', 'record', '--no-osc', '--seconds', str(limit), '--out', directory]
    command += ['--source', 'synthetic'] if args.dry_run else ['--wait-quality', '--wait-timeout', '60']
    muse = subprocess.Popen(command, cwd=ROOT)
    print('waiting for the Muse recording to start')
    while not os.path.exists(os.path.join(directory, 'eeg.csv')):
        if muse.poll() is not None:
            sys.exit('the Muse recording did not start; nothing was recorded')
        time.sleep(0.05)

    capture = FakeCapture(directory) if args.dry_run else wg.Capture(cap, estimator, directory, args.save_video)
    capture.start()
    distance = args.distance_cm * 10 if args.distance_cm else None
    rng = random.Random()

    def make_stage(width, height, width_mm, height_mm):
        st = Stage(directory, width, height, width_mm, height_mm, distance)
        return st, script(st, args.minutes, rng, 'enter' if args.dry_run else 'time')

    st = None
    try:
        st = run_window(make_stage, 0.05 if args.dry_run else 1.0, muse)
    finally:
        capture.stop()
        if muse.poll() is None:
            muse.send_signal(signal.SIGINT)  # crown record keeps what it has and writes session.json
            try:
                muse.wait(timeout=20)
            except subprocess.TimeoutExpired:
                muse.kill()
    print(f'\n\nsaved to {directory}')
    if not st or not any(ph['name'] == 'free' for ph in st.log['phases']):
        print('stopped during the calibration, so this session will not be scored')
        return
    print(wg.report(wg.analyse(wg.Session(directory))))


if __name__ == '__main__':
    main()
