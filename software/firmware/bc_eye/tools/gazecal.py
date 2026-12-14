#!/usr/bin/env python3
"""Record webcam iris position and CH7 EOG together, then fit the gaze constants.

    ./.venv/bin/python tools/gazecal.py 60

Look around naturally - left, right, centre, wherever. No cues, no timed blocks: the
webcam supplies continuous ground truth, so every moment is labelled.

Why this exists: every gaze constant was previously chosen by sweeping parameters against
a CUED capture, which contains nothing but deliberate full-extent saccades. That cannot
show how the estimator behaves on small movements or while sitting still - and the
constants fitted that way behaved badly in use, twice. Ground truth fixes the measurement
instead of the estimator.

Head pose is removed, not ignored: the iris moves across the image whenever the head
moves, which has nothing to do with gaze. What is tracked is the iris centre's position
BETWEEN THE EYE CORNERS, normalised by socket width, which is invariant to head position
and to distance from the camera.

MUST BE RUN FROM A REAL TERMINAL. macOS grants camera access to the terminal app, and
ffmpeg otherwise hangs with no error - the same constraint blink_capture.py documents.
Frames are recorded to a file by ffmpeg and analysed afterwards rather than grabbed live,
because cv2.VideoCapture(0) does not get camera permission this way (it returns a closed
device with no error).
"""
import fcntl
import glob
import os
import struct
import subprocess
import sys
import termios
import time

import cv2
import numpy as np
import mediapipe as mp
from mediapipe.tasks import python as mpy
from mediapipe.tasks.python import vision

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, "models", "face_landmarker.task")
# data/capture, where every capture has lived since the tree was restructured on
# 2026-12-06. fit.py reads from the same place (fit.CAPTURE).
OUT = os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "data", "capture"))
W, H, FPS = 1280, 720, 30

# MediaPipe face-mesh indices; the iris points exist only on the 478-landmark model.
L_IRIS, R_IRIS = 468, 473
L_IN, L_OUT = 133, 33        # subject's left eye: inner corner, outer corner
R_IN, R_OUT = 362, 263
# Eyelid points for the eye-aspect ratio: two vertical pairs per eye, divided by the
# corner-to-corner width. EAR collapses toward zero as the lid closes, which is the
# standard way to find a blink in video and gives per-blink TRUTH - something the EEG
# captures cannot supply, since their labels are eyes-open vs eyes-closed blocks, not
# individual blinks.
L_LID = ((159, 145), (158, 153))
R_LID = ((386, 374), (385, 380))
# A blink is EAR dropping below this fraction of its own median. 0.60 on the validation
# video gives 26.7 blinks/min; looser thresholds climb to 45/min, which is implausible.
# This number matters: scoring the EOG detector against a "10-25/min is normal" rule of
# thumb instead of real blinks made a detector that missed HALF of a 27/min blinker look
# like an 8% false rate.
EAR_BLINK_FRAC = 0.60
# Minimum gap between two webcam blinks. A blink lasts ~300 ms, which is ~9 frames at
# 30 fps, so a 0.25 s refractory counts one blink twice - it reported 46/min where the
# true rate is 32/min, and fitting the EOG threshold to that inflated target would have
# been worse than not measuring at all. The same mistake, in the same shape, as the one
# already fixed in the EOG blink detector.
EAR_REFRACTORY_S = 0.5


