#!/usr/bin/env python3
"""Jog one BC-EYE servo by hand, in a browser, to find where its mechanism really ends.

    python3 software/firmware/bc_eye/tools/jog.py        then open http://localhost:8779

Pick a servo, then step it 1 or 5 degrees at a time, or CREEP (1 degree every 0.4 s) toward one end. STOP (or the
space bar) halts it where it is and it stays held there. MARK LOW / MARK HIGH records the angle you trust as that
servo's end; the marks are written to docs/servo-jog-marks.json beside this tool's docs (docs/servo-jog.md), for
config.h. Nothing here changes a limit on the board.

The board side is the console's `jog` (actuators_jog): ONE servo, a raw angle 0 to 180, NOT clamped to its limits
- that is the point, and why you creep with a finger on STOP. It holds until `jog off`, another servo, a move, the
hard kill, or 20 s with no new step. Needs the bench build (`bc_eye`). Stdlib only; holds the serial port, so close
it before flashing or running another tool.
"""
import json
import os
import re
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flash import drain, in_bootloader, open_console, ports  # noqa: E402

PORT = 8779
HERE = os.path.dirname(os.path.abspath(__file__))
MARKS = os.path.join(HERE, "..", "docs", "servo-jog-marks.json")
LOCK = threading.Lock()
FD = [None]


def board(cmd, secs=0.25):
    with LOCK:
        if FD[0] is None:
            if not ports() or in_bootloader():
                return "NO BOARD"
            FD[0] = open_console()
            if FD[0] is None:
                return "NO BOARD"
            drain(FD[0], 0.2)
        try:
            os.write(FD[0], (cmd + "\n").encode())
            return drain(FD[0], secs)
        except OSError:
            FD[0] = None
            return "NO BOARD"


