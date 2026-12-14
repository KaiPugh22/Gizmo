#!/usr/bin/env python3
"""Record CH1 and the webcam together, label blinks from the video, and blink-lock average.

Why this exists: a blink is one slow deflection of a few hundred microvolts lasting about
300 ms. `stream` reports an RMS over seconds, which smears it into the contact noise - the
2026-12-02 attempt could not separate a blinking block from a still one. Averaging N blinks
aligned on their onsets lifts the signal out by sqrt(N), so 20 blinks is about 4.5x, which
is the difference between "inconclusive" and an answer.

Labels come from the webcam rather than from cues, so you blink when you blink and carry on.

MUST be run from Terminal.app, not from an agent's sandbox: the camera needs a TCC grant
that only a real terminal can hold, and ffmpeg otherwise hangs with no error. macOS will
prompt for camera access the first time.

    python3 tools/blink_capture.py [seconds]   # default 60, waits for contact
    python3 tools/blink_capture.py contact     # the meter alone, no recording
    python3 tools/blink_capture.py blocks [n]  # still/blink blocks, no camera
    python3 tools/blink_capture.py camcheck    # 3 s: can it find your face?
    python3 tools/blink_capture.py shake [tag] # still vs moving, counts transients
    python3 tools/blink_capture.py reading     # a full reading, spoken aloud
    python3 tools/blink_capture.py eyes [secs] # detect eyes closed for 5 s
    python3 tools/blink_capture.py eyecal [n]  # labelled open/closed, for tuning
    python3 tools/blink_capture.py gaze [n]    # left/right gaze on CH7
    python3 tools/blink_capture.py vgaze [n]   # up/down gaze on CH2
    python3 tools/blink_capture.py vpair [n]   # up/down, derived CH2-CH4
    python3 tools/blink_capture.py alpha [n] [ch]  # eyes open/closed, 8-13 Hz

Writes the raw capture and a PNG next to each other in the scratch directory it prints.
"""
import glob
import os
import subprocess
import sys
import time

import numpy as np

# opencv lives in the project venv (the system Python is PEP 668 externally managed and is
# not ours to install into). Re-exec there rather than making the caller remember a path.
try:
    import cv2
except ImportError:  # pragma: no cover
    # Guard with an env var, not by comparing interpreter paths: .venv/bin/python is a
    # symlink chain that realpath() resolves all the way back to the system binary, so
    # "am I already in the venv?" answered yes from outside it and the re-exec never fired.
    _venv = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".venv",
                         "bin", "python")
    if os.path.exists(_venv) and not os.environ.get("BLINK_REEXEC"):
        os.environ["BLINK_REEXEC"] = "1"
        os.execve(_venv, [_venv] + sys.argv, os.environ)
    cv2 = None

# argv[1] may be a mode word (`blocks`, `contact`) rather than a duration, and this
# runs at import, before main() dispatches on it.
SECS = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 90
# data/capture, where every capture has lived since the tree was restructured on
# 2026-12-06. fit.py reads from the same place (fit.CAPTURE).
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "..", "..", "..", "..", "data", "capture"))
OUT = os.path.abspath(OUT)
# 720p H.264 rather than raw grayscale: raw at this size is 2.5 GB for 90 s, while
# x264 ultrafast is tens of MB and opencv streams it back frame by frame.
W, H, FPS = 1280, 720, 30
TIOCMSET, DTR, RTS = 0x8004746D, 0x002, 0x004

# Blink-locked window, seconds either side of the onset. Generous on purpose: the video and
# the serial stream are started a few tens of ms apart and ffmpeg's first write can lag, so
# the response may sit shifted inside the window rather than exactly at zero. A shifted but
# clean deflection still answers the question; the printed latency says how far off sync is.
PRE, POST = 0.6, 1.6
MIN_GAP_S = 0.25          # refractory: two peaks closer than this are one blink
PEAK_K = 4.0              # threshold at median + PEAK_K * MAD of the video motion signal


def open_port():
    port = sorted(glob.glob("/dev/cu.usbmodem*"))
    if not port:
        sys.exit("no /dev/cu.usbmodem* - is the board plugged in?")
    import fcntl
    import struct
    import termios
    fd = os.open(port[0], os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    a = termios.tcgetattr(fd)
    a[0] = a[1] = a[3] = 0
    a[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
    a[4] = a[5] = termios.B115200
    a[6] = list(a[6])
    a[6][termios.VMIN] = 0
    a[6][termios.VTIME] = 0
    termios.tcsetattr(fd, termios.TCSANOW, a)
    fcntl.ioctl(fd, TIOCMSET, struct.pack("I", DTR | RTS))
    time.sleep(0.4)
    return fd, port[0]


def send(fd, line, settle=0.8):
    os.write(fd, line.encode() + b"\n")
    time.sleep(settle)
    out = b""
    while True:
        try:
            chunk = os.read(fd, 4096)
        except OSError:
            break
        if not chunk:
            break
        out += chunk
    return out.decode("utf-8", "replace")


def burst(fd, secs=1, ch=1):
    """One second of a channel. Returns (offset_uv, ac_uv, railed_fraction) or None."""
    try:
        while os.read(fd, 8192):
            pass
    except OSError:
        pass
    os.write(fd, f"raw {secs} {ch}\n".encode())
    buf, vals, uv_per = b"", [], 0.134110
    gain = 4.0
    end = time.time() + secs + 4
    while time.time() < end:
        try:
            chunk = os.read(fd, 8192)
        except OSError:
            chunk = b""
        if not chunk:
            time.sleep(0.005)
            continue
        buf += chunk
        if b"raw end" in buf:
            break
    for line in buf.decode("utf-8", "replace").splitlines():
        line = line.strip()
        if line.startswith("raw begin"):
            for part in line.split()[2:]:
                if part.startswith("uv_per_count="):
                    uv_per = float(part.split("=", 1)[1])
                elif part.startswith("gain="):
                    gain = float(part.split("=", 1)[1])
        elif "," in line and not line.startswith("raw"):
            a, _, b = line.partition(",")
            try:
                vals.append(int(b))
            except ValueError:
                pass
    if len(vals) < 20:
        return None
    a = np.array(vals, dtype=np.float64) * uv_per
    full = 4.5e6 / gain
    return a.mean(), a.std(), float(np.mean(np.abs(a) > 0.9 * full))


# Judged on the number, not the firmware's label: `bias` prints IN CONTROL only under 5 %
# of swing, and good-enough recordings have started as high as 8 %. The runs that produced
# usable data began at 1.7 % (+42 mV) and 4.6 % (+115 mV); the one with 28 mV of noise sat
# at 18-27 %. 10 % is the line between those.
BIAS_OK_MV = 250.0

# Which channels drive the bias loop. 0x01 is CH1 alone; 0x03 adds CH2, which is better
# when both frontal electrodes are fitted - two real electrodes give the amplifier a
# sounder common-mode estimate than one. Set by --bias on the command line.
BIAS_MASK = [0x01]


def read_bias(fd):
    """BIASOUT in mV, and whether it is close enough to centre to bother recording."""
    out = send(fd, "bias", settle=1.0)
    mv = None
    for line in out.splitlines():
        if "BIASOUT" in line:
            for tok in line.split():
                t = tok.lstrip("+-")
                if tok[:1] in "+-" and t.replace(".", "", 1).isdigit():
                    mv = float(tok)
                    break
    return mv, (mv is not None and abs(mv) <= BIAS_OK_MV)


def wait_for_contact(fd, need=6, limit=240, ch=1):
    """Live contact meter. Returns once the bias loop has held control for `need` cycles.

    Positioning an electrode by running a 45 s capture and reading the wreckage afterwards
    wastes a minute a try. This gives the number that actually gates the measurement -
    BIASOUT - about every two seconds, so the electrode can be moved against live feedback
    until it goes green, and then records without being asked.
    """
    print("\n  Contact meter. Move the electrodes until it reads GOOD; recording starts by\n"
          "  itself once it holds. Ctrl-C to stop.\n")
    good = 0
    deadline = time.time() + limit
    while time.time() < deadline:
        mv, ok = read_bias(fd)
        st = burst(fd, 1, ch)
        if st is None:
            print("  no samples from the board")
            continue
        offset, ac, railed = st
        # Also require the channel itself to be quiet, and consistently so. Passing on
        # three good seconds let a run start that then spent two minutes between 43 uV and
        # 64 mV (2026-12-03). A single bad cycle resets the count to zero.
        good = good + 1 if (ok and railed < 0.02 and ac < 500.0) else 0
        tag = f"GOOD {good}/{need}" if good else "adjust"
        bias_txt = f"{mv:+7.1f} mV" if mv is not None else "   ?    "
        print(f"  BIASOUT {bias_txt} {'OK        ' if ok else 'too far   '} |"
              f"  CH{ch} offset {offset/1000:+8.1f} mV  ac {ac:9.1f} uV  railed {railed*100:3.0f} %"
              f"   {tag}")
        if good >= need:
            for n in (3, 2, 1):
                print(f"  starting in {n}...")
                time.sleep(1)
            return True
    print("\n  contact never held for long enough.")
    return False


def capture(fd, video_path):
    """Start ffmpeg, wait for real frames, then stream CH1."""
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
           "-f", "avfoundation", "-pixel_format", "uyvy422",
           "-framerate", str(FPS), "-video_size", "640x480", "-i", "0",
           "-t", str(SECS + 3),
           "-vf", f"format=gray,scale={W}:{H}",
           "-c:v", "libx264", "-preset", "ultrafast", "-crf", "20",
           "-pix_fmt", "yuv420p", video_path]
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    # ffmpeg opens the camera lazily and buffers, so "I called Popen" is not "a frame was
    # taken". Wait until the file actually contains a frame and use THAT as t0.
    t0_video = None
    deadline = time.time() + 25
    while time.time() < deadline:
        if proc.poll() is not None:
            sys.exit("ffmpeg exited early:\n" + proc.stderr.read().decode("utf-8", "replace"))
        if os.path.exists(video_path) and os.path.getsize(video_path) > 8192:
            t0_video = time.time()
            break
        time.sleep(0.01)
    if t0_video is None:
        proc.kill()
        sys.exit("no frames from the camera within 25 s - grant Terminal camera access "
                 "in System Settings > Privacy & Security > Camera, then rerun.")

    print(f"  camera rolling. Blink naturally for {SECS} s - no need to count or time it.")
    os.write(fd, f"raw {SECS} 1\n".encode())

    rows, meta, buf, t0_eeg = [], {}, b"", None
    end = time.time() + SECS + 8
    while time.time() < end:
        try:
            chunk = os.read(fd, 8192)
        except OSError:
            chunk = b""
        if not chunk:
            time.sleep(0.005)
            continue
        buf += chunk
        while b"\n" in buf:
            line, buf = buf.split(b"\n", 1)
            text = line.decode("utf-8", "replace").strip()
            if text.startswith("raw begin"):
                t0_eeg = time.time()
                for part in text.split()[2:]:
                    if "=" in part:
                        k, v = part.split("=", 1)
                        meta[k] = float(v)
            elif text.startswith("raw end"):
                for part in text.split()[2:]:
                    if "=" in part:
                        k, v = part.split("=", 1)
                        meta[k] = float(v)
                end = 0
                break
            elif "," in text:
                a, _, b = text.partition(",")
                try:
                    rows.append((int(a), int(b)))
                except ValueError:
                    pass
        if end == 0:
            break
    proc.wait(timeout=20)
    return t0_video, t0_eeg, time.time(), rows, meta


SHEET_PATH = [None]


def read_frames(path, every=1, limit=None):
    """Yield (index, grayscale frame) from an H.264 file, without loading it all."""
    cap = cv2.VideoCapture(path)
    i = kept = 0
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        if i % every == 0:
            yield i, (fr if fr.ndim == 2 else cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY))
            kept += 1
            if limit and kept >= limit:
                break
        i += 1
    cap.release()


