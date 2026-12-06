"""Webcam gaze: where the wearer is looking, as ground truth for the Muse.

Capture runs MediaPipe Face Landmarker on this Mac and writes numbers only to webcam.csv, one row
per frame: t (unix seconds, like eeg.csv and imu.csv), iris position within each eye, eye opening
and head pose. No frames leave the process and none are kept, unless --save-video opts in.

The rest is the offline half, numpy and scipy only, shared with software/utilities/cue_webcam_gaze.py (which
records) and software/utilities/score_webcam_gaze.py (which scores):
- Gaze map, from the short calibration: gaze_yaw = a + b x iris + c x head yaw, fitted on the
  head-still dots and on half of the fixate-and-turn block, then checked on the other half and on
  dots the fit never saw. The head term decides most left/right labels, so the map is refused when
  the head did not turn at least 15 deg in calibration, or when c is implausible (outside 0.3-1.3;
  1 minus how far the iris seems to shift in the image as the head turns). gaze_pitch = a + b x
  iris + head pitch: nothing in calibration varies pitch, so its head term is fixed, not fitted.
- Clock sync, from natural blinks: the webcam sees the lid close, the Muse a forehead-minus-ears
  spike. Across the session each blink gives an offset, taken in 2-minute bins so drift is
  followed. The stated spread is how well blinks agree with each other, not distance from the
  truth: the headset's high-pass makes a blink peak a little early, so the gyro against webcam head
  yaw is reported as an independent measure of what is left.
- Usable labels: a frame labels gaze only with a face, open eyes, the head within 45 deg yaw and
  30 deg pitch of facing the screen, the near eye at least 25 px wide, and the eye in the head
  within 10 deg of the range the map was fitted on. Anything else is flagged with its reason and
  left out of scoring, not guessed.
- Eye movements (eye_moves.csv): every change of eye-in-head of 3 deg or more within ~0.3 s, signed,
  with gaze and head over the same span; 'shift' when gaze moved, 'reflex' when the eye only
  undid a head turn.
Signs: rightward and upward positive, as the wearer sees it. eye_yaw = gaze_yaw - head_yaw, where
head_yaw counts from facing the screen: the eye in the head, which is what EOG sees.

Check the camera, MediaPipe and the permission, or capture on its own (from Terminal.app):
    ~/.local/share/crown-gaze-venv/bin/python software/utilities/webcam_gaze.py --check
    ~/.local/share/crown-gaze-venv/bin/python software/utilities/webcam_gaze.py --out data/recordings/<dir> --seconds 60
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys
import threading
import time
import urllib.request

import numpy as np
from scipy import signal

MODEL = os.path.expanduser('~/.local/share/crown-gaze/face_landmarker.task')
MODEL_URL = ('https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/'
             'float16/1/face_landmarker.task')
COLUMNS = ('t', 'face', 'ex_l', 'ey_l', 'ew_l', 'ear_l', 'ex_r', 'ey_r', 'ew_r', 'ear_r',
           'head_yaw', 'head_pitch', 'head_roll', 'head_x', 'head_y', 'head_z')
# Landmarks, image-left eye then image-right eye: corners (image-left first), lids, iris centre.
EYES = ((33, 133, 159, 145, 468), (362, 263, 386, 374, 473))

CALIBRATION = ('dots_still', 'head_turn', 'check_start')
CHECK_PHASES = ('check_start', 'check_end')
BLINK_RATIO = 0.6  # eye opening under this share of its median: a blink, or the lids too low to trust
SETTLE_S = 0.6  # after a dot appears: reaction, the saccade and any correction
TURN_CHUNK_S = 2.0  # the head-turn block alternates: a chunk to fit, a chunk to check
# Usable labels
MAX_HEAD_YAW = 45.0
MAX_HEAD_PITCH = 30.0
MIN_EYE_PX = 25.0
EYE_RANGE_MARGIN = 10.0
REASONS = ('usable', 'face not seen', 'eyes shut or lids low', 'head turned too far',
           'too far from the camera', 'eye beyond the calibrated range')
MOVE_DEG = 3.0
# A session is not scored at all if it fails these. None of them reads accuracy.
MIN_TURN_ROWS = 8
MIN_TURN_RANGE_DEG = 15.0
HEAD_TERM = (0.3, 1.3)
MAX_CHECK_ERROR_DEG = 6.0
MIN_SYNC_BLINKS = 8
MIN_SYNC_MATCHED = 0.5  # share of webcam blinks with a Muse spike to match
MAX_SYNC_SPREAD_S = 0.06  # blink-to-blink spread; spikes matched at random spread ~0.19 s
MIN_SPIKE_UV = 40.0
SYNC_BIN_S = 120.0


# -- capture -----------------------------------------------------------------------------------
def open_camera(index: int = 0):
    """On the main thread: it can raise the macOS camera permission prompt, and that needs it."""
    import cv2
    cap = cv2.VideoCapture(index, cv2.CAP_AVFOUNDATION)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    cap.set(cv2.CAP_PROP_FPS, 30)
    frame = None
    for _ in range(30):  # the first frames can be empty while the camera wakes
        ok, frame = cap.read()
        if ok and frame is not None and frame.mean() > 1:
            return cap
        time.sleep(0.1)
    cap.release()
    sys.exit(f'camera {index} gave no picture. Allow the app that launched this (Terminal or iTerm) under\n'
             'System Settings > Privacy & Security > Camera, then restart that app. A shut lid or a covered\n'
             'lens looks the same; another camera may be at a different index (--camera 1).')


class FaceGaze:
    """One face per frame through Face Landmarker: frame in, numbers out, nothing retained."""

    def __init__(self) -> None:
        import mediapipe as mp
        from mediapipe.tasks.python import BaseOptions, vision
        if not os.path.exists(MODEL):
            os.makedirs(os.path.dirname(MODEL), exist_ok=True)
            print(f'fetching the face model (3.7 MB) to {MODEL}')
            urllib.request.urlretrieve(MODEL_URL, MODEL)
        self._mp = mp
        self._landmarker = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=MODEL), running_mode=vision.RunningMode.VIDEO,
            num_faces=1, output_facial_transformation_matrixes=True))
        self._t0: float | None = None
        self._last_ms = -1

    def __call__(self, frame_bgr: np.ndarray, t: float) -> list[float]:
        """A webcam.csv row. The camera's image is not mirrored, so image-left is the wearer's right."""
        self._t0 = t if self._t0 is None else self._t0
        ms = max(self._last_ms + 1, int((t - self._t0) * 1000))  # VIDEO mode needs increasing times
        self._last_ms = ms
        image = self._mp.Image(image_format=self._mp.ImageFormat.SRGB, data=frame_bgr[:, :, ::-1].copy())
        result = self._landmarker.detect_for_video(image, ms)
        if not result.face_landmarks:
            return [t, 0.0] + [math.nan] * (len(COLUMNS) - 2)
        h, w = frame_bgr.shape[:2]
        points = np.array([(p.x * w, p.y * h) for p in result.face_landmarks[0]])
        row = [t, 1.0]
        # ex_l and friends describe the image-left eye, which is the wearer's right eye.
        for a, b, upper, lower, iris in EYES:
            width = float(np.linalg.norm(points[b] - points[a]))
            right = (points[a] - points[b]) / width  # toward image-left: the wearer's right
            up = np.array([-right[1], right[0]])  # toward the top of the image
            offset = points[iris] - (points[a] + points[b]) / 2
            row += [float(offset @ right) / width, float(offset @ up) / width, width,
                    float(np.linalg.norm(points[upper] - points[lower])) / width]
        m = np.array(result.facial_transformation_matrixes[0])
        row += [math.degrees(math.atan2(-m[0, 2], m[2, 2])),  # the wearer's right positive
                math.degrees(math.asin(np.clip(m[1, 2], -1.0, 1.0))),  # up positive
                math.degrees(math.atan2(m[1, 0], m[0, 0])),
                float(m[0, 3]), float(m[1, 3]), float(m[2, 3])]
        return row


class Capture(threading.Thread):
    """Frames to webcam.csv until stopped. The frame time is taken at the grab, before any processing."""

    def __init__(self, cap, estimator, directory: str, save_video: bool = False) -> None:
        super().__init__(daemon=True)
        self.cap, self.estimator, self.dir = cap, estimator, directory
        self.save_video = save_video
        self.frames = 0
        self.last_face = time.time()
        self._stop_event = threading.Event()

    def run(self) -> None:
        import cv2
        video = None
        with open(os.path.join(self.dir, 'webcam.csv'), 'w', newline='') as f:
            out = csv.writer(f)
            out.writerow(COLUMNS)
            while not self._stop_event.is_set():
                if not self.cap.grab():
                    time.sleep(0.005)
                    continue
                t = time.time()
                ok, frame = self.cap.retrieve()
                if not ok:
                    continue
                row = self.estimator(frame, t)
                out.writerow([f'{row[0]:.6f}', int(row[1]), *(f'{v:.5f}' for v in row[2:])])
                self.frames += 1
                if row[1]:
                    self.last_face = t
                if self.frames % 30 == 0:
                    f.flush()
                if self.save_video:
                    if video is None:
                        h, w = frame.shape[:2]
                        video = cv2.VideoWriter(os.path.join(self.dir, 'webcam.mp4'),
                                                cv2.VideoWriter_fourcc(*'mp4v'), 30.0, (w, h))
                    video.write(frame)
        if video is not None:
            video.release()

    def stop(self) -> None:
        self._stop_event.set()
        self.join(timeout=5)


def preflight(cap, estimator, seconds: float = 4.0) -> float:
    """Frames, face and distance before anything is recorded. Returns the camera's distance in mm."""
    rows, t0 = [], time.time()
    while time.time() - t0 < seconds:
        ok, frame = cap.read()
        if ok:
            rows.append(estimator(frame, time.time()))
    rows = np.array(rows, dtype=float)
    fps = len(rows) / seconds
    face = float(rows[:, 1].mean()) if len(rows) else 0.0
    print(f'camera: {fps:.1f} frames/s, face in {face:.0%} of them')
    if face < 0.8:
        sys.exit('The camera does not see one face clearly. Sit square to it in decent light, or try --camera 1.')
    distance = abs(float(np.nanmedian(rows[:, COLUMNS.index('head_z')]))) * 10
    print(f'camera reads you {distance / 10:.0f} cm away (--distance-cm overrides this if you measured it)')
    return distance


