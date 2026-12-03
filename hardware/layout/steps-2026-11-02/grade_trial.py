#!/usr/bin/env python3
"""BC-EYE: grade one routed trial board with KiCad's own DRC, at the board's rules and at JLC's.

    python3 grade_trial.py RUN_DIR

RUN_DIR holds out.kicad_pcb, .kicad_pro, .kicad_dru and fp-lib-table, as route_trial.sh leaves them.
Works in RUN_DIR/board and RUN_DIR/jlc on copies. Refills the zones, so nets closed only through
a pour count as closed. The JLC copy sets clearance 0.1, hole clearance 0.2, hole to hole 0.2,
track 0.09, via 0.25, in the .kicad_pro only. Prints violation counts and the nets KiCad calls open.
"""
import collections
import json
import os
import re
import shutil
import subprocess
import sys

CLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
SHOW = ("clearance", "hole_clearance", "hole_to_hole", "shorting_items", "tracks_crossing", "track_width",
        "via_diameter", "annular_width", "copper_edge_clearance", "items_not_allowed", "solder_mask_bridge",
        "starved_thermal", "zones_intersect")


def drc(run, sub, jlc):
    d = os.path.join(run, sub)
    os.makedirs(d, exist_ok=True)
    for ext in (".kicad_pcb", ".kicad_dru", ".kicad_pro"):
        shutil.copyfile(os.path.join(run, "out" + ext), os.path.join(d, "j" + ext))
    shutil.copyfile(os.path.join(run, "fp-lib-table"), os.path.join(d, "fp-lib-table"))
    if jlc:
        p = os.path.join(d, "j.kicad_pro")
        j = json.load(open(p))
        r = j["board"]["design_settings"]["rules"]
        r.update(min_hole_clearance=0.2, min_hole_to_hole=0.2, min_track_width=0.09, min_via_diameter=0.25)
        j["net_settings"]["classes"][0]["clearance"] = 0.1
        json.dump(j, open(p, "w"), indent=1)
    subprocess.run([CLI, "pcb", "drc", "--refill-zones", "--format", "json", "--severity-all", "--all-track-errors",
                    "-o", "drc.json", "j.kicad_pcb"], cwd=d, capture_output=True)
    return json.load(open(os.path.join(d, "drc.json")))


def nets_open(d):
    out = collections.Counter()
    for v in d["unconnected_items"]:
        names = [m for it in v["items"] for m in re.findall(r"\[([^\]]*)\]", it["description"])]
        out[names[0] if names else "?"] += 1
    return out


def main():
    run = sys.argv[1].rstrip("/")
    for sub, jlc in (("board", False), ("jlc", True)):
        d = drc(run, sub, jlc)
        c = collections.Counter(v["type"] for v in d["violations"] if v["severity"] == "error")
        print(f"{os.path.basename(run)} {sub}: errors " + ", ".join(f"{k} {n}" for k, n in c.most_common()))
        print("   open per KiCad: %d nets, %d links: %s" % (len(nets_open(d)), len(d["unconnected_items"]), dict(nets_open(d))))
        if jlc:
            for v in d["violations"]:
                if v["type"] in SHOW and v["severity"] == "error" and v["type"] != "track_width":
                    print("   ", v["type"], v["description"][:70], [i["description"][:44] for i in v["items"]],
                          round(v["items"][0]["pos"]["x"] - 170, 2), round(v["items"][0]["pos"]["y"] - 20, 2))


main()