def frame_count(path):
    cap = cv2.VideoCapture(path)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cap.release()
    return n


def find_eye_roi(path):
    """Locate the eye band with a face cascade, from the frames where a face is found.

    The previous version took the highest-variance pixels over the whole clip. With someone
    adjusting an electrode that is their hand; with a lamp and a second person in shot it is
    those. It never once looked at an eye. A face detector cannot make that mistake, and
    taking the LARGEST face ignores anyone sitting further back.
    """
    if cv2 is None:
        return None
    casc = cv2.CascadeClassifier(cv2.data.haarcascades +
                                 "haarcascade_frontalface_default.xml")
    # Settings checked against real footage 2026-12-02: minNeighbors 5 with scaleFactor
    # 1.25 found a face in 0 of 40 frames that these find in 30 of 30. Backlighting had
    # left the face dark, and the strict settings had no margin for it.
    n = max(1, frame_count(path))
    boxes = []
    for _, fr in read_frames(path, every=max(1, n // 40)):
        for sf, mn in ((1.05, 4), (1.1, 3)):
            found = casc.detectMultiScale(fr, scaleFactor=sf, minNeighbors=mn,
                                          minSize=(60, 60))
            if len(found):
                boxes.append(max(found, key=lambda b: b[2] * b[3]))
                break
    if len(boxes) < 5:
        return None
    x, y, w, h = np.median(np.array(boxes), axis=0).astype(int)
    # Eyes sit about a quarter to a half of the way down a face box. Trim the sides to drop
    # hair and ears, which move independently of the lids.
    return (int(x + 0.12 * w), int(y + 0.22 * h), int(0.76 * w), int(0.26 * h))


def video_blinks(video_path, t0_video):
    """Eye-region contrast over time, and blink onsets.

    An open eye is high contrast - dark iris and lashes against bright sclera and skin. A
    closed lid is smooth. So a blink is a DIP in the standard deviation of the eye region,
    which needs no landmarks and degrades gracefully as the face moves a little.
    """
    box = find_eye_roi(video_path)
    if box is None:
        sys.exit("no face found in the recording. Face the camera squarely, with your eyes\n"
                 "  visible and the laptop roughly at eye level, and run it again.")
    x, y, w, h = box
    contrast = np.array([fr[y : y + h, x : x + w].astype(np.float32).std()
                         for _, fr in read_frames(video_path)])
    n = contrast.size
    if n < FPS * 2:
        sys.exit(f"only {n} video frames - camera did not record")

    # Flip so a blink is a PEAK, and high-pass against slow lighting and posture drift.
    win = int(FPS * 2) | 1
    base = np.convolve(np.pad(contrast, (win // 2, win // 2), mode="edge"),
                       np.ones(win) / win, mode="valid")[: contrast.size]
    signal = base - contrast

    med = np.median(signal)
    mad = np.median(np.abs(signal - med)) or 1.0
    # 3.5 MAD let through about half the labels with the eyes plainly OPEN in the frame
    # sheet (2026-12-02), and averaging those dilutes the real response. A blink also
    # LASTS: the lids are down for roughly 100-300 ms, so require the dip to hold for 3
    # frames rather than firing on a single-frame flicker.
    level = med + 5.0 * mad
    hold = 3
    gap = int(MIN_GAP_S * FPS)
    above = signal > level
    peaks, i = [], 0
    while i < signal.size - hold:
        if above[i : i + hold].all():
            j = min(i + gap, signal.size)
            k = i + int(np.argmax(signal[i:j]))
            peaks.append(k)
            i = k + gap
        else:
            i += 1
    frame_sheet(video_path, box, peaks)
    print(f"  video: eye box {w}x{h} px at ({x},{y}), {len(peaks)} blinks, "
          f"{len(peaks)/(n/FPS)*60:.0f} per minute")
    return signal, level, [t0_video + p / FPS for p in peaks], box


def frame_sheet(video_path, box, peaks):
    """The eye box on the face, and a thumbnail of each blink, so labels can be checked by
    eye rather than trusted. The first version's box covered the whole frame - a desk lamp
    and a bystander - and printing it is how that was caught."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    x, y, w, h = box
    show = peaks[:12]
    wanted = set(show)
    grabbed, accum, cnt = {}, None, 0
    for i, fr in read_frames(video_path):
        accum = fr.astype(np.float64) if accum is None else accum + fr
        cnt += 1
        if i in wanted:
            grabbed[i] = fr.copy()
    if cnt == 0:
        return
    cols = 6
    rows = 1 + (len(show) + cols - 1) // cols
    fig = plt.figure(figsize=(13, 2.2 * rows + 3.0))
    ax = fig.add_subplot(rows, 1, 1)
    ax.imshow(accum / cnt, cmap="gray", vmin=0, vmax=255)
    ax.add_patch(plt.Rectangle((x, y), w, h, fill=False, color="red", lw=2))
    ax.set_title("average frame, red = the eye region found by the face detector")
    ax.axis("off")
    for i, pk in enumerate(show):
        fr = grabbed.get(pk)
        if fr is None:
            continue
        a = fig.add_subplot(rows, cols, cols + i + 1)
        a.imshow(fr[max(0, y - h) : y + 2 * h, x : x + w], cmap="gray", vmin=0, vmax=255)
        a.set_title(f"blink {i+1} @ {pk/FPS:.1f}s", fontsize=8)
        a.axis("off")
    fig.tight_layout()
    fig.savefig(SHEET_PATH[0], dpi=100)
    plt.close(fig)
    print(f"  frames: {SHEET_PATH[0]}")


def camcheck(secs=3):
    """Three seconds of camera, and whether a face is findable. Run before committing to a
    capture: the first three attempts each recorded for 45 s before anyone discovered the
    detector had never once seen a face."""
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "camcheck.mp4")
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
           "-f", "avfoundation", "-pixel_format", "uyvy422",
           "-framerate", str(FPS), "-video_size", "1280x720", "-i", "0", "-t", str(secs),
           "-vf", f"format=gray,scale={W}:{H}",
           "-c:v", "libx264", "-preset", "ultrafast", "-crf", "20",
           "-pix_fmt", "yuv420p", path]
    print(f"  grabbing {secs} s - look at the camera...")
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        sys.exit("ffmpeg failed:\n" + r.stderr.decode("utf-8", "replace"))
    n = frame_count(path)
    print(f"  {n} frames at {W}x{H}")
    box = find_eye_roi(path)
    mid = None
    for _, fr in read_frames(path, every=max(1, n // 2), limit=1):
        mid = fr

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8, 5.5))
    if mid is not None:
        ax.imshow(mid, cmap="gray", vmin=0, vmax=255)
    if box:
        x, y, w, h = box
        ax.add_patch(plt.Rectangle((x, y), w, h, fill=False, color="red", lw=2))
        ax.set_title(f"eye region found: {w} x {h} px")
    else:
        ax.set_title("NO FACE FOUND")
    ax.axis("off")
    fig.tight_layout()
    png = os.path.join(OUT, "camcheck.png")
    fig.savefig(png, dpi=110)
    plt.close(fig)
    print(f"  preview: {png}")
    if box is None:
        print("\n  NO FACE FOUND. Face the camera squarely, laptop at about eye level,\n"
              "  nothing in front of your face, and try again.")
        return False
    x, y, w, h = box
    print(f"\n  eye region {w} x {h} px at ({x},{y}) - "
          f"{'good' if w * h >= 1500 else 'SMALL, sit closer'}")
    return w * h >= 1500


# ---------------------------------------------------------------- block design
#
# Kept as an alternative to labelling: blink hard for a stretch, rest for a stretch, and
# compare 1-4 Hz power. Needs no camera and no face in shot. Its weakness is that nobody
# can suppress blinking on command, so the rest blocks are contaminated - which is what
# made the 2026-12-02 attempt inconclusive at p = 0.089.

BLOCK_S = 5
REPS = 10


def band_series(x, fs, lo, hi, win_s=1.5, step_s=1.5):
    n, step = int(win_s * fs), int(step_s * fs)
    if x.size < n:
        return np.array([]), np.array([])
    w = np.hanning(n)
    scale = 1.0 / (fs * (w ** 2).sum())
    freqs = np.fft.rfftfreq(n, 1.0 / fs)
    m = (freqs >= lo) & (freqs < hi)
    ts, ps = [], []
    for i in range(0, x.size - n + 1, step):
        seg = x[i : i + n]
        psd = np.abs(np.fft.rfft((seg - seg.mean()) * w)) ** 2 * scale
        psd[1:-1] *= 2
        ts.append((i + n / 2) / fs)
        ps.append(float(np.trapezoid(psd[m], freqs[m])))
    return np.array(ts), np.array(ps)


def rank_sum_p(a, b, iters=20000):
    """Two-sided p by permuting RANKS. Band power has a long tail - one artefact window a
    thousand times the rest moves a mean enormously and a rank by one place - and comparing
    means on 2026-12-02 reported a 0.16x ratio where the medians differed 16-fold."""
    pool = np.concatenate([a, b])
    ranks = pool.argsort().argsort().astype(float)
    obs = abs(ranks[: a.size].mean() - ranks[a.size :].mean())
    rng = np.random.default_rng(0)
    hits = 0
    for _ in range(iters):
        rng.shuffle(ranks)
        if abs(ranks[: a.size].mean() - ranks[a.size :].mean()) >= obs:
            hits += 1
    return (hits + 1) / (iters + 1)


# Cue timing. Measured on this machine 2026-12-03:
#   say "blink"        1.278 s wall, 0.049 s spread, 0.404 s of actual audio
#   afplay blink.aiff  1.093 s wall, 0.012 s spread
#   fixed overhead     ~0.6 s, constant across clip length, unaffected by pre-warming
# So about half a second passes between the call and any sound, and `say` adds 0.185 s of
# synthesis on top with four times the jitter. Pre-rendering removes the synthesis; firing
# CUE_LEAD_S early removes the dispatch delay, so the SOUND lands on the block boundary.
#
# What is left is the subject: hearing the word, disengaging the current fixation and
# moving. That is physiology and cannot be scheduled away - it is excluded instead, by
# discarding CUE_REACTION_S at the start of every block. The analysis of 2026-12-02 found
# a total lag of 1.58-1.88 s against a 0.8 s discard, which is why every block measurement
# was reading part of the PREVIOUS state. See REFERENCE.md, "A systematic cue-to-sample
# misalignment".
CUE_LEAD_S = 0.5
CUE_REACTION_S = 1.4

_CUE_FILES = {}


def cue_prepare(words):
    """Render each cue word once, up front. Returns silently if `say` is unavailable."""
    import tempfile
    d = tempfile.mkdtemp(prefix="bc-eye-cues-")
    for w in set(words) | {"done"}:
        f = os.path.join(d, w.replace(" ", "_") + ".aiff")
        try:
            subprocess.run(["say", "-r", "220", "-o", f, w], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            _CUE_FILES[w] = f
        except Exception:
            pass


def cue(word):
    f = _CUE_FILES.get(word)
    if f:
        subprocess.Popen(["afplay", f], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:  # not pre-rendered - fall back, accepting the extra 0.185 s and the jitter
        subprocess.Popen(["say", "-r", "220", word],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def run_blocks(fd, reps=REPS, block_s=BLOCK_S):
    cue_prepare(("blink",))
    total = reps * 2 * block_s
    if not wait_for_contact(fd):
        sys.exit("  nothing recorded.")
    print(f"\n  {reps} blink bursts, one every {block_s*2} s, {total} s in total.")
    print(f"  You will hear ONE word: \"blink\". Then blink REPEATEDLY for about")
    print(f"  {block_s} seconds - roughly 10 to 15 blinks, two or three a second - NOT a")
    print("  single blink. Then stop and sit normally until the next one. A single blink")
    print("  per cue is no contrast at all: the natural rate is already about one blink")
    print("  every 5 s, so both conditions end up identical. Nothing is spoken in")
    print("  between - a spoken cue is itself a startle, and saying \"rest\" was probably")
    print("  triggering a blink at the start of every rest block.")
    print("  Keep your head still throughout.\n")
    plan = []
    for r in range(reps):
        plan.append(("rest", r * 2 * block_s))
        plan.append(("blink", (r * 2 + 1) * block_s))

    os.write(fd, f"raw {total} 1\n".encode())
    rows, meta, buf, t0, nxt = [], {}, b"", None, 0
    end = time.time() + total + 10
    while time.time() < end:
        if t0 is not None and nxt < len(plan) and (time.time() - t0) >= plan[nxt][1] - CUE_LEAD_S:
            label = plan[nxt][0]
            if label == "blink":
                cue("blink")          # the only sound; silence marks the rest period
            print(f"  {time.time()-t0:5.1f} s  ->  {label.upper()}")
            nxt += 1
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
            text = line.decode("utf-8", "replace").strip()
            if text.startswith(("raw begin", "raw end")):
                if text.startswith("raw begin"):
                    t0 = time.time()
                for part in text.split()[2:]:
                    if "=" in part:
                        k, v = part.split("=", 1)
                        meta[k] = float(v)
                if text.startswith("raw end"):
                    end = 0
            elif "," in text:
                a, _, b = text.partition(",")
                try:
                    rows.append((int(a), int(b)))
                except ValueError:
                    pass
        if end == 0:
            break
    cue("done")
    return rows, meta, plan, block_s


def analyse_blocks(rows, meta, plan, block_s, stamp):
    uv = np.array([r[1] for r in rows], dtype=np.float64) * meta.get("uv_per_count", 0.134110)
    fs = float(meta.get("rate", 250.0))
    full = 4.5e6 / meta.get("gain", 4)
    railed = float(np.mean(np.abs(uv) > 0.9 * full)) * 100.0
    print(f"\n  {uv.size} samples, railed {railed:.1f} %")
    if railed > 5.0:
        sys.exit("  ABORTING: too much of this is against the rail to mean anything.")
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"blocks-{stamp}.csv")
    with open(path, "w") as fh:
        fh.write("t_us,raw,uv\n")
        for (tu, rw), v in zip(rows, uv):
            fh.write(f"{tu},{rw},{v:.3f}\n")
    print(f"  samples: {path}")

    t, power = band_series(uv, fs, 1.0, 4.0)

    # Reject windows containing a movement transient. The 2026-12-02 recordings carried
    # deflections up to 12.9 mV at about 22/min - cable swing, an order of magnitude above
    # anything biological - and those land in BOTH conditions, inflating the spread until
    # a real difference cannot show. Threshold from the median window, so the outliers
    # cannot set their own admission criterion.
    # ABSOLUTE threshold, not a multiple of the median. A relative cut at 4x median threw
    # out blink windows three times more often than rest windows on 2026-12-02 - it was
    # rejecting the signal, and run 2 read p = 0.50 because of it. Cable transients measured
    # up to 12.9 mV; a real blink is a few hundred uV. 2 mV separates them with room to
    # spare and cannot adapt itself onto the effect.
    _, broad = band_series(uv, fs, 0.5, 45.0)
    pp_uv = np.sqrt(np.maximum(broad, 0.0)) * 2.0 * np.sqrt(2.0)   # rms -> approx p-p
    clean = pp_uv <= 2000.0
    print(f"  windows: {clean.sum()}/{clean.size} kept "
          f"({(~clean).sum()} over 2 mV p-p, dropped as movement)")

    groups = {"rest": [], "blink": []}
    for label, start in plan:
        # Blink blocks lose 1 s to reaction time; rest blocks lose 2 s because there is no
        # cue to stop and the subject trails off at their own pace.
        lead = 1.0 if label == "blink" else 2.0
        sel = (t >= start + lead) & (t < start + block_s) & clean
        groups[label].append(power[sel])
    rest = np.concatenate(groups["rest"])
    blink = np.concatenate(groups["blink"])
    if min(rest.size, blink.size) < 6:
        sys.exit("  too few windows to compare")

    over = float(np.mean(blink[:, None] > rest[None, :]))
    pval = rank_sum_p(rest, blink)
    print(f"\n  delta 1-4 Hz, {rest.size} rest windows vs {blink.size} blink windows")
    print(f"  rest  median : {np.sqrt(np.median(rest)):9.1f} uV rms")
    print(f"  blink median : {np.sqrt(np.median(blink)):9.1f} uV rms")
    print(f"  P(blink > rest) : {over:.3f}   (0.5 = no effect)")
    print(f"  rank-sum p      : {pval:.5f}")
    verdict = ("BLINKS ARE IN THE SIGNAL" if (pval < 0.01 and over > 0.70)
               else "not conclusive")
    print(f"  verdict: {verdict}")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 1, figsize=(11, 6.5))
    ax[0].plot(np.arange(uv.size) / fs, uv, lw=0.4)
    ax[1].plot(t, np.sqrt(power), lw=1.3)
    for a in ax:
        for label, start in plan:
            if label == "blink":
                a.axvspan(start, start + block_s, color="orange", alpha=0.22)
        a.grid(alpha=0.3)
    ax[0].set_title("CH1 raw, shaded = BLINK blocks")
    ax[0].set_ylabel("uV")
    ax[1].set_title(f"delta 1-4 Hz  -  P(blink>rest) {over:.2f}, p {pval:.4f}  -  {verdict}")
    ax[1].set_ylabel("uV rms")
    ax[1].set_xlabel("seconds")
    fig.tight_layout()
    png = os.path.join(OUT, f"blocks-{stamp}.png")
    fig.savefig(png, dpi=110)
    plt.close(fig)
    print(f"  plot: {png}")


# ---------------------------------------------------------------- gaze
#
# Horizontal EOG on CH7, the true bipolar pair the netlist laid for it: IN7P from the right
# lateral orbital rim (J6 pin 7), IN7N from the left (pin 5), gain 8, no reference. The
# corneo-retinal dipole gives roughly 15-20 uV per degree, so a 30 degree look is several
# hundred uV - and because a blink is vertical and common to both canthi, it subtracts out.
#
# Unlike a blink this is a sustained STEP, not a burst, so the measure is the mean LEVEL of
# CH7 while the gaze is held - not band power. Drift is the enemy, not amplitude, so the
# cues alternate every few seconds, far faster than a half-cell wanders.

GAZE_BLOCK_S = 4   # 3 s left too little after the reaction discard
GAZE_REPS = 10


def run_gaze(fd, reps=GAZE_REPS, block_s=GAZE_BLOCK_S, ch=7,
             a='left', b='right'):
    cue_prepare((a, b))
    total = reps * 2 * block_s
    print(f"\n  Checking CH{ch} as well as CH1...")
    for _ in range(3):
        mv, ok = read_bias(fd)
        c1 = burst(fd, 1, 1)
        c7 = burst(fd, 1, ch)
        if c1 is None or c7 is None:
            print("  no samples")
            continue
        print(f"  BIASOUT {mv:+8.1f} mV {'OK' if ok else 'too far':8} |  "
              f"CH1 ac {c1[1]:8.1f} uV  |  CH{ch} offset {c7[0]/1000:+7.2f} mV  "
              f"ac {c7[1]:8.1f} uV  railed {c7[2]*100:3.0f} %")
        if c7[2] > 0.02:
            print(f"    CH{ch} is railing - check its electrode is on")
    print(f"\n  {reps} x ({a.upper()} {block_s} s, {b.upper()} {block_s} s) = {total} s.")
    print(f"  You will hear \"{a}\" and \"{b}\". Move your EYES only - keep your head")
    print("  completely still - and HOLD the look until the next cue. Do not track")
    print("  anything; just flick to the side and hold.\n")

    plan = []
    for r in range(reps):
        plan.append((a, r * 2 * block_s))
        plan.append((b, (r * 2 + 1) * block_s))

    os.write(fd, f"raw {total} {ch}\n".encode())
    rows, meta, buf, t0, nxt = [], {}, b"", None, 0
    end = time.time() + total + 10
    while time.time() < end:
        if t0 is not None and nxt < len(plan) and (time.time() - t0) >= plan[nxt][1] - CUE_LEAD_S:
            cue(plan[nxt][0])
            print(f"  {time.time()-t0:5.1f} s  ->  {plan[nxt][0].upper()}")
            nxt += 1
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
            text = line.decode("utf-8", "replace").strip()
            if text.startswith(("raw begin", "raw end")):
                if text.startswith("raw begin"):
                    t0 = time.time()
                for part in text.split()[2:]:
                    if "=" in part:
                        k, v = part.split("=", 1)
                        meta[k] = float(v)
                if text.startswith("raw end"):
                    end = 0
            elif "," in text:
                a, _, b = text.partition(",")
                try:
                    rows.append((int(a), int(b)))
                except ValueError:
                    pass
        if end == 0:
            break
    cue("done")
    return rows, meta, plan, block_s


def analyse_gaze(rows, meta, plan, block_s, stamp, ch=7, a='left', b='right'):
    uv = np.array([r[1] for r in rows], dtype=np.float64) * meta.get("uv_per_count", 0.067055)
    fs = float(meta.get("rate", 250.0))
    full = 4.5e6 / meta.get("gain", 8)
    railed = float(np.mean(np.abs(uv) > 0.9 * full)) * 100.0
    print(f"\n  {uv.size} samples on CH{ch}, railed {railed:.1f} %")
    if railed > 5.0:
        sys.exit(f"  ABORTING: CH{ch} is against the rail - check its electrode.")
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"gaze{ch}-{stamp}.csv")
    with open(path, "w") as fh:
        fh.write("t_us,raw,uv\n")
        for (tu, rw), v in zip(rows, uv):
            fh.write(f"{tu},{rw},{v:.3f}\n")
    print(f"  samples: {path}")

    # Detrend against a window several times the block period: removes half-cell drift
    # while leaving a 3 s step untouched.
    win = int(fs * block_s * 5) | 1
    base = np.convolve(np.pad(uv, (win // 2, win // 2), mode="edge"),
                       np.ones(win) / win, mode="valid")[: uv.size]
    d = uv - base
    t = np.arange(uv.size) / fs

    groups = {a: [], b: []}
    for label, start in plan:
        # 0.8 s for the saccade and the cue's own duration.
        sel = (t >= start + CUE_REACTION_S) & (t < start + block_s)
        groups[label].append(d[sel])
    left = np.concatenate(groups[a])
    right = np.concatenate(groups[b])
    step = right.mean() - left.mean()

    # Per-block means are the independent samples, not per-sample values.
    lb = np.array([g.mean() for g in groups[a] if g.size])
    rb = np.array([g.mean() for g in groups[b] if g.size])
    over = float(np.mean(rb[:, None] > lb[None, :]))
    pval = rank_sum_p(lb, rb, iters=20000)
    print(f"\n  CH{ch} level, {lb.size} {a} blocks vs {rb.size} {b} blocks")
    print(f"  {a:5} mean : {left.mean():+9.1f} uV")
    print(f"  {b:5} mean : {right.mean():+9.1f} uV")
    print(f"  step       : {abs(step):9.1f} uV between the two gaze directions")
    print(f"  P({b} > {a}) : {over:.3f}   (0.5 = no effect)")
    print(f"  rank-sum p      : {pval:.5f}")
    verdict = ("GAZE IS IN THE SIGNAL" if (pval < 0.01 and (over > 0.85 or over < 0.15))
               else "not conclusive")
    print(f"  verdict: {verdict}")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 1, figsize=(11, 6.5))
    ax[0].plot(t, uv, lw=0.4); ax[0].set_title(f"CH{ch} raw")
    ax[1].plot(t, d, lw=0.6); ax[1].axhline(0, color="k", lw=0.6)
    ax[1].set_title(f"detrended  -  step {abs(step):.0f} uV, P {over:.2f}, p {pval:.4f}  -  {verdict}")
    for axis in ax:   # not `a`: that is the condition label and was being shadowed
        for label, start in plan:
            if label == b:
                axis.axvspan(start, start + block_s, color="orange", alpha=0.20)
        axis.grid(alpha=0.3); axis.set_ylabel("uV")
    ax[1].set_xlabel(f"seconds   (shaded = {b.upper()}, clear = {a.upper()})")
    fig.tight_layout()
    png = os.path.join(OUT, f"gaze{ch}-{stamp}.png")
    fig.savefig(png, dpi=110); plt.close(fig)
    print(f"  plot: {png}")


# ---------------------------------------------------------------- alpha blocking
#
# The first test of CORTEX rather than eye. Blinks and gaze are both EOG - the eye is a
# dipole a few cm from the electrodes, and neither result says anything about brain
# activity. Alpha blocking does: 8-13 Hz rises when the eyes close and collapses when they
# open, and it cannot be an ocular artefact because closing the eyes REDUCES ocular
# activity while alpha goes up. The confounds point opposite ways.
#
# Alpha is occipital and this montage is frontal, so expect it weak. Blocks are long
# because alpha takes a second or two to establish after closure, and the first 3 s of each
# is discarded for that.

ALPHA_BLOCK_S = 15
ALPHA_REPS = 4


def run_alpha(fd, reps=ALPHA_REPS, block_s=ALPHA_BLOCK_S, ch=1):
    cue_prepare(("open", "close your eyes"))
    total = reps * 2 * block_s
    if not wait_for_contact(fd):
        sys.exit("  nothing recorded.")
    print(f"\n  {reps} x (OPEN {block_s} s, CLOSED {block_s} s) = {total} s.")
    print("  You will hear \"open\" and \"close\". On \"close\", shut your eyes and keep")
    print("  them shut, relaxed, until you hear \"open\". Do not squeeze them - relaxed.")
    print("  Stay still and do not think about anything in particular.\n")

    plan = []
    for r in range(reps):
        plan.append(("open", r * 2 * block_s))
        plan.append(("closed", (r * 2 + 1) * block_s))

    os.write(fd, f"raw {total} {ch}\n".encode())
    rows, meta, buf, t0, nxt = [], {}, b"", None, 0
    end = time.time() + total + 10
    while time.time() < end:
        if t0 is not None and nxt < len(plan) and (time.time() - t0) >= plan[nxt][1] - CUE_LEAD_S:
            lab = plan[nxt][0]
            cue("close your eyes" if lab == "closed" else "open")
            print(f"  {time.time()-t0:5.1f} s  ->  {lab.upper()}")
            nxt += 1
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
            text = line.decode("utf-8", "replace").strip()
            if text.startswith(("raw begin", "raw end")):
                if text.startswith("raw begin"):
                    t0 = time.time()
                for part in text.split()[2:]:
                    if "=" in part:
                        k, v = part.split("=", 1)
                        meta[k] = float(v)
                if text.startswith("raw end"):
                    end = 0
            elif "," in text:
                a, _, b = text.partition(",")
                try:
                    rows.append((int(a), int(b)))
                except ValueError:
                    pass
        if end == 0:
            break
    cue("done")
    return rows, meta, plan, block_s


def analyse_alpha(rows, meta, plan, block_s, stamp, ch=1):
    uv = np.array([r[1] for r in rows], dtype=np.float64) * meta.get("uv_per_count", 0.134110)
    fs = float(meta.get("rate", 250.0))
    full = 4.5e6 / meta.get("gain", 4)
    railed = float(np.mean(np.abs(uv) > 0.9 * full)) * 100.0
    print(f"\n  {uv.size} samples, railed {railed:.1f} %")
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"alpha{ch}-{stamp}.csv")
    with open(path, "w") as fh:
        fh.write("t_us,raw,uv\n")
        for (tu, rw), v in zip(rows, uv):
            fh.write(f"{tu},{rw},{v:.3f}\n")
    print(f"  samples: {path}")

    t, a_pow = band_series(uv, fs, 8.0, 13.0, win_s=2.0, step_s=2.0)
    _, ref = band_series(uv, fs, 4.0, 30.0, win_s=2.0, step_s=2.0)
    _, broad = band_series(uv, fs, 0.5, 45.0, win_s=2.0, step_s=2.0)
    clean = np.sqrt(np.maximum(broad, 0.0)) * 2 * np.sqrt(2) <= 2000.0
    rel = a_pow / np.maximum(ref, 1e-12)        # alpha share, immune to overall gain drift

    g_abs = {"open": [], "closed": []}
    g_rel = {"open": [], "closed": []}
    for lab, st in plan:
        sel = (t >= st + 3.0) & (t < st + block_s) & clean
        g_abs[lab].append(a_pow[sel])
        g_rel[lab].append(rel[sel])
    for tag, g in (("absolute 8-13 Hz", g_abs), ("alpha share of 4-30 Hz", g_rel)):
        op = np.concatenate(g["open"]); cl = np.concatenate(g["closed"])
        if min(op.size, cl.size) < 4:
            print(f"  {tag}: too few windows")
            continue
        over = float(np.mean(cl[:, None] > op[None, :]))
        pv = rank_sum_p(op, cl, iters=20000)
        if tag.startswith("absolute"):
            print(f"\n  {tag}: open {np.sqrt(np.median(op)):.2f} uV rms, "
                  f"closed {np.sqrt(np.median(cl)):.2f} uV rms  "
                  f"({np.sqrt(np.median(cl)/max(np.median(op),1e-12)):.2f}x)")
        else:
            print(f"  {tag}: open {np.median(op):.3f}, closed {np.median(cl):.3f}")
        print(f"    P(closed > open) {over:.3f}   p {pv:.5f}")
        if tag.startswith("absolute"):
            verdict = ("ALPHA BLOCKING PRESENT" if (pv < 0.01 and over > 0.75)
                       else "not conclusive")
            head = verdict
    print(f"\n  verdict: {head}")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 1, figsize=(11, 6.5))
    ax[0].plot(np.arange(uv.size) / fs, uv, lw=0.3)
    ax[0].set_title(f"CH{ch} raw, shaded = EYES CLOSED"); ax[0].set_ylabel("uV")
    ax[1].plot(t, np.sqrt(a_pow), lw=1.4)
    ax[1].set_title(f"8-13 Hz alpha  -  {head}"); ax[1].set_ylabel("uV rms")
    ax[1].set_xlabel("seconds")
    for a in ax:
        for lab, st in plan:
            if lab == "closed":
                a.axvspan(st, st + block_s, color="orange", alpha=0.20)
        a.grid(alpha=0.3)
    fig.tight_layout()
    png = os.path.join(OUT, f"alpha{ch}-{stamp}.png")
    fig.savefig(png, dpi=110); plt.close(fig)
    print(f"  plot: {png}")


# ---------------------------------------------------------------- derived montage
#
# `raw <secs> 0` dumps all eight channels from the same conversion, so any montage can be
# derived afterwards. Vertical gaze is CH2 (supraorbital) minus CH4 (infraorbital): both
# sit on REF_BUS, so the subtraction cancels the reference and leaves a true pair
# straddling the eye - the same trick CH7 does in hardware for the horizontal axis.
#
# A supra/infra pair does NOT cancel blinks: a blink sweeps the lid vertically and is
# genuinely confounded with looking up or down. What it buys is roughly double the gaze
# amplitude, and blinks can then be separated by shape - a blink is a ~300 ms transient
# where a gaze hold is a sustained level.


def run_multi(fd, plan_labels, reps, block_s, cue_both=True, check=()):
    """Alternating cued blocks, recording every channel."""
    total = reps * 2 * block_s
    a, b = plan_labels
    cue_prepare((a, b))
    sense = (BIAS_MASK[0] & -BIAS_MASK[0]).bit_length()   # lowest tapped channel
    if not wait_for_contact(fd, ch=sense):
        sys.exit("  nothing recorded.")
    # Check the channels the derivation needs BEFORE spending a minute on them. The
    # post-hoc guard caught an intermittent CH3 only after 60 s of recording it.
    # Railing is not the only way to be useless. A pad that is stuck but barely conducting
    # sits mid-range and merely roars: CH2 ran 4000-8000 uV AC here against the 25 uV it
    # gives when properly seated, never railed once, and sailed through a rail-only check.
    # A channel 50x its own working floor cannot carry a few-hundred-uV signal.
    AC_LIMIT_UV = 1500.0
    for c in check:
        worst_rail, worst_ac = 0.0, 0.0
        for _ in range(3):
            st = burst(fd, 1, c)
            if st is None:
                continue
            offset, ac, railed = st
            worst_rail = max(worst_rail, railed)
            worst_ac = max(worst_ac, ac)
            print(f"  CH{c}: offset {offset/1000:+8.2f} mV  ac {ac:9.1f} uV  "
                  f"railed {railed*100:3.0f} %")
        if worst_rail > 0.02:
            sys.exit(f"\n  CH{c} is railing - its electrode is not connected.")
        if worst_ac > AC_LIMIT_UV:
            sys.exit(f"\n  CH{c} is too noisy to measure with: {worst_ac:.0f} uV AC against "
                     f"a limit of {AC_LIMIT_UV:.0f}.\n  A well-seated pad on this montage "
                     f"gives 12-400 uV. Re-seat it, press firmly for a few\n  seconds, and "
                     f"if it has been repositioned several times use a fresh one - the gel\n"
                     f"  stops sticking after a few goes.")
    print(f"\n  {reps} x ({a.upper()} {block_s} s, {b.upper()} {block_s} s) = {total} s.")
    print(f"  You will hear \"{a}\" and \"{b}\". Move your EYES only, head still, and HOLD")
    print("  each look until the next cue.\n")
    plan = []
    for r in range(reps):
        plan.append((a, r * 2 * block_s))
        plan.append((b, (r * 2 + 1) * block_s))

    os.write(fd, f"raw {total} 0\n".encode())
    rows, meta, scale, buf, t0, nxt = [], {}, None, b"", None, 0
    end = time.time() + total + 12
    while time.time() < end:
        if t0 is not None and nxt < len(plan) and (time.time() - t0) >= plan[nxt][1] - CUE_LEAD_S:
            cue(plan[nxt][0])
            print(f"  {time.time()-t0:5.1f} s  ->  {plan[nxt][0].upper()}")
            nxt += 1
        try:
            chunk = os.read(fd, 16384)
        except OSError:
            chunk = b""
        if not chunk:
            time.sleep(0.002)
            continue
        buf += chunk
        while b"\n" in buf:
            line, buf = buf.split(b"\n", 1)
            text = line.decode("utf-8", "replace").strip()
            if text.startswith("raw scale"):
                scale = [float(x) for x in text.split()[2:]]
            elif text.startswith(("raw begin", "raw end")):
                if text.startswith("raw begin"):
                    t0 = time.time()
                for part in text.split()[2:]:
                    if "=" in part:
                        k, v = part.split("=", 1)
                        meta[k] = float(v)
                if text.startswith("raw end"):
                    end = 0
            elif "," in text:
                bits = text.split(",")
                if len(bits) == 9:
                    try:
                        rows.append([int(x) for x in bits])
                    except ValueError:
                        pass
        if end == 0:
            break
    cue("done")
    return rows, meta, scale, plan, block_s


def analyse_derived(rows, meta, scale, plan, block_s, stamp, pos=2, neg=4, name="vertical"):
    if scale is None:
        sys.exit("  no scale line from the board - is the firmware current?")
    arr = np.array(rows, dtype=np.float64)
    t = (arr[:, 0] - arr[0, 0]) / 1e6
    fs = float(meta.get("rate", 250.0))
    uv = arr[:, 1:] * np.array(scale)[None, :]
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"multi-{stamp}.csv")
    with open(path, "w") as fh:
        fh.write("t_us," + ",".join(f"ch{i+1}_uv" for i in range(8)) + "\n")
        for r, row in zip(arr[:, 0], uv):
            fh.write(f"{int(r)}," + ",".join(f"{v:.3f}" for v in row) + "\n")
    print(f"\n  {len(rows)} samples, all 8 channels: {path}")

    # Check EVERY contributing channel before deriving anything. A difference of two
    # channels hides a bad one: on 2026-12-02 CH3 swung 184 mV to 1016 mV with 10.8 % of
    # samples railed, and the derived pair reported a confident-looking 31 mV "step" that
    # meant nothing. A derived montage is only as sound as its worst input.
    full = 4.5e6 / meta.get("gain", 4)
    bad = []
    for c in (pos, neg):
        col = uv[:, c - 1]
        railed = float(np.mean(np.abs(col) > 0.9 * full)) * 100.0
        wander = float(np.mean(np.abs(col - np.median(col)) > 1000.0)) * 100.0
        print(f"  CH{c}: sd {col.std():9.1f} uV, railed {railed:5.1f} %, "
              f"off-median by >1 mV {wander:5.1f} %")
        if railed > 2.0 or wander > 20.0:
            bad.append(c)
    if bad:
        sys.exit(f"\n  ABORTING: CH{' and CH'.join(str(c) for c in bad)} has intermittent "
                 f"contact.\n  Re-seat it - on the BONE of the orbital rim, not the soft "
                 f"skin, on dry clean skin - and run again.")

    d = uv[:, pos - 1] - uv[:, neg - 1]
    tt = np.arange(d.size) / fs
    win = int(fs * block_s * 5) | 1
    base = np.convolve(np.pad(d, (win // 2, win // 2), mode="edge"),
                       np.ones(win) / win, mode="valid")[: d.size]
    dd = d - base

    # Blink excision: a blink is a fast transient, a gaze hold is not.
    dv = np.abs(np.diff(dd, prepend=dd[0])) * fs
    spike = dv > 6.0 * np.median(dv)
    grow = np.convolve(spike.astype(float), np.ones(int(0.4 * fs)), mode="same") > 0
    print(f"  {grow.mean()*100:.0f} % of samples sit inside a fast transient (blinks)")

    a, b = plan[0][0], plan[1][0]
    print(f"\n  CH{pos} - CH{neg} ({name}), {sum(1 for l,_ in plan if l==a)} {a} vs "
          f"{sum(1 for l,_ in plan if l==b)} {b} blocks")
    head = "not conclusive"
    for tag, mask, fn in (("mean", None, np.mean),
                          ("median (blink-robust)", None, np.median),
                          ("blink samples excised", ~grow, np.mean)):
        g = {a: [], b: []}
        for lab, st in plan:
            sel = (tt >= st + CUE_REACTION_S) & (tt < st + block_s)
            if mask is not None:
                sel = sel & mask
            if sel.sum() > fs * 0.4:
                g[lab].append(fn(dd[sel]))
        ga, gb = np.array(g[a]), np.array(g[b])
        if min(ga.size, gb.size) < 4:
            print(f"  {tag:24} too few blocks")
            continue
        over = float(np.mean(gb[:, None] > ga[None, :]))
        pv = rank_sum_p(ga, gb, iters=20000)
        print(f"  {tag:24} {a} {ga.mean():+8.1f}  {b} {gb.mean():+8.1f}  "
              f"step {abs(gb.mean()-ga.mean()):7.1f} uV   P {over:.3f}   p {pv:.5f}")
        if tag.startswith("blink"):
            head = ("VERTICAL GAZE IS IN THE SIGNAL"
                    if (pv < 0.01 and (over > 0.85 or over < 0.15)) else "not conclusive")
    print(f"\n  verdict: {head}")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 1, figsize=(11, 6.5))
    ax[0].plot(tt, uv[:, pos - 1], lw=0.4, label=f"CH{pos} supraorbital")
    ax[0].plot(tt, uv[:, neg - 1], lw=0.4, label=f"CH{neg} infraorbital")
    ax[0].legend(fontsize=8); ax[0].set_title("the two referential channels")
    ax[1].plot(tt, dd, lw=0.5)
    ax[1].set_title(f"derived CH{pos} - CH{neg}  -  {head}")
    for axis in ax:
        for lab, st in plan:
            if lab == b:
                axis.axvspan(st, st + block_s, color="orange", alpha=0.20)
        axis.grid(alpha=0.3); axis.set_ylabel("uV")
    ax[1].set_xlabel(f"seconds   (shaded = {b.upper()})")
    fig.tight_layout()
    png = os.path.join(OUT, f"multi-{stamp}.png")
    fig.savefig(png, dpi=110); plt.close(fig)
    print(f"  plot: {png}")


# ---------------------------------------------------------------- cable A/B
#
# Judges a wiring change on the thing that actually hurt: MOVEMENT TRANSIENTS. The
# 2026-12-02 recordings carried deflections up to 12.9 mV at about 22/min while the subject
# sat passively, and mains was only 11.6 % of the band - so resting noise is the wrong
# score. This records a STILL period and a MOVING period and counts transients in each.
#
# The untwisted baseline, same electrodes, good contact, scored the way analyse_shake
# scores (median 0.5-8 Hz amplitude over detrended 4 s windows), blink-20261202-150906:
#
#     median 43 uV, 90th percentile 376 uV, 29 windows
#
# Two earlier figures for the SAME file are not comparable and must not be used: 22/min
# (4-sigma adaptive threshold) and 36.5/min (absolute 500 uV threshold count). The count
# was abandoned because it saturates - with a 0.4 s refractory it cannot exceed 150/min,
# and on 2026-12-03 it returned 144 and 142 for two periods differing 3.5x. Always
# re-measure the baseline with whatever score you are about to judge a new run with.
#
# Transients are counted on an ABSOLUTE threshold, never a multiple of the recording's own
# median - a relative threshold adapts onto whatever it is measuring and reports every
# recording as equally clean.

SHAKE_THRESH_UV = 500.0
SHAKE_REFRACTORY_S = 0.4


def run_shake(fd, still_s=60, move_s=60, ch=1):
    cue_prepare(("sit still", "move your head and the wires"))
    sense = (BIAS_MASK[0] & -BIAS_MASK[0]).bit_length()
    if not wait_for_contact(fd, ch=sense):
        sys.exit("  nothing recorded.")
    total = still_s + move_s
    print(f"\n  {still_s} s STILL, then {move_s} s MOVING. You will hear both cues.")
    print("  STILL: sit as motionless as you can, blink normally, do not touch anything.")
    print("  MOVING: turn your head side to side, nod, and let the leads swing. Do NOT")
    print("  touch the electrodes - the point is cable movement, not contact disturbance.\n")

    os.write(fd, f"raw {total} {ch}\n".encode())
    rows, meta, buf, t0, fired = [], {}, b"", None, [False, False]
    end = time.time() + total + 10
    while time.time() < end:
        if t0 is not None:
            el = time.time() - t0
            if not fired[0] and el >= -CUE_LEAD_S:
                cue("sit still"); print("    0.0 s  ->  STILL"); fired[0] = True
            if not fired[1] and el >= still_s - CUE_LEAD_S:
                cue("move your head and the wires")
                print(f"  {still_s:5.1f} s  ->  MOVING"); fired[1] = True
        try:
            chunk = os.read(fd, 8192)
        except OSError:
            chunk = b""
        if not chunk:
            time.sleep(0.002); continue
        buf += chunk
        while b"\n" in buf:
            line, buf = buf.split(b"\n", 1)
            text = line.decode("utf-8", "replace").strip()
            if text.startswith(("raw begin", "raw end")):
                if text.startswith("raw begin"):
                    t0 = time.time()
                for part in text.split()[2:]:
                    if "=" in part:
                        k, v = part.split("=", 1); meta[k] = float(v)
                if text.startswith("raw end"): end = 0
            elif "," in text:
                a, _, b = text.partition(",")
                try: rows.append((int(a), int(b)))
                except ValueError: pass
        if end == 0: break
    cue("done")
    return rows, meta, still_s, move_s


def analyse_shake(rows, meta, still_s, move_s, stamp, label="run"):
    uv = np.array([r[1] for r in rows], dtype=np.float64) * meta.get("uv_per_count", 0.134110)
    fs = float(meta.get("rate", 250.0))
    t = np.arange(uv.size) / fs
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"shake-{stamp}.csv")
    with open(path, "w") as fh:
        fh.write("t_us,raw,uv\n")
        for (tu, rw), v in zip(rows, uv):
            fh.write(f"{tu},{rw},{v:.3f}\n")
    print(f"\n  {uv.size} samples -> {path}")

    # Band-limit the way the earlier transient analysis did, so the counts are comparable.
    f = np.fft.rfftfreq(uv.size, 1/fs); X = np.fft.rfft(uv - uv.mean())
    X[(f < 0.5) | (f > 8.0)] = 0
    b = np.fft.irfft(X, n=uv.size)

    def score(mask):
        """Median and 90th-percentile band amplitude over independent 4 s windows.

        NOT a threshold count. A count with a refractory period saturates at
        1/SHAKE_REFRACTORY_S per second, and on 2026-12-03 it returned 144 and 142 of a
        possible 150 for two periods that actually differed 3.5x. A median over windows
        has no ceiling and is still robust to the odd huge spike."""
        seg = uv[mask]
        n = int(4.0 * fs)
        if seg.size < n * 2:
            return 0.0, 0.0, 0
        out = []
        for i in range(0, seg.size - n, n):
            x = seg[i:i + n]
            x = x - np.polyval(np.polyfit(np.arange(n), x, 1), np.arange(n))  # detrend
            ff = np.fft.rfftfreq(n, 1 / fs)
            X = np.fft.rfft(x * np.hanning(n))
            X[(ff < 0.5) | (ff > 8.0)] = 0
            out.append(np.fft.irfft(X, n=n).std() * np.sqrt(8 / 3))
        out = np.array(out)
        return float(np.median(out)), float(np.percentile(out, 90)), out.size

    still = (t >= 2.0) & (t < still_s)
    move = (t >= still_s + 2.0) & (t < still_s + move_s)
    print(f"\n  {'period':8} {'median':>12} {'90th pct':>12} {'windows':>9}")
    out = {}
    for name, m in (("STILL", still), ("MOVING", move)):
        med, p90, nw = score(m)
        out[name] = med
        print(f"  {name:8} {med:9.0f} uV {p90:9.0f} uV {nw:9}")
    base = 43.0   # blink-20261202-150906, untwisted, measured with THIS score:
                  # median 43 uV over 29 windows, 90th percentile 376 uV
    v, mv = out.get("STILL", 0.0), out.get("MOVING", 0.0)
    print(f"\n  untwisted baseline, same score, same electrodes: {base:.0f} uV")
    if v > base * 8:
        print(f"  this run, still: {v:.0f} uV - CONTACT WAS BAD, {v/base:.0f}x the baseline.")
        print("  This says nothing about the wiring: fix the contact and run it again.")
    else:
        verdict = ("BETTER" if v < base * 0.7 else
                   "no clear change" if v < base * 1.5 else "WORSE")
        print(f"  this run, still: {v:.0f} uV  ->  {verdict}")
    print(f"  movement cost: {mv/max(v,1e-9):.1f}x worse when the leads swing")

    import matplotlib
    matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(11, 4))
    ax.plot(t, b, lw=0.4)
    ax.axhline(SHAKE_THRESH_UV, color="r", ls="--", lw=0.7)
    ax.axhline(-SHAKE_THRESH_UV, color="r", ls="--", lw=0.7)
    ax.axvspan(still_s, still_s + move_s, color="orange", alpha=0.18)
    ax.set_title(f"0.5-8 Hz, shaded = MOVING   still {out.get('STILL',0):.1f}/min, "
                 f"moving {out.get('MOVING',0):.1f}/min  ({label})")
    ax.set_xlabel("seconds"); ax.set_ylabel("uV"); ax.grid(alpha=0.3)
    fig.tight_layout()
    png = os.path.join(OUT, f"shake-{stamp}.png")
    fig.savefig(png, dpi=110); plt.close(fig)
    print(f"  plot: {png}")


# ---------------------------------------------------------------- spoken reading
#
# `read` prints its phase changes to a console the wearer is not looking at - and cannot
# look at, since half the session is eyes-closed. The first real reading on 2026-12-03 was
# taken with the subject's eyes OPEN throughout because the instruction to close them only
# ever appeared as text. This speaks each phase as it happens, so the session can be run
# with the crown on and nothing to watch.

READ_CUES = [
    ("contact check",   "hold still while I check the contact"),
    ("Baseline next",   "eyes open. look at one spot and keep still"),
    ("now up to",       "now close your eyes and keep them closed"),
    ("sealed by",       "open your eyes"),
    ("failed",          "that one did not work"),
]


def run_reading(fd, limit=240):
    """Send `read` and speak each phase as the board announces it."""
    cue_prepare([c for _, c in READ_CUES] + ["your card is"])
    print("\n  Starting a reading. Everything is spoken - you do not need to watch this.")
    print("  Put the crown on, sit comfortably, and follow the voice.\n")
    os.write(fd, b"read\n")

    # The board prints "sealed by ..." and "card: ..." in the same instant, so without a
    # gap the voice says "open your eyes" and the card name on top of each other. The
    # wearer has just opened their eyes and needs a beat before being told anything.
    OPEN_TO_CARD_S = 4.0
    buf, said, card, why = b"", set(), None, None
    opened_at = None
    end = time.time() + limit
    while time.time() < end:
        try:
            chunk = os.read(fd, 8192)
        except OSError:
            chunk = b""
        if not chunk:
            time.sleep(0.02)
            continue
        buf += chunk
        while b"\n" in buf:
            line, buf = buf.split(b"\n", 1)
            text = line.decode("utf-8", "replace").rstrip()
            if not text:
                continue
            # The supervisor chatters once a second; it is not news to the wearer.
            if "supervise" in text or "PD_BIAS" in text or "bias set now" in text:
                continue
            print("   ", text)
            for marker, words in READ_CUES:
                if marker in text and marker not in said:
                    said.add(marker)
                    cue(words)
                    if marker == "sealed by":
                        opened_at = time.time()
            if "card:" in text:
                card = text.split("card:", 1)[1].strip()
                # Let "open your eyes" finish and land before announcing anything.
                if opened_at is not None:
                    wait = OPEN_TO_CARD_S - (time.time() - opened_at)
                    if wait > 0:
                        time.sleep(wait)
                cue_prepare([card])
                cue("your card is")
                time.sleep(1.6)
                cue(card)
                time.sleep(2.0)
            if "why:" in text:
                why = text.split("why:", 1)[1].strip()
            if "reading: done" in text or "failed" in text:
                end = min(end, time.time() + 3)
    if card:
        print(f"\n  CARD: {card}")
        if why:
            print(f"  WHY:  {why}")
    else:
        print("\n  no card this time")
    return card, why


# ---------------------------------------------------------------- eye-closure trigger
#
# Closing the eyes rolls the eyeball up (Bell's phenomenon) and HOLDS it there, so the
# corneo-retinal dipole lifts a frontal electrode's DC level and keeps it lifted. A blink
# is a transient that returns. That difference is what separates them.
#
# Measured on eyecal-20261203-180344, 120 s of labelled open/closed with normal blinking:
#
#   feature                          open      closed     AUC
#   DC vs trailing-20 s baseline   -133 uV    +160 uV    0.981
#   peak-to-peak                     93 uV      60 uV    0.325
#   transients/s, 1-4 Hz, 8-13 Hz                     0.42-0.43
#
# The FIRST version of this detector used the quiet - no transient for 5 s - on the
# reasoning that such a gap was unlikely while blinking. At 13 blinks a minute the mean
# interval is 4.6 s and P(gap > 5 s) = 0.34, so a third of ordinary gaps triggered it, and
# a blink is indistinguishable from an eye-opening to a threshold. It fired constantly
# with the eyes open. Quiet turned out to be the weakest feature available (AUC 0.325);
# combining it with DC made things worse (0.938), so DC is used alone.
#
# At +100 uV over the trailing baseline: 75% of closed seconds detected, 0% false alarms
# on open. Requiring EYES_HOLD_S consecutive seconds costs detection and keeps 0% false.
#
# The baseline is fed only by eyes-OPEN seconds. A trailing median that includes closed
# seconds creeps toward the closed level during a long closure - measured decaying from
# +545 to +52 uV across 33 s, releasing late - because it is supposed to represent the
# open state, not the recent past.

EYES_STEP_UV = 100.0       # DC rise over the trailing baseline that means "closed"
EYES_BASELINE_S = 20       # trailing median length, so slow electrode drift cancels
EYES_HOLD_S = 3            # consecutive seconds required before calling it
EYES_CHUNK_S = 1.0


def run_eyes(fd, limit=180, ch=1):
    """Announce eyes closed / open, from the sustained DC shift of Bell's phenomenon."""
    cue_prepare(["eyes closed", "eyes open"])
    print(f"\n  Watching CH{ch}. Close your eyes and it should notice after about")
    print(f"  {EYES_HOLD_S} s; open them and it should notice at once. Blink normally -")
    print("  blinking is what the previous version could not cope with. Ctrl-C to stop.\n")

    os.write(fd, f"raw {limit} {ch}\n".encode())
    buf, scale, vals = b"", 0.134110, []
    hist, closed, run, t0 = [], False, 0, None
    end = time.time() + limit + 8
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
            text = line.decode("utf-8", "replace").strip()
            if text.startswith("raw begin"):
                t0 = time.time()
                for part in text.split()[2:]:
                    if part.startswith("uv_per_count="):
                        scale = float(part.split("=", 1)[1])
            elif text.startswith("raw end"):
                end = 0
            elif "," in text and not text.startswith("raw"):
                try:
                    vals.append(int(text.split(",", 1)[1]) * scale)
                except ValueError:
                    pass
        if end == 0:
            break

        n = int(EYES_CHUNK_S * 250)
        while len(vals) >= n:
            med = float(np.median(np.array(vals[:n]))); del vals[:n]
            # Only EYES-OPEN seconds update the baseline. Observed 2026-12-03: during a
            # 33 s closure the trailing median crept toward the closed level, the margin
            # decayed +545 -> +52 uV and the detector released late. The baseline is
            # meant to represent "eyes open", so a closed second must not go into it.
            if not closed:
                hist.append(med)
            if len(hist) < 6:
                continue
            base = float(np.median(hist[-EYES_BASELINE_S:]))
            rel = med - base
            run = run + 1 if rel > EYES_STEP_UV else 0
            now = time.time() - (t0 or time.time())
            if not closed and run >= EYES_HOLD_S:
                closed = True
                print(f"  {now:6.1f}s  EYES CLOSED   +{rel:.0f} uV over baseline")
                cue("eyes closed")
            elif closed and rel < EYES_STEP_UV * 0.4:
                closed = False
                print(f"  {now:6.1f}s  EYES OPEN     {rel:+.0f} uV")
                cue("eyes open")
            else:
                print(f"  {now:6.1f}s  {rel:+7.0f} uV   run {run}"
                      f"{'   [closed]' if closed else ''}")
    return closed


# ---------------------------------------------------------------- labelled eye states
#
# Records CH1 with KNOWN eyes-open and eyes-closed periods, so an eye-closure detector can
# be built against ground truth instead of tuned live on someone's face.
#
# The first attempt detected "eyes closed" from five quiet seconds, on the reasoning that a
# gap that long was unlikely while blinking. It is not: at a measured 13 blinks a minute,
# the mean interval is 4.6 s and P(gap > 5 s) = exp(-5/4.6) = 0.34. A third of ordinary
# inter-blink gaps trigger it, and a blink is indistinguishable from an eye-opening to a
# threshold detector - so it fired repeatedly with the eyes open.
#
# What should separate them is the DC LEVEL: closing the eyes rolls the eyeball up
# (Bell's phenomenon) and holds the corneo-retinal dipole there, so a frontal electrode
# sees a SUSTAINED step. A blink is a transient that returns. This recording is what lets
# that be measured rather than assumed.

EYECAL_BLOCK_S = 12
EYECAL_REPS = 5


def run_eyecal(fd, reps=EYECAL_REPS, block_s=EYECAL_BLOCK_S, ch=1):
    cue_prepare(["open your eyes", "close your eyes", "all done"])
    total = reps * 2 * block_s
    sense = (BIAS_MASK[0] & -BIAS_MASK[0]).bit_length()
    if not wait_for_contact(fd, ch=sense):
        sys.exit("  nothing recorded.")
    print(f"\n  {reps} x ({block_s} s eyes OPEN, {block_s} s eyes CLOSED) = {total} s.")
    print("  Follow the voice. During OPEN, blink normally - do NOT try to suppress it,")
    print("  because the detector has to work with your real blinking. During CLOSED,")
    print("  just keep them shut. You will hear \"all done\" at the end.\n")

    plan = []
    for r in range(reps):
        plan.append(("open", r * 2 * block_s))
        plan.append(("closed", (r * 2 + 1) * block_s))

    # Every channel, not just `ch`. A labelled capture costs two minutes of someone's
    # attention, and a single-channel one cannot answer questions about agreement
    # BETWEEN channels - which is what separates a real closure, common to both
    # forehead electrodes, from drift local to one of them. All eight costs nothing
    # extra and leaves the gaze channels labelled too.
    os.write(fd, f"raw {total} 0\n".encode())
    rows, meta, buf, t0, nxt = [], {}, b"", None, 0
    scales = None
    end = time.time() + total + 10
    while time.time() < end:
        if t0 is not None and nxt < len(plan) and (time.time() - t0) >= plan[nxt][1] - CUE_LEAD_S:
            lab = plan[nxt][0]
            cue("close your eyes" if lab == "closed" else "open your eyes")
            print(f"  {time.time()-t0:5.1f} s  ->  {lab.upper()}")
            nxt += 1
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
            text = line.decode("utf-8", "replace").strip()
            if text.startswith(("raw begin", "raw end")):
                if text.startswith("raw begin"):
                    t0 = time.time()
                for part in text.split()[2:]:
                    if "=" in part:
                        k, v = part.split("=", 1)
                        meta[k] = float(v)
                if text.startswith("raw end"):
                    end = 0
            elif text.startswith("raw scale"):
                scales = [float(x) for x in text.split()[2:]]
            elif "," in text:
                f = text.split(",")
                if len(f) >= 9:
                    try:
                        rows.append(tuple(int(x) for x in f[:9]))
                    except ValueError:
                        pass
        if end == 0:
            break
    cue("all done")
    time.sleep(1.5)

    if not rows:
        sys.exit("  no samples captured.")
    sc = scales or [meta.get("uv_per_count", 0.134110)] * 8
    uvs = np.array([r[1:9] for r in rows], dtype=np.float64) * np.array(sc)
    uv = uvs[:, 0]
    os.makedirs(OUT, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    path = os.path.join(OUT, f"eyecal-{stamp}.csv")
    with open(path, "w") as fh:
        # `uv` stays column 2 and still means CH1, so every tool written against the
        # single-channel format keeps working unchanged.
        fh.write("t_s,uv," + ",".join(f"ch{c+1}_uv" for c in range(8)) + ",state\n")
        fs = float(meta.get("rate", 250.0))
        for i, v in enumerate(uv):
            t = i / fs
            st = "open"
            for lab, start in plan:
                if start <= t < start + block_s:
                    st = lab
            fh.write(f"{t:.4f},{v:.3f},"
                     + ",".join(f"{x:.3f}" for x in uvs[i]) + f",{st}\n")
    print(f"\n  {uv.size} labelled samples, all 8 channels -> {path}")
    return path


def main():
    # --bias 03 before the mode word, e.g. "blink_capture.py --bias 03 alpha"
    if len(sys.argv) > 2 and sys.argv[1] == "--bias":
        BIAS_MASK[0] = int(sys.argv[2], 16)
        del sys.argv[1:3]

    if len(sys.argv) > 1 and sys.argv[1] == "eyecal":
        reps = int(sys.argv[2]) if len(sys.argv) > 2 else EYECAL_REPS
        fd, port = open_port()
        print(f"  {port}")
        print(send(fd, f"bias 0x{BIAS_MASK[0]:02X}").strip().splitlines()[-1])
        run_eyecal(fd, reps)
        os.close(fd)
        return
    if len(sys.argv) > 1 and sys.argv[1] == "eyes":
        secs = int(sys.argv[2]) if len(sys.argv) > 2 else 120
        fd, port = open_port()
        print(f"  {port}")
        print(send(fd, f"bias 0x{BIAS_MASK[0]:02X}").strip().splitlines()[-1])
        run_eyes(fd, limit=secs)
        os.close(fd)
        return
    if len(sys.argv) > 1 and sys.argv[1] in ("reading", "read"):
        fd, port = open_port()
        print(f"  {port}")
        run_reading(fd)
        os.close(fd)
        return
    if len(sys.argv) > 1 and sys.argv[1] == "shake":
        lbl = sys.argv[2] if len(sys.argv) > 2 else "run"
        fd, port = open_port()
        print(f"  {port}")
        print(send(fd, f"bias 0x{BIAS_MASK[0]:02X}").strip().splitlines()[-1])
        rows, meta, ss, ms = run_shake(fd)
        os.close(fd)
        if not rows:
            sys.exit("  no samples arrived")
        analyse_shake(rows, meta, ss, ms, time.strftime("%Y%m%d-%H%M%S"), lbl)
        return
    if len(sys.argv) > 1 and sys.argv[1] == "vpair":
        reps = int(sys.argv[2]) if len(sys.argv) > 2 else 10
        fd, port = open_port()
        print(f"  {port}")
        print(send(fd, f"bias 0x{BIAS_MASK[0]:02X}").strip().splitlines()[-1])
        pos = int(sys.argv[3]) if len(sys.argv) > 3 else 2
        neg = int(sys.argv[4]) if len(sys.argv) > 4 else 3
        rows, meta, scale, plan, bs = run_multi(fd, ("down", "up"), reps, 3,
                                                check=(pos, neg))
        os.close(fd)
        if not rows:
            sys.exit("  no samples arrived")
        analyse_derived(rows, meta, scale, plan, bs, time.strftime("%Y%m%d-%H%M%S"),
                        pos=pos, neg=neg)
        return
    if len(sys.argv) > 1 and sys.argv[1] == "alpha":
        reps = int(sys.argv[2]) if len(sys.argv) > 2 else ALPHA_REPS
        ach = int(sys.argv[3]) if len(sys.argv) > 3 else 1
        fd, port = open_port()
        print(f"  {port}")
        print(send(fd, f"bias 0x{BIAS_MASK[0]:02X}").strip().splitlines()[-1])
        rows, meta, plan, bs = run_alpha(fd, reps, ch=ach)
        os.close(fd)
        if not rows:
            sys.exit("  no samples arrived")
        analyse_alpha(rows, meta, plan, bs, time.strftime("%Y%m%d-%H%M%S"), ch=ach)
        return
    if len(sys.argv) > 1 and sys.argv[1] in ("gaze", "vgaze"):
        vert = sys.argv[1] == "vgaze"
        ch, a, b = (2, "down", "up") if vert else (7, "left", "right")
        reps = int(sys.argv[2]) if len(sys.argv) > 2 else GAZE_REPS
        fd, port = open_port()
        print(f"  {port}")
        print(send(fd, f"bias 0x{BIAS_MASK[0]:02X}").strip().splitlines()[-1])
        rows, meta, plan, bs = run_gaze(fd, reps, ch=ch, a=a, b=b)
        os.close(fd)
        if not rows:
            sys.exit("  no samples arrived")
        analyse_gaze(rows, meta, plan, bs, time.strftime("%Y%m%d-%H%M%S"),
                     ch=ch, a=a, b=b)
        return
    if len(sys.argv) > 1 and sys.argv[1] == "camcheck":
        camcheck()
        return
    if len(sys.argv) > 1 and sys.argv[1] == "blocks":
        reps = int(sys.argv[2]) if len(sys.argv) > 2 else REPS
        fd, port = open_port()
        print(f"  {port}")
        print(send(fd, f"bias 0x{BIAS_MASK[0]:02X}").strip().splitlines()[-1])
        rows, meta, plan, bs = run_blocks(fd, reps)
        os.close(fd)
        if not rows:
            sys.exit("  no samples arrived")
        analyse_blocks(rows, meta, plan, bs, time.strftime("%Y%m%d-%H%M%S"))
        return
    if len(sys.argv) > 1 and sys.argv[1] == "contact":
        fd, port = open_port()
        print(f"  {port}")
        print(send(fd, f"bias 0x{BIAS_MASK[0]:02X}").strip())
        wait_for_contact(fd, need=10**9, limit=10**6)
        return
    os.makedirs(OUT, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    video_path = os.path.join(OUT, f"blink-{stamp}.mp4")
    SHEET_PATH[0] = os.path.join(OUT, f"blink-{stamp}-frames.png")
    fd, port = open_port()
    print(f"  {port}, {SECS} s")

    # Pin the tap set. Without this the supervisor rewrites BIAS_SENSP under the capture
    # whenever a half-cell offset crosses its threshold, which invalidates the whole run.
    print(send(fd, f"bias 0x{BIAS_MASK[0]:02X}").strip())

    # Do not record until the electrodes are actually on. The first run on 2026-12-02 spent
    # 45 s capturing a channel pinned at -1.02 V, then averaged 28 blinks of nothing: a
    # railed channel carries no information, and no amount of averaging creates any.
    if not wait_for_contact(fd):
        os.close(fd)
        sys.exit("  nothing recorded.")

    t0_video, t0_eeg, t_end_eeg, rows, meta = capture(fd, video_path)
    os.close(fd)
    if not rows:
        sys.exit("no samples arrived from the board")
    if meta.get("missed", 0) > 0:
        print(f"  WARNING: board reports missed={meta['missed']:.0f} - the series has gaps")

    t_us = np.array([r[0] for r in rows], dtype=np.float64)
    raw = np.array([r[1] for r in rows], dtype=np.float64)
    uv = raw * meta.get("uv_per_count", 0.134110)
    t = t0_eeg + (t_us - t_us[0]) / 1e6

    dt = np.median(np.diff(t_us)) / 1e6
    wall = t_end_eeg - t0_eeg
    print(f"  {len(rows)} samples, median interval {dt*1e6:.1f} us = {1/dt:.2f} Hz by the "
          f"board's own clock")
    print(f"  {len(rows)} samples in {wall:.2f} s of host wall clock = {len(rows)/wall:.2f} Hz "
          f"(firmware constant says {meta.get('rate', 0):.0f} Hz)")

    # A channel against its rail is not a measurement. Full scale is 4.5 V / gain.
    full_uv = 4.5e6 / meta.get("gain", 4)
    railed = float(np.mean(np.abs(uv) > 0.9 * full_uv)) * 100.0
    print(f"  railed       : {railed:.1f} % of samples beyond 90 % of full scale")
    if railed > 5.0:
        sys.exit(f"\n  ABORTING: {railed:.0f} % of this recording is against the rail, so "
                 f"there is\n  nothing in it to average. Fix the contact and run it again.")

    csv = os.path.join(OUT, f"blink-{stamp}.csv")
    with open(csv, "w") as fh:
        fh.write("t_us,raw,uv\n")
        for (tu, rw), v in zip(rows, uv):
            fh.write(f"{tu},{rw},{v:.3f}\n")
    print(f"  samples: {csv}")

    # How quiet does it get when it is quiet? The stillest third says what this electrode
    # is capable of, as against the average over a stretch that includes repositioning.
    blk = max(1, int(1.0 / dt))
    nb = hp_preview = uv.size // blk
    if nb > 3:
        chunks = uv[: nb * blk].reshape(nb, blk)
        spread = chunks.std(axis=1)
        best = np.sort(spread)[: max(1, nb // 3)].mean()
        print(f"  quietest third: {best:.1f} uV RMS per second "
              f"(whole run {uv.std():.1f} uV)")

    signal, level, blinks, roi = video_blinks(video_path, t0_video)
    print(f"  video: skew {t0_eeg - t0_video:+.3f} s between camera and serial")
    if len(blinks) < 4:
        sys.exit("too few blinks detected to average - check the PNG's motion trace")

    # High-pass by subtracting a 2 s moving average: kills the half-cell drift, keeps the
    # 0.5-4 Hz a blink lives in. Cheap, and avoids needing scipy for one filter.
    win = max(3, int(round(2.0 / dt)) | 1)
    pad = np.pad(uv, (win // 2, win // 2), mode="edge")
    base = np.convolve(pad, np.ones(win) / win, mode="valid")[: uv.size]
    hp = uv - base

    pre_n, post_n = int(PRE / dt), int(POST / dt)
    epochs = []
    for bt in blinks:
        c = int(np.searchsorted(t, bt))
        if c - pre_n < 0 or c + post_n >= hp.size:
            continue
        seg = hp[c - pre_n : c + post_n]
        epochs.append(seg - seg[: int(0.3 / dt)].mean())
    if len(epochs) < 4:
        sys.exit("blinks too close to the ends of the recording")
    ep = np.array(epochs)
    avg = ep.mean(axis=0)
    sem = ep.std(axis=0) / np.sqrt(len(ep))
    lag = (np.arange(avg.size) - pre_n) * dt

    noise = ep[:, : int(0.3 / dt)].std()
    peak_i = int(np.argmax(np.abs(avg)))
    print(f"\n  blinks averaged : {len(ep)}")
    print(f"  baseline noise  : {noise:.1f} uV (per trial, pre-blink)")
    print(f"  response peak   : {avg[peak_i]:+.1f} uV at {lag[peak_i]:+.3f} s")
    print(f"  peak / SEM      : {abs(avg[peak_i]) / max(sem[peak_i], 1e-9):.1f}")
    verdict = ("BLINKS ARE IN THE SIGNAL" if abs(avg[peak_i]) > 4 * sem[peak_i]
               else "no response above the noise")
    print(f"  verdict         : {verdict}")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(3, 1, figsize=(11, 9))
    ax[0].plot(t - t[0], uv, lw=0.4)
    for bt in blinks:
        ax[0].axvline(bt - t[0], color="r", alpha=0.25, lw=0.7)
    ax[0].set_title(f"CH1 raw, red = webcam blink labels ({len(blinks)})")
    ax[0].set_ylabel("uV")
    vt = np.arange(signal.size) / FPS + (t0_video - t[0])
    ax[1].plot(vt, signal, lw=0.6)
    ax[1].axhline(level, color="r", ls="--", lw=0.8, label="peak threshold")
    ax[1].set_title("webcam eye-region motion")
    ax[1].legend(loc="upper right", fontsize=8)
    ax[2].fill_between(lag, avg - sem, avg + sem, alpha=0.3)
    ax[2].plot(lag, avg, lw=1.6)
    ax[2].axvline(0, color="k", lw=0.8)
    ax[2].set_title(f"blink-locked average, n={len(ep)}  -  {verdict}")
    ax[2].set_xlabel("seconds from blink onset")
    ax[2].set_ylabel("uV")
    for a in ax:
        a.grid(alpha=0.3)
    fig.tight_layout()
    png = os.path.join(OUT, f"blink-{stamp}.png")
    fig.savefig(png, dpi=110)
    print(f"\n  plot: {png}")


if __name__ == "__main__":
    main()