# -- loading -----------------------------------------------------------------------------------
def load_csv(path: str) -> dict[str, np.ndarray]:
    with open(path) as f:
        head = f.readline().strip().split(',')
    data = np.genfromtxt(path, delimiter=',', skip_header=1, invalid_raise=False)
    return {name: data[:, i] for i, name in enumerate(head)}


def filled(x: np.ndarray) -> np.ndarray:
    """NaNs bridged from their neighbours, so one bad sample cannot poison a causal filter."""
    x = np.asarray(x, dtype=float)
    ok = np.isfinite(x)
    if ok.all() or not ok.any():
        return np.nan_to_num(x)
    i = np.arange(x.size)
    return np.interp(i, i[ok], x[ok])


class Session:
    def __init__(self, directory: str) -> None:
        self.dir = directory
        self.name = os.path.basename(directory.rstrip('/'))
        with open(os.path.join(directory, 'cues.json')) as f:
            self.cues = json.load(f)
        self.cam = load_csv(os.path.join(directory, 'webcam.csv'))
        self.eeg = load_csv(os.path.join(directory, 'eeg.csv'))
        self.imu = load_csv(os.path.join(directory, 'imu.csv'))

    def _entry(self, name: str) -> dict | None:
        return next((p for p in self.cues['phases'] if p['name'] == name and 'end' in p), None)

    def phase(self, name: str) -> tuple[float, float] | None:
        p = self._entry(name)
        return (p['start'], p['end']) if p else None

    def complete(self, name: str) -> bool:
        p = self._entry(name)
        return bool(p) and not p.get('aborted')

    def dots(self, *phases: str) -> list[dict]:
        return [d for d in self.cues['dots'] if d['phase'] in phases and 'end' in d]