PAGE = r"""<!doctype html><meta charset="utf-8"><title>BC-EYE jog</title>
<style>
 body{font:18px -apple-system,Helvetica,sans-serif;margin:18px;background:#fafafa;color:#222}
 h1{font-size:22px;margin:0 0 10px}
 .row{display:flex;gap:8px;flex-wrap:wrap;margin:10px 0}
 button{font:inherit;padding:12px 16px;border-radius:10px;border:1px solid #bbb;background:#fff;cursor:pointer}
 button.sel{background:#2b6;color:#fff;border-color:#2b6}
 #stop{background:#d22;color:#fff;font-size:28px;padding:22px 60px;border:none}
 #angle{font-size:64px;font-weight:700;margin:6px 0}
 .warn{color:#c00;font-weight:700}
 #log{font:13px Menlo,monospace;white-space:pre-wrap;background:#fff;border:1px solid #ddd;padding:8px;height:150px;overflow:auto}
 .marks{font-size:16px}
</style>
<h1>BC-EYE jog &nbsp;<small>one servo at a time, held where you stop it</small></h1>
<div class="row" id="servos"></div>
<div id="angle">--</div><div id="info"></div>
<div class="row">
 <button onclick="step(-5)">-5</button><button onclick="step(-1)">-1</button>
 <button onclick="step(1)">+1</button><button onclick="step(5)">+5</button>
 <button onclick="creep(-1)">&#9664; creep down</button><button onclick="creep(1)">creep up &#9654;</button>
</div>
<div class="row"><button id="stop" onclick="stop()">STOP (space)</button></div>
<div class="row">
 <button onclick="mark('low')">MARK LOW here</button><button onclick="mark('high')">MARK HIGH here</button>
 <button onclick="go(start)">back to start</button><button onclick="limp()">let go (limp)</button>
</div>
<div class="marks" id="marks"></div>
<div id="log"></div>
<script>
let servos={}, cur=null, angle=null, start=90, timer=null, marks={};
const $=id=>document.getElementById(id);
function log(t){const l=$('log');l.textContent=(t+'\n'+l.textContent).slice(0,4000);}
async function cmd(c){const r=await fetch('/cmd?c='+encodeURIComponent(c));return await r.text();}
async function init(){
  const t=await cmd('jog list'); log(t);
  for(const m of t.matchAll(/jog list: (\w+) servo (\d+) start (-?\d+) limits (-?\d+)\.\.(-?\d+)/g))
    servos[m[1]]={start:+m[3],lo:+m[4],hi:+m[5]};
  marks=await (await fetch('/marks')).json();
  const box=$('servos');
  for(const n of Object.keys(servos)){const b=document.createElement('button');b.textContent=n;b.id='s_'+n;b.onclick=()=>pick(n);box.appendChild(b);}
  if(!Object.keys(servos).length) log('No servos listed - is the board on, running the bc_eye build?');
  showMarks();
}
async function pick(n){stop();cur=n;start=servos[n].start;
  document.querySelectorAll('#servos button').forEach(b=>b.classList.toggle('sel',b.id=='s_'+n));
  log(await cmd('act on')); log(await cmd('oe on')); await go(start);}
async function go(a){if(!cur)return;a=Math.max(0,Math.min(180,a));const t=await cmd('jog '+cur+' '+a);log(t);
  if(/jog: servo/.test(t)){angle=a;show();}else{stop();}}
function show(){$('angle').textContent=cur+'  '+angle+'°';const s=servos[cur];
  $('info').innerHTML='start '+s.start+', firmware limits '+s.lo+'..'+s.hi+((angle<s.lo||angle>s.hi)?' <span class=warn>OUTSIDE ITS LIMITS</span>':'');}
function step(d){if(angle===null)return;go(angle+d);}
function creep(d){stop();timer=setInterval(()=>step(d),400);}
function stop(){if(timer){clearInterval(timer);timer=null;}}
async function limp(){stop();log(await cmd('jog off'));}
async function mark(which){if(!cur||angle===null)return;marks[cur]=marks[cur]||{};marks[cur][which]=angle;
  await fetch('/mark?s='+cur+'&w='+which+'&a='+angle);showMarks();log('marked '+cur+' '+which+' = '+angle);}
function showMarks(){$('marks').innerHTML='<b>marks</b>: '+Object.entries(marks).map(([k,v])=>k+' '+(v.low??'?')+'..'+(v.high??'?')).join(' &nbsp; ');}
document.addEventListener('keydown',e=>{if(e.code=='Space'){e.preventDefault();stop();}});
setInterval(()=>{if(cur&&angle!==null&&!timer)cmd('jog '+cur+' '+angle);},10000); // keep the hold alive
init();
</script>"""


def load_marks():
    try:
        with open(MARKS) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, body, ctype="text/plain"):
        data = body.encode()
        self.send_response(200)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        if u.path == "/":
            self.send(PAGE, "text/html")
        elif u.path == "/cmd":
            c = q.get("c", [""])[0]
            if not re.fullmatch(r"(jog [a-z]+( -?\d+)?|act on|oe on)", c):
                self.send("refused: " + c)
                return
            out = board(c, 0.6 if c == "jog list" else 0.25)
            self.send(re.sub(r"\[\s*\d+\] ", "", out).strip() or "(no answer)")
        elif u.path == "/marks":
            self.send(json.dumps(load_marks()), "application/json")
        elif u.path == "/mark":
            m = load_marks()
            s, w, a = q["s"][0], q["w"][0], int(q["a"][0])
            m.setdefault(s, {})[w] = a
            m.setdefault("_when", {})[s] = time.strftime("%Y-%m-%d %H:%M")
            with open(MARKS, "w") as f:
                json.dump(m, f, indent=2)
            self.send("ok")
        else:
            self.send_response(404)
            self.end_headers()


def main():
    print(f"BC-EYE jog on http://localhost:{PORT}  (Ctrl-C to stop; the held servo goes limp on its own in 20 s)")
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        board("jog off")


if __name__ == "__main__":
    main()