def serial_open(required=True):
    """The board, or None. The camera half is useful on its own - it is how you check
    the tracker works at all, and it needs no hardware."""
    port = sorted(glob.glob("/dev/cu.usbmodem*"))
    if not port:
        if required:
            sys.exit("  no board on USB")
        print("  no board on USB - recording camera only")
        return None
    fd = os.open(port[0], os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    a = termios.tcgetattr(fd)
    a[0] = a[1] = a[3] = 0
    a[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
    a[4] = a[5] = termios.B115200
    a[6] = list(a[6])
    a[6][termios.VMIN] = 0
    a[6][termios.VTIME] = 0
    termios.tcsetattr(fd, termios.TCSANOW, a)
    fcntl.ioctl(fd, 0x8004746D, struct.pack("I", 0x002 | 0x004))
    time.sleep(0.4)
    while True:
        try:
            if not os.read(fd, 4096):
                break
        except OSError:
            break
    return fd


def record(fd, secs, video):
    """Start ffmpeg, wait for a real frame, then stream the ADC. Returns the samples.

    With fd None it just records the video, which is the camera-only path."""
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
           "-f", "avfoundation", "-pixel_format", "uyvy422",
           "-framerate", str(FPS), "-video_size", f"{W}x{H}", "-i", "0",
           "-t", str(secs + 3),
           "-c:v", "libx264", "-preset", "ultrafast", "-crf", "20",
           "-pix_fmt", "yuv420p", video]
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    # ffmpeg opens the camera lazily, so "Popen returned" is not "a frame was taken".
    # Wait for the file to actually contain something and use that instant as t0.
    t0 = None
    deadline = time.time() + 25
    while time.time() < deadline:
        if proc.poll() is not None:
            sys.exit("ffmpeg exited early:\n"
                     + proc.stderr.read().decode("utf-8", "replace"))
        if os.path.exists(video) and os.path.getsize(video) > 8192:
            t0 = time.time()
            break
        time.sleep(0.01)
    if t0 is None:
        proc.kill()
        sys.exit("  no frames within 25 s - grant this terminal camera access in\n"
                 "  System Settings > Privacy & Security > Camera, then rerun.")

    print(f"  camera rolling. Look around naturally for {secs} s.")
    if fd is None:
        proc.wait(timeout=secs + 30)
        return [], 0.0
    os.write(fd, f"raw {int(secs)} 0\n".encode())
    rows, buf, scales, t0_eeg = [], b"", None, None
    end = time.time() + secs + 8
    while time.time() < end:
        try:
            chunk = os.read(fd, 8192)
        except OSError:
            chunk = b""
        if not chunk:
            time.sleep(0.002)
            continue
        buf += chunk
        while b"\n" in buf:
            line, buf = buf.split(b"\n", 1)
            t = line.decode("utf-8", "replace").strip()
            if t.startswith("raw begin"):
                t0_eeg = time.time()
            elif t.startswith("raw scale"):
                scales = [float(x) for x in t.split()[2:]]
            elif t.startswith("raw end"):
                end = 0
            elif "," in t and not t.startswith(("raw", "imu")):
                f = t.split(",")
                if len(f) >= 9 and scales:
                    try:
                        rows.append((int(f[7]) * scales[6], int(f[2]) * scales[1]))
                    except ValueError:
                        pass
        if end == 0:
            break
    proc.wait(timeout=20)
    # Samples are evenly spaced at the ADC rate; t0_eeg anchors them to the host clock,
    # and t0 anchors frame 0. The offset between the two is what aligns the streams.
    return rows, (t0_eeg or t0) - t0


def iris_track(video):
    """Iris position between the eye corners, per frame. None where no face was found."""
    # Default confidences. Loosening them to 0.2 was tried and measured WORSE - 33% of
    # frames yielded a face against 52% at the defaults - most likely because a low
    # tracking confidence lets the tracker persist with a bad fit instead of
    # re-detecting. The detection rate is a framing and lighting problem, not a
    # threshold one.
    lm = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
        base_options=mpy.BaseOptions(model_asset_path=MODEL),
        running_mode=vision.RunningMode.VIDEO, num_faces=1))
    cap = cv2.VideoCapture(video)
    out, i = [], 0
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        rgb = cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)
        res = lm.detect_for_video(
            mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), int(i * 1000 / FPS))
        val, ear = None, None
        if res.face_landmarks:
            p = res.face_landmarks[0]
            if len(p) > R_IRIS:
                def rel(iris, inner, outer):
                    span = p[outer].x - p[inner].x
                    return None if abs(span) < 1e-6 else (p[iris].x - p[inner].x) / span
                a, b = rel(L_IRIS, L_IN, L_OUT), rel(R_IRIS, R_IN, R_OUT)
                if a is not None and b is not None:
                    val = (a + b) / 2.0

                def ear_of(lid, inner, outer):
                    w = ((p[outer].x - p[inner].x) ** 2
                         + (p[outer].y - p[inner].y) ** 2) ** 0.5
                    if w < 1e-6:
                        return None
                    hs = []
                    for up, dn in lid:
                        hs.append((((p[up].x - p[dn].x) ** 2
                                    + (p[up].y - p[dn].y) ** 2) ** 0.5))
                    return sum(hs) / (2.0 * w)
                e1, e2 = ear_of(L_LID, L_IN, L_OUT), ear_of(R_LID, R_IN, R_OUT)
                if e1 is not None and e2 is not None:
                    ear = (e1 + e2) / 2.0
        out.append((val, ear))
        i += 1
        if i % 60 == 0:
            print(f"\r  analysing frame {i}...", end="", flush=True)
    cap.release()
    lm.close()
    print()
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    cam_only = "--camera-only" in sys.argv[1:]
    secs = min(int(args[0]) if args else 60, 120)
    os.makedirs(OUT, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    video = os.path.join(OUT, f"gazecal-{stamp}.mp4")

    fd = serial_open(required=not cam_only)
    samples, offset = record(fd, secs, video)
    if fd is not None:
        os.close(fd)
        print(f"  {len(samples)} eeg samples, eeg started {offset:+.2f} s after frame 0")
        if len(samples) < 1000:
            sys.exit("  not enough eeg - is the board streaming?")

    tracked = iris_track(video)
    iris = [v for v, _ in tracked]
    ears = [e for _, e in tracked]
    found = sum(1 for v in iris if v is not None)
    print(f"  {len(iris)} frames, face found in {found} ({100*found/max(len(iris),1):.0f}%)")
    if found < 30:
        sys.exit("  almost no face found - check framing and lighting")

    if not samples:
        # Camera-only: report how well the tracker itself works, which is the thing
        # being checked when there is no board to pair it with.
        vals = [v for v in iris if v is not None]
        a = np.array(vals)
        print(f"\n  iris position between the eye corners, {len(a)} frames")
        print(f"    range   {a.min():.3f} to {a.max():.3f}")
        print(f"    p5-p95  {np.percentile(a,5):.3f} to {np.percentile(a,95):.3f}"
              f"   (travel {np.percentile(a,95)-np.percentile(a,5):.3f})")
        print(f"    median  {np.median(a):.3f}   sd {a.std():.3f}")
        # Frame-to-frame jitter says whether the tracker is steady enough to be truth.
        d = np.abs(np.diff(a))
        print(f"    frame-to-frame change: median {np.median(d):.4f}, p95 "
              f"{np.percentile(d,95):.4f}")
        print(f"\n  a still eye should jitter well under 0.01; a full left-right look")
        print(f"  should span 0.2 or more. video: {video}")
        return video

    fs = len(samples) / secs
    ch7 = np.array([s[0] for s in samples])
    ch2 = np.array([s[1] for s in samples])
    path = os.path.join(OUT, f"gazecal-{stamp}.csv")
    n = 0
    with open(path, "w") as fh:
        fh.write("t_s,iris_rel,ear,ch7_uv,ch2_uv\n")
        for i, v in enumerate(iris):
            if v is None or ears[i] is None:
                continue
            t = i / FPS                      # time of this frame, from frame 0
            k = int((t - offset) * fs)       # the sample at that instant
            lo, hi = max(0, k - int(fs * 0.05)), min(len(ch7), k + int(fs * 0.05))
            if hi - lo < 5:
                continue
            fh.write(f"{t:.3f},{v:.5f},{ears[i]:.5f},{np.median(ch7[lo:hi]):.2f},"
                     f"{np.median(ch2[lo:hi]):.2f}\n")
            n += 1
    print(f"  {n} aligned rows -> {path}")

    # The aligned CSV above holds CH2 MEDIAN-FILTERED to frame rate, which is fine for
    # correlating slow signals but destroys the 300 ms transient a blink detector works
    # on. Dump the raw samples beside it so the detector can be fitted against the
    # webcam truth rather than against a rule of thumb about blink rates.
    # t_s is on the VIDEO's clock, the same one the aligned file and its blink truth
    # use, so fit.py can lay these samples against the camera. Until 2026-12-14 this
    # wrote a bare sample number and the fitter could not use it.
    raw = os.path.join(OUT, f"gazecal-{stamp}-raw.csv")
    with open(raw, "w") as fh:
        fh.write("t_s,ch2_uv,ch7_uv\n")
        for i in range(len(ch2)):
            fh.write(f"{offset + i / fs:.4f},{ch2[i]:.2f},{ch7[i]:.2f}\n")
    print(f"  {len(ch2)} raw samples at {fs:.1f} Hz, offset {offset:+.2f} s -> {raw}")

    rows = [l.split(",") for l in open(path).read().splitlines()[1:]]
    ir = np.array([float(r[1]) for r in rows])
    ea = np.array([float(r[2]) for r in rows])
    e7 = np.array([float(r[3]) for r in rows])
    # Blinks from the video: EAR dipping well below its own median.
    base = float(np.median(ea))
    dips, last = [], -99.0
    for i, r in enumerate(rows):
        t = float(r[0])
        if ea[i] < base * EAR_BLINK_FRAC and t - last > EAR_REFRACTORY_S:
            dips.append(t); last = t
    dur = float(rows[-1][0]) - float(rows[0][0])
    print(f"\n  webcam blinks: {len(dips)} in {dur:.0f} s = "
          f"{len(dips)/(dur/60):.1f}/min   (EAR median {base:.3f})")
    print(f"\n  iris travel: {ir.min():.3f} to {ir.max():.3f} "
          f"(p5 {np.percentile(ir,5):.3f}, p95 {np.percentile(ir,95):.3f})")
    print(f"  CH7 range:   {e7.min():+.0f} to {e7.max():+.0f} uV")
    if ir.std() < 0.02:
        print("\n  the iris barely moved - look further left and right next time")
    else:
        print(f"\n  correlation, iris against CH7: {np.corrcoef(ir, e7)[0,1]:+.2f}")
        print("  (the sign only says which way the electrodes are wired)")
    return path


if __name__ == "__main__":
    main()