def good_frames(cam: dict[str, np.ndarray]) -> np.ndarray:
    """A face, with the eyes open: the iris means nothing during a blink."""
    ear = (cam['ear_l'] + cam['ear_r']) / 2
    with np.errstate(invalid='ignore'):
        return (cam['face'] > 0) & (ear > BLINK_RATIO * np.nanmedian(ear))


def distance_mm(s: Session) -> tuple[float, str]:
    if s.cues.get('distance_mm'):
        return float(s.cues['distance_mm']), 'measured'
    return abs(float(np.nanmedian(s.cam['head_z']))) * 10, 'camera estimate'


def dot_deg(s: Session, dot: dict, distance: float) -> tuple[float, float]:
    """A dot in degrees from the screen's centre: rightward, upward."""
    sc = s.cues['screen']
    x = (dot['x_px'] - sc['width_px'] / 2) * sc['width_mm'] / sc['width_px']
    y = (sc['height_px'] / 2 - dot['y_px']) * sc['height_mm'] / sc['height_px']
    return math.degrees(math.atan2(x, distance)), math.degrees(math.atan2(y, distance))


# -- gaze map ----------------------------------------------------------------------------------
def eye_centres(s: Session) -> dict[str, float]:
    """Where each iris sits at rest. The corners' midpoint is not the eyeball's centre: the two eyes
    read about +0.08 and -0.06 for one gaze, which only cancels while both count equally."""
    span = s.phase('dots_still')
    t = s.cam['t']
    sel = good_frames(s.cam) & ((t >= span[0]) & (t < span[1]) if span else True)
    return {k: float(np.nanmedian(s.cam[k][sel])) for k in ('ex_l', 'ey_l', 'ex_r', 'ey_r')}


def iris(cam: dict[str, np.ndarray], centres: dict[str, float]) -> tuple[np.ndarray, np.ndarray]:
    """Both irises, each weighted by its width squared: at a large head turn the far eye is a guess."""
    wl, wr = cam['ew_l'] ** 2, cam['ew_r'] ** 2
    ex = (wl * (cam['ex_l'] - centres['ex_l']) + wr * (cam['ex_r'] - centres['ex_r'])) / (wl + wr)
    ey = (wl * (cam['ey_l'] - centres['ey_l']) + wr * (cam['ey_r'] - centres['ey_r'])) / (wl + wr)
    return ex, ey


