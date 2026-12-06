#!/usr/bin/env python3
"""The third eye. Reads JSON lines from stdin and serves an eye that blinks, closes and
looks around.

    ./.venv/bin/python software/utilities/sim.py 120 --json | ./.venv/bin/python software/utilities/eye.py

then open http://localhost:8777

Browser rather than a desktop window because tkinter is not usable here: the venv has no
_tkinter, and /usr/bin/python3's Tk aborts on this machine with "macOS 26 (2603) or later
required, have instead 16 (1603)". This needs nothing installed - stdlib http.server and
one inline page.

Add --gaze to the sim.py side once the gaze electrodes are on (CH7 bipolar at the outer
canthi for left/right, CH2 supraorbital for up/down). Without it both axes report
x_live/y_live false and the pupil stays centred rather than inventing a reading.
"""
import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = 8777

STATE = {"t": 0, "blink": False, "blinks": 0, "closed": False, "closing": 0.0,
         "gaze": {"x": 0.0, "y": 0.0, "x_live": False, "y_live": False},
         "level_uv": 0.0, "ready": False, "status": "waiting for the board", "card": None}
SEQ = [0]           # bumped on every new message, so the page only redraws on real data
ENDED = [False]
LOCK = threading.Lock()

PAGE = r"""<!doctype html>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Third Eye</title>
<style>
  :root { --bg:#07070b; --ink:#6f6a7d; --gold:#d8b45a; }
  * { box-sizing:border-box; }
  html,body { margin:0; height:100%; background:var(--bg); color:var(--ink);
              font:14px/1.5 -apple-system,BlinkMacSystemFont,"Helvetica Neue",sans-serif;
              overflow:hidden; }
  #wrap { height:100%; display:flex; flex-direction:column; align-items:center;
          justify-content:center; gap:4px; padding:16px; }
  svg { width:min(92vw,880px); height:auto; display:block; }
  #bar { display:flex; gap:22px; font-size:12px; letter-spacing:.06em;
         text-transform:uppercase; opacity:.75; }
  #card { font:400 clamp(22px,4.4vw,38px)/1.2 Didot,"Hoefler Text",Georgia,serif;
          color:var(--gold); text-align:center; min-height:1.2em; }
  #why { font-size:12px; text-align:center; min-height:1.4em; opacity:.8; }
  .dim { opacity:.45; }
  /* A railed channel must not look like a live eye sitting there calmly. */
  svg.railed { filter:grayscale(1) brightness(.45); }
  #status.alert, #floor.alert, #frontal.alert { color:#c8603f; opacity:1; }
</style>
<div id="wrap">
  <svg viewBox="0 0 900 460" aria-label="third eye">
    <defs>
      <clipPath id="almond">
        <path d="M60,230 Q450,40 840,230 Q450,420 60,230 Z"/>
      </clipPath>
      <radialGradient id="iris" cx="38%" cy="34%">
        <stop offset="0%" stop-color="#6fd0df"/>
        <stop offset="55%" stop-color="#2b8fa3"/>
        <stop offset="100%" stop-color="#14525f"/>
      </radialGradient>
      <radialGradient id="ball" cx="46%" cy="34%">
        <stop offset="0%" stop-color="#f3efe7"/>
        <stop offset="72%" stop-color="#ded8cd"/>
        <stop offset="100%" stop-color="#a9a29a"/>
      </radialGradient>
      <radialGradient id="glow" cx="50%" cy="50%">
        <stop offset="0%" stop-color="#8fe6f5" stop-opacity=".30"/>
        <stop offset="100%" stop-color="#8fe6f5" stop-opacity="0"/>
      </radialGradient>
    </defs>

    <ellipse id="halo" cx="450" cy="230" rx="430" ry="220" fill="url(#glow)"/>
    <g clip-path="url(#almond)">
      <rect x="0" y="0" width="900" height="460" fill="url(#ball)"/>
      <g id="eyeg">
        <circle id="irisc" cx="450" cy="230" r="104" fill="url(#iris)"/>
        <circle id="irisr" cx="450" cy="230" r="104" fill="none"
                stroke="#0c3b45" stroke-width="7" opacity=".85"/>
        <g id="fibres" opacity=".30" stroke="#0e4a57" stroke-width="2"></g>
        <circle id="pupil" cx="450" cy="230" r="44" fill="#04040a"/>
        <circle id="spec" cx="412" cy="190" r="17" fill="#fff" opacity=".9"/>
        <circle id="spec2" cx="492" cy="262" r="7" fill="#fff" opacity=".35"/>
      </g>
      <!-- upper lid: a path whose lower edge sweeps down over the ball -->
      <path id="lid" fill="var(--bg)" d="M0,-20 L900,-20 L900,40 Q450,40 0,40 Z"/>
      <path id="lash" fill="none" stroke="#000" stroke-width="7" stroke-linecap="round"
            d="M60,40 Q450,40 840,40"/>
      <path id="lowlid" fill="var(--bg)"
            d="M0,430 L900,430 L900,470 L0,470 Z"/>
    </g>
    <path d="M60,230 Q450,40 840,230 Q450,420 60,230 Z" fill="none"
          stroke="#000" stroke-width="3" opacity=".5"/>
  </svg>
  <div id="bar">
    <span id="status">connecting</span>
    <span id="blinks">blinks 0</span>
    <span id="level">0 uV</span>
    <span id="floor">floor -</span>
    <span id="frontal" class="dim">1 forehead ch</span>
    <span id="gaze" class="dim">no gaze electrodes</span>
  </div>
  <div id="card"></div>
  <div id="why"></div>
</div>
<script>
const $ = s => document.querySelector(s);
const lid = $("#lid"), lash = $("#lash"), eyeg = $("#eyeg"), pupil = $("#pupil"),
      halo = $("#halo"), fibres = $("#fibres");

// iris fibres, drawn once
let d = "";
for (let i = 0; i < 64; i++) {
  const a = i / 64 * Math.PI * 2, r0 = 50 + (i % 5) * 7, r1 = 100 - (i % 3) * 6;
  d += `M${450 + Math.cos(a) * r0},${230 + Math.sin(a) * r0}`
     + `L${450 + Math.cos(a) * r1},${230 + Math.sin(a) * r1}`;
}
fibres.innerHTML = `<path d="${d}"/>`;

const S = { lid: 0, want: 0, blinkFrames: 0, gx: 0, gy: 0, wx: 0, wy: 0,
            closing: 0, level: 0, phase: 0, card: null };

function apply(m) {
  // `blink` is an EVENT, true for one message only: it starts an animation, it does not
  // hold the lid shut. `closed` is the state that holds it shut.
  if (m.blink) S.blinkFrames = 7;
  S.want = m.closed ? 1 : 0;
  S.closing = m.closing || 0;
  const g = m.gaze || {};
  const live = !!(g.x_live || g.y_live);
  S.wx = live ? (g.x || 0) : 0;
  S.wy = live ? (g.y || 0) : 0;
  $("#status").textContent = m.status || "";
  if ((m.status || "").indexOf("stream ended") === 0) $("#status").classList.add("alert");
  if (m.fatal) $("#status").classList.add("alert");
  document.querySelector("svg").classList.toggle("railed", !!(m.railed || m.poor));
  $("#status").classList.toggle("alert", !!(m.railed || m.poor));
  const bl = m.blinks_live !== false;
  $("#blinks").textContent = bl ? ("blinks " + (m.blinks || 0))
                                : "blinks not measurable";
  $("#blinks").className = bl ? "" : "dim";
  // clamp so a knock into the thousands cannot stretch the layout
  S.level = Math.min(2000, m.level_uv || 0);
  $("#level").textContent = Math.round(m.level_uv || 0) + " uV";
  // The floor is what every threshold is scaled against, so a contact going off
  // quietly raises them and the detector keeps "working" on a worse signal. Showing
  // it is the only way that degradation is visible while it happens.
  const fl = m.floor_uv || 0;
  const fe = $("#floor");
  fe.textContent = "floor " + Math.round(fl) + " uV";
  fe.className = fl > 1000 ? "alert" : fl > 300 ? "" : "dim";
  const nf = m.frontal;
  if (nf !== undefined) {
    const fe = $("#frontal");
    fe.textContent = nf === 1 ? "AF8" : nf === 2 ? "AF7 (standby)" : "no forehead ch";
    fe.className = nf === 1 ? "dim" : "alert";
  }
  const gz = $("#gaze");
  const ysrc = (m.gaze || {}).y_src;
  gz.textContent = live ? (ysrc === "tilt" ? "gaze live + head tilt" : "gaze live")
                        : "no gaze electrodes";
  gz.className = live ? "" : "dim";
  const name = m.card ? m.card.name : null;
  if (name !== S.card) {
    S.card = name;
    $("#card").textContent = name || "";
    $("#why").textContent = name ? (m.card.why || "") : "";
    $("#card").animate(
      [{opacity: 0, transform: "translateY(10px)", filter: "blur(6px)"},
       {opacity: 1, transform: "none", filter: "none"}],
      {duration: 1100, easing: "cubic-bezier(.2,.8,.2,1)"});
  }
}

function frame() {
  // fast asymmetric blink: shut in ~2 frames, open over ~5
  if (S.blinkFrames > 0) {
    S.blinkFrames--;
    S.lid = S.blinkFrames > 4 ? 1 : S.blinkFrames / 4;
  } else {
    // anticipation, so holding still feels acknowledged before `closed` flips
    const w = Math.max(S.want, S.closing * 0.35);
    S.lid += (w - S.lid) * (w > S.lid ? 0.45 : 0.22);
  }
  S.gx += (S.wx - S.gx) * 0.16;
  S.gy += (S.wy - S.gy) * 0.16;
  S.phase += 0.014;

  // lid edge sweeps from above the eye down past the bottom of the opening
  const e = -20 + S.lid * 470, b = 26 * (1 - Math.abs(1 - 2 * S.lid));
  lid.setAttribute("d", `M0,-30 L900,-30 L900,${e} Q450,${e + b} 0,${e} Z`);
  lash.setAttribute("d", `M40,${e} Q450,${e + b} 860,${e}`);

  // How far the iris slides at full gaze, in SVG units. The eye spans x=60..840 so the
  // half-width is 390, and the iris radius is 104 - so 286 is where the iris would
  // touch the corner. 225 uses most of that and still leaves the pupil (plus its own
  // 0.14 overshoot and 44 radius) inside. This is DISPLAY GAIN, not calibration: the
  // measurement is set by GAZE_X_FULL_UV in sim.py, this only decides how far the
  // drawing moves for a given reading.
  const TRAVEL_X = 270, TRAVEL_Y = 105;
  // pupil travels further than the iris, so it reads as a sphere turning
  const ox = S.gx * TRAVEL_X, oy = -S.gy * TRAVEL_Y;
  eyeg.setAttribute("transform", `translate(${ox},${oy})`);
  pupil.setAttribute("transform", `translate(${ox * 0.14},${oy * 0.14})`);

  // slow breath plus a touch of signal, so it never looks dead; far too slow to read
  // as a blink and it does not move the pupil, so it cannot be read as gaze
  const br = 1 + 0.025 * Math.sin(S.phase) + Math.min(0.08, S.level / 14000);
  halo.setAttribute("opacity", (S.lid > 0.85 ? 0.25 : 1) * br);
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);

const es = new EventSource("/events");
es.onmessage = ev => { try { apply(JSON.parse(ev.data)); } catch (e) {} };
es.onerror = () => { $("#status").textContent = "stream ended - rerun to continue"; $("#status").classList.add("alert"); };
</script>
"""


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass                                   # no request spam over the eye

    def handle_one_request(self):
        # A browser closing an SSE connection is routine, not an error worth a traceback.
        try:
            super().handle_one_request()
        except (ConnectionResetError, BrokenPipeError):
            self.close_connection = True

    def do_GET(self):
        if self.path.startswith("/events"):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            last = -1
            try:
                while True:
                    with LOCK:
                        seq, snap, done = SEQ[0], dict(STATE), ENDED[0]
                    if seq != last:
                        last = seq
                        self.wfile.write(
                            b"data: " + json.dumps(snap).encode() + b"\n\n")
                        self.wfile.flush()
                    elif done:
                        return
                    threading.Event().wait(0.05)
            except (BrokenPipeError, ConnectionResetError):
                return
        body = PAGE.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main():
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), H)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    print(f"  third eye on http://localhost:{PORT}", file=sys.stderr, flush=True)
    for line in sys.stdin:
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            m = json.loads(line)
        except json.JSONDecodeError:
            continue
        with LOCK:
            STATE.update(m)
            SEQ[0] += 1
    with LOCK:
        STATE["status"] = "stream ended"
        SEQ[0] += 1
        ENDED[0] = True
    print("  stream ended; page left up. ctrl-c to stop.", file=sys.stderr, flush=True)
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