def _rows(s: Session, distance: float, centres: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Calibration rows (ex, ey, head yaw, head pitch, target yaw, target pitch): to fit, which of
    them come from the head turn, and the head-turn rows kept back to check."""
    ex, ey = iris(s.cam, centres)
    t, good = s.cam['t'], good_frames(s.cam)
    values = np.column_stack([ex, ey, s.cam['head_yaw'], s.cam['head_pitch']])
    fit, turned, check = [], [], []
    for dot in s.dots('dots_still'):
        sel = good & (t >= dot['start'] + SETTLE_S) & (t < dot['end'])
        if sel.sum() >= 5:
            fit.append([*np.median(values[sel], axis=0), *dot_deg(s, dot, distance)])
            turned.append(False)
    for dot in s.dots('head_turn'):  # eyes on one dot while the head turns: gaze holds, the head does not
        for a in np.arange(dot['start'] + SETTLE_S, dot['end'] - 0.5, 0.5):
            sel = good & (t >= a) & (t < a + 0.5)
            if sel.sum() >= 5:
                row = [*np.median(values[sel], axis=0), *dot_deg(s, dot, distance)]
                if int((a - dot['start'] - SETTLE_S) // TURN_CHUNK_S) % 2 == 0:
                    fit.append(row)
                    turned.append(True)
                else:
                    check.append(row)
    return np.array(fit).reshape(-1, 6), np.array(turned, bool), np.array(check).reshape(-1, 6)


def fit_gaze_map(s: Session, distance: float) -> dict:
    centres = eye_centres(s)
    rows, turned, check = _rows(s, distance, centres)
    n_turn = int(turned.sum())
    still = ~turned
    problems = []
    if len(rows) < 8:
        problems.append(f'only {len(rows)} usable calibration rows')
    head_range = float(np.ptp(rows[turned, 2])) if n_turn else 0.0
    if n_turn < MIN_TURN_ROWS:
        problems.append(f'the head-turn block has {n_turn} usable rows (needs {MIN_TURN_ROWS})')
    elif head_range < MIN_TURN_RANGE_DEG:
        problems.append(f'the head turned only {head_range:.0f} deg in calibration (needs {MIN_TURN_RANGE_DEG:.0f})')
    if problems:
        return {'ok': False, 'problems': problems, 'centres': centres}
    A = np.column_stack([np.ones(len(rows)), rows[:, 0], rows[:, 2]])
    keep = np.ones(len(rows), bool)
    for _ in range(3):
        coef = np.linalg.lstsq(A[keep], rows[keep, 4], rcond=None)[0]
        err = np.abs(A @ coef - rows[:, 4])
        keep = err <= max(3.0, 3 * 1.4826 * float(np.median(err)))
    yaw = np.linalg.lstsq(A[keep], rows[keep, 4], rcond=None)[0]
    B = np.column_stack([np.ones(len(rows)), rows[:, 1]])
    pitch = np.linalg.lstsq(B[keep], rows[keep, 5] - rows[keep, 3], rcond=None)[0]
    gmap = {'ok': True, 'problems': [], 'yaw': yaw, 'pitch': pitch, 'centres': centres,
            'rows': int(keep.sum()), 'dropped': int((~keep).sum()), 'head_range_deg': head_range,
            'head_term': float(yaw[2])}
    if not HEAD_TERM[0] <= yaw[2] <= HEAD_TERM[1]:
        gmap['ok'] = False
        gmap['problems'].append(f'the map\'s head term is {yaw[2]:.2f}, outside {HEAD_TERM[0]}-{HEAD_TERM[1]}')
    facing = float(np.median(rows[still, 2])) if still.any() else 0.0
    gmap['facing'] = (facing, float(np.median(rows[still, 3])) if still.any() else 0.0)
    eye = A[keep] @ yaw - (rows[keep, 2] - facing)
    gmap['eye_range_deg'] = float(np.max(np.abs(eye)))
    if len(check):
        got = np.column_stack([np.ones(len(check)), check[:, 0], check[:, 2]]) @ yaw
        gmap['turn_check'] = {'n': len(check), 'median_deg': float(np.median(np.abs(got - check[:, 4]))),
                              'head_range_deg': float(np.ptp(check[:, 2]))}
    return gmap


def apply_map(cam: dict[str, np.ndarray], gmap: dict) -> dict[str, np.ndarray]:
    ex, ey = iris(cam, gmap['centres'])
    gaze_yaw = gmap['yaw'][0] + gmap['yaw'][1] * ex + gmap['yaw'][2] * cam['head_yaw']
    gaze_pitch = gmap['pitch'][0] + gmap['pitch'][1] * ey + cam['head_pitch']
    head_yaw = cam['head_yaw'] - gmap['facing'][0]
    return {'gaze_yaw': gaze_yaw, 'gaze_pitch': gaze_pitch, 'head_yaw': head_yaw,
            'head_pitch': cam['head_pitch'] - gmap['facing'][1], 'eye_yaw': gaze_yaw - head_yaw}


def check_error(s: Session, gmap: dict, gaze: dict, distance: float) -> dict:
    """Degrees of error on the check dots, which the fit never saw."""
    good, t = good_frames(s.cam), s.cam['t']
    both = np.column_stack([gaze['gaze_yaw'], gaze['gaze_pitch']])
    out = {}
    for name in CHECK_PHASES:
        err, horizontal = [], []
        for dot in s.dots(name):
            sel = good & (t >= dot['start'] + SETTLE_S) & (t < dot['end'])
            if sel.sum() < 5:
                continue
            got = np.median(both[sel], axis=0) - np.array(dot_deg(s, dot, distance))
            err.append(float(np.linalg.norm(got)))
            horizontal.append(float(got[0]))
        if err:
            out[name] = {'n': len(err), 'median_deg': float(np.median(err)),
                         'horizontal_mae_deg': float(np.mean(np.abs(horizontal))),
                         'horizontal_bias_deg': float(np.mean(horizontal))}
    return out


# -- usable labels and eye movements -----------------------------------------------------------
def label_quality(cam: dict[str, np.ndarray], gmap: dict, gaze: dict) -> np.ndarray:
    """Per frame, 0 when it can label gaze, else the first reason in REASONS that it cannot."""
    code = np.zeros(cam['t'].size, int)
    with np.errstate(invalid='ignore'):
        tests = [cam['face'] > 0, good_frames(cam),
                 (np.abs(gaze['head_yaw']) <= MAX_HEAD_YAW) & (np.abs(gaze['head_pitch']) <= MAX_HEAD_PITCH),
                 np.fmax(cam['ew_l'], cam['ew_r']) >= MIN_EYE_PX,
                 np.abs(gaze['eye_yaw']) <= gmap['eye_range_deg'] + EYE_RANGE_MARGIN]
    for reason, ok in enumerate(tests, start=1):
        code[(code == 0) & ~ok] = reason
    return code


def eye_moves(t: np.ndarray, gaze: dict, usable: np.ndarray) -> np.ndarray:
    """Changes of eye-in-head of MOVE_DEG or more: median over 0.05-0.2 s after against 0.2-0.05 s
    before, the largest per 0.3 s. Rows: t, eye, gaze and head change (deg), 1 shift / 0 reflex."""
    t = t[usable]
    eye, g, head = gaze['eye_yaw'][usable], gaze['gaze_yaw'][usable], gaze['head_yaw'][usable]
    if t.size < 10:
        return np.zeros((0, 5))
    edges = [np.searchsorted(t, t + d) for d in (-0.2, -0.05, 0.05, 0.2)]
    change = np.full((t.size, 3), np.nan)
    for i in range(t.size):
        a, b, c, d = edges[0][i], edges[1][i], edges[2][i], edges[3][i]
        if b - a >= 2 and d - c >= 2:
            change[i] = [np.median(x[c:d]) - np.median(x[a:b]) for x in (eye, g, head)]
    big = np.flatnonzero(np.abs(change[:, 0]) >= MOVE_DEG)
    taken: list[int] = []
    for i in big[np.argsort(-np.abs(change[big, 0]))]:
        if all(abs(t[i] - t[j]) >= 0.3 for j in taken):
            taken.append(i)
    taken.sort()
    rows = [[t[i], *change[i], float(abs(change[i, 1]) >= 0.5 * abs(change[i, 0]))] for i in taken]
    return np.array(rows).reshape(-1, 5)


# -- clock sync --------------------------------------------------------------------------------
def forehead(eeg: dict[str, np.ndarray], fs: float = 256.0) -> np.ndarray:
    """Forehead minus ears, zero-phase so the filter cannot shift a blink's time."""
    e = (filled(eeg['AF7']) + filled(eeg['AF8'])) / 2 - (filled(eeg['TP9']) + filled(eeg['TP10'])) / 2
    return signal.sosfiltfilt(signal.butter(2, (0.5, 15.0), btype='bandpass', fs=fs, output='sos'), e)


def _lag(x: np.ndarray, y: np.ndarray, hz: float, search_s: float, signed: bool = False) -> tuple[float, float]:
    """The lag that moves x onto y, seconds, and the correlation there (the largest either sign when signed)."""
    x, y = x - x.mean(), y - y.mean()
    corr = signal.correlate(y, x, mode='full', method='fft') / max(np.sqrt((x @ x) * (y @ y)), 1e-12)
    lags = signal.correlation_lags(y.size, x.size, mode='full')
    score = np.abs(corr) if signed else corr
    i = int(np.argmax(np.where(np.abs(lags) <= search_s * hz, score, -np.inf)))
    frac = 0.0
    if 0 < i < corr.size - 1:  # to a fraction of a sample
        a, b, c = score[i - 1], score[i], score[i + 1]
        if a - 2 * b + c < 0:
            frac = 0.5 * (a - c) / (a - 2 * b + c)
    return float((lags[i] + frac) / hz), float(corr[i])


def webcam_blinks(cam: dict[str, np.ndarray]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Lid closure per frame, and its brief deep dips. Looking down lowers the lids too, but for longer."""
    t = cam['t']
    ear = (cam['ear_l'] + cam['ear_r']) / 2
    seen = (cam['face'] > 0) & np.isfinite(ear)
    if seen.sum() < 30:
        return t, np.zeros(t.size), np.zeros(0)
    closure = np.where(seen, 1 - ear / np.median(ear[seen]), 0.0)
    fps = (t.size - 1) / (t[-1] - t[0])
    peaks = signal.find_peaks(closure, height=0.45, prominence=0.3, distance=max(1, int(0.3 * fps)),
                              width=(None, 0.4 * fps))[0]
    return t, closure, t[peaks]


def sync_session(s: Session) -> dict:
    """Webcam-to-Muse offset from natural blinks across the session, in bins so drift is followed."""
    t_cam, closure, blinks = webcam_blinks(s.cam)
    te = s.eeg['t']
    spike = np.abs(forehead(s.eeg))
    out = {'ok': False, 'blinks': int(blinks.size), 'matched': 0, 'points': []}
    a, b = max(t_cam[0], te[0]), min(t_cam[-1], te[-1])
    if b - a < 30 or blinks.size < MIN_SYNC_BLINKS:
        out['why'] = f'{blinks.size} webcam blinks'
        return out
    hz = 100.0
    grid = np.arange(a, b, 1 / hz)
    x = np.interp(grid, t_cam, closure)
    y = np.convolve(np.interp(grid, te, spike), np.ones(5) / 5, mode='same')
    rough, r = _lag(x, y, hz, 1.5)
    found = []
    for tb in blinks:
        lo, hi = np.searchsorted(te, (tb + rough - 0.25, tb + rough + 0.25))
        if hi > lo:
            k = lo + int(np.argmax(spike[lo:hi]))
            if spike[k] >= MIN_SPIKE_UV:
                found.append((tb, te[k] - tb))
    out.update(matched=len(found), r=r, rough_s=rough)
    if len(found) < MIN_SYNC_BLINKS:
        out['why'] = f'{len(found)} of {blinks.size} blinks matched'
        return out
    f = np.array(found)
    bins = np.floor((f[:, 0] - f[0, 0]) / SYNC_BIN_S)
    points = [(float(np.median(f[bins == k, 0])), float(np.median(f[bins == k, 1])))
              for k in np.unique(bins) if np.sum(bins == k) >= 3]
    if not points:
        points = [(float(np.median(f[:, 0])), float(np.median(f[:, 1])))]
    expected = np.interp(f[:, 0], [p[0] for p in points], [p[1] for p in points])
    spread = 1.4826 * float(np.median(np.abs(f[:, 1] - expected)))
    drift = float(np.polyfit(f[:, 0], f[:, 1], 1)[0]) * 60 if np.ptp(f[:, 0]) > 60 else 0.0
    share = len(found) / blinks.size
    out.update(offset_s=float(np.median(f[:, 1])), spread_s=spread, share=share, drift_s_per_min=drift,
               points=points, span_min=float(np.ptp(f[:, 0]) / 60))
    out['ok'] = share >= MIN_SYNC_MATCHED and spread <= MAX_SYNC_SPREAD_S
    if not out['ok']:
        out['why'] = f'blinks agree to {spread * 1000:.0f} ms and {share:.0%} matched'
    return out


def to_muse_clock(t: np.ndarray, sync: dict) -> np.ndarray:
    """Webcam time on the Muse's clock: the offset follows the blinks, held flat beyond the ends."""
    points = sync['points']
    if not points:
        return t
    return t + np.interp(t, [p[0] for p in points], [p[1] for p in points])


# -- head motion, shared with the scoring ------------------------------------------------------
def yaw_rate(s: Session, hz: float = 52.0) -> np.ndarray:
    """Head turn about the vertical, deg/s: the gyro projected on gravity, so it does not depend on
    how the headset sits, and it carries over to another IMU on another mount. The gyro's bias
    comes from the head-still dots. Causal. Rightward positive for a right-handed sensor frame;
    software/utilities/score_webcam_gaze.py fits every weight, so nothing relies on that sign."""
    t = s.imu['t']
    acc = np.column_stack([filled(s.imu[k]) for k in ('accel_x', 'accel_y', 'accel_z')])
    gyr = np.column_stack([filled(s.imu[k]) for k in ('gyro_x', 'gyro_y', 'gyro_z')])
    span = s.phase('dots_still')
    still = (t >= span[0]) & (t < span[1]) if span else np.ones(t.size, bool)
    still = still if still.sum() >= 20 else np.ones(t.size, bool)
    a = 1 / hz  # gravity over about a second, so that turning does not move it
    down = signal.lfilter([a], [1, a - 1], acc, axis=0, zi=(1 - a) * acc[:1])[0]
    down /= np.linalg.norm(down, axis=1, keepdims=True)
    return -np.sum((gyr - np.median(gyr[still], axis=0)) * down, axis=1)


def gyro_check(s: Session, t_muse: np.ndarray, head_yaw: np.ndarray, usable: np.ndarray, hz: float = 50.0) -> dict | None:
    """Independent check on sync and on head yaw: webcam head-turn speed against the gyro. Signed:
    the webcam's sign was checked on images, the Muse gyro's handedness was not."""
    spans = [p for p in (s.phase('head_turn'), s.phase('free')) if p]
    if not spans or usable.sum() < 50:
        return None
    w, tw = yaw_rate(s), s.imu['t']
    tg, yaw = t_muse[usable], head_yaw[usable]
    xs, ys, seen = [], [], []
    for a, b in spans:
        grid = np.arange(a, b, 1 / hz)
        pos = np.convolve(np.interp(grid, tg, yaw), np.ones(5) / 5, mode='same')
        rate = np.gradient(pos) * hz
        near = np.abs(grid - tg[np.clip(np.searchsorted(tg, grid), 0, tg.size - 1)]) <= 0.2
        near &= np.convolve(near, np.ones(9), mode='same') >= 9  # and not at the edge of a gap
        rate[~near] = 0.0
        xs.append(rate)
        ys.append(np.interp(grid, tw, w))
        seen.append(near)
    x, y, seen = np.concatenate(xs), np.concatenate(ys), np.concatenate(seen)
    if np.std(x) < 1 or np.std(y) < 1:
        return None
    lag, r = _lag(x, y, hz, 0.75, signed=True)
    n = int(round(lag * hz))
    x2, ok = np.roll(x, n), np.roll(seen, n) & seen  # the gain only where the webcam saw the head
    return {'residual_ms': lag * 1000, 'r': r, 'gain': float((x2[ok] @ y[ok]) / max(y[ok] @ y[ok], 1e-9))}


# -- one session, start to finish --------------------------------------------------------------
def analyse(s: Session, write: bool = True) -> dict:
    """Calibration, sync, usable labels and eye movements. Writes gaze.csv and eye_moves.csv."""
    q: dict = {'name': s.name, 'dir': s.dir}
    t = s.cam['t']
    span = (t[-1] - t[0]) if t.size > 1 else 0.0
    q['fps'] = (t.size - 1) / span if span else 0.0
    q['face_share'] = float(np.mean(s.cam['face'] > 0)) if t.size else 0.0
    distance, source = distance_mm(s)
    q['distance_mm'], q['distance_source'] = distance, source
    problems = [f'calibration phase {n} missing or cut short' for n in CALIBRATION if not s.complete(n)]
    if not s.phase('free'):
        problems.append('no free part')
    gmap = fit_gaze_map(s, distance)
    q['map'] = gmap
    problems += gmap['problems']
    q['sync'] = sync_session(s)
    if not q['sync']['ok']:
        problems.append(f"blink sync failed ({q['sync'].get('why', '')})")
    q['check'] = {}
    if gmap['ok']:
        gaze = apply_map(s.cam, gmap)
        q.update(gaze)
        q['check'] = check_error(s, gmap, gaze, distance)
        q['t_muse'] = to_muse_clock(t, q['sync'])
        q['reason'] = label_quality(s.cam, gmap, gaze)
        q['usable'] = q['reason'] == 0
        q['moves'] = eye_moves(q['t_muse'], gaze, q['usable'])
        q['gyro'] = gyro_check(s, q['t_muse'], gaze['head_yaw'], q['usable'])
        free = s.phase('free')
        if free:
            sel = (q['t_muse'] >= free[0]) & (q['t_muse'] < free[1])
            q['free_min'] = (free[1] - free[0]) / 60
            q['usable_share'] = float(np.mean(q['usable'][sel])) if sel.any() else 0.0
            q['reasons'] = {REASONS[k]: float(np.mean(q['reason'][sel] == k)) for k in range(1, len(REASONS))}
        if write:
            with open(os.path.join(s.dir, 'gaze.csv'), 'w', newline='') as f:
                out = csv.writer(f)
                out.writerow(['t', 't_webcam', 'usable', 'reason', 'gaze_yaw', 'gaze_pitch', 'eye_yaw', 'head_yaw'])
                for row in zip(q['t_muse'], t, q['usable'].astype(int), q['reason'], gaze['gaze_yaw'],
                               gaze['gaze_pitch'], gaze['eye_yaw'], gaze['head_yaw']):
                    out.writerow([f'{row[0]:.6f}', f'{row[1]:.6f}', row[2], row[3], *(f'{v:.3f}' for v in row[4:])])
            with open(os.path.join(s.dir, 'eye_moves.csv'), 'w', newline='') as f:
                out = csv.writer(f)
                out.writerow(['t', 'eye_deg', 'gaze_deg', 'head_deg', 'kind'])
                for m in q['moves']:
                    out.writerow([f'{m[0]:.6f}', f'{m[1]:.2f}', f'{m[2]:.2f}', f'{m[3]:.2f}', 'shift' if m[4] else 'reflex'])
    errors = [c['median_deg'] for c in q['check'].values()]
    q['check_deg'] = float(np.mean(errors)) if errors else math.nan
    if gmap['ok'] and not errors:
        problems.append('no check dots')
    elif errors and q['check_deg'] > MAX_CHECK_ERROR_DEG:
        problems.append(f"check dots {q['check_deg']:.1f} deg off (limit {MAX_CHECK_ERROR_DEG:.0f})")
    turn = gmap.get('turn_check')
    if turn and turn['median_deg'] > MAX_CHECK_ERROR_DEG:
        problems.append(f"head-turn check {turn['median_deg']:.1f} deg off (limit {MAX_CHECK_ERROR_DEG:.0f})")
    q['problems'] = problems
    return q


def report(q: dict) -> str:
    lines = [f"{q['name']}: webcam {q['fps']:.1f} frames/s, face in {q['face_share']:.0%} of them, "
             f"{q['distance_mm'] / 10:.0f} cm from the screen ({q['distance_source']})"]
    m = q['map']
    if m['ok']:
        lines.append(f"  gaze map: {m['rows']} rows fitted, {m['dropped']} dropped; head term {m['head_term']:.2f} "
                     f"over {m['head_range_deg']:.0f} deg of head turn; eye range seen +-{m['eye_range_deg']:.0f} deg")
    for name, c in q['check'].items():
        lines.append(f"  calibration error, {c['n']} check dots the fit never saw ({name}): median {c['median_deg']:.1f} deg, "
                     f"horizontal {c['horizontal_mae_deg']:.1f} deg (bias {c['horizontal_bias_deg']:+.1f})")
    if 'check_end' not in q['check'] and m['ok']:
        lines.append('  no end check (stopped with Ctrl-C or by the clock): whether the calibration drifted is unknown')
    if m.get('turn_check'):
        tc = m['turn_check']
        lines.append(f"  head-turn check, {tc['n']} unfitted moments over {tc['head_range_deg']:.0f} deg of head turn: "
                     f"gaze held to {tc['median_deg']:.1f} deg (median)")
    sy = q['sync']
    if sy.get('offset_s') is not None:
        lines.append(f"  sync offset, webcam to Muse: {sy['offset_s'] * 1000:+.0f} ms from {sy['matched']} of {sy['blinks']} "
                     f"natural blinks over {sy['span_min']:.0f} min; blinks agree to {sy['spread_s'] * 1000:.0f} ms; "
                     f"drift {sy['drift_s_per_min'] * 1000:+.1f} ms/min")
    g = q.get('gyro')
    if g:
        lines.append(f"  gyro check: head turns sit {g['residual_ms']:+.0f} ms from the blink sync; webcam head yaw = "
                     f"{g['gain']:+.2f} x gyro (correlation {g['r']:+.2f}; negative means the Muse gyro is left-handed "
                     f"or the webcam's sign is wrong)")
    if 'usable_share' in q:
        why = ', '.join(f'{k} {v:.0%}' for k, v in q['reasons'].items() if v >= 0.005)
        lines.append(f"  usable gaze labels: {q['usable_share']:.0%} of {q['free_min']:.1f} min uncued"
                     + (f"; left out: {why}" if why else ''))
        moves = q['moves']
        if len(moves):
            lines.append(f"  eye movements seen by the webcam: {int(moves[:, 4].sum())} gaze shifts, "
                         f"{int(len(moves) - moves[:, 4].sum())} reflex moves (eye_moves.csv)")
    lines += [f'  NOT USABLE: {p}' for p in q['problems']]
    return '\n'.join(lines)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--check', action='store_true', help='check the camera and the face tracking, record nothing')
    p.add_argument('--out', help='directory to write webcam.csv into')
    p.add_argument('--seconds', type=float, default=60.0)
    p.add_argument('--camera', type=int, default=0)
    p.add_argument('--save-video', action='store_true', help='also keep the video, webcam.mp4 (off by default)')
    args = p.parse_args()
    if not args.check and not args.out:
        p.error('give --check or --out')
    cap = open_camera(args.camera)
    estimator = FaceGaze()
    preflight(cap, estimator)
    if args.check:
        print('ok')
        return
    os.makedirs(args.out, exist_ok=True)
    capture = Capture(cap, estimator, args.out, args.save_video)
    capture.start()
    time.sleep(args.seconds)
    capture.stop()
    print(f'{capture.frames} frames in {os.path.join(args.out, "webcam.csv")}')


if __name__ == '__main__':
    main()
