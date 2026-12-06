"""
The rest of the top side after Kai stopped the earlier top program (the
Fusion-ordered one, now superseded/before_eye_bore/block1_TOP_w151_7_adaptive.cnc)
at 41%, inside its op 4. Writes nc/block1_TOP_resume.cnc: part by part,
ring_nc.py's finishing round the part and Fusion's passes 5 and 6 inside it,
then the pilot holes. README.md, "Resuming the top side", says why it is safe.

    ~/.local/share/crown-cad/bin/python -I mechanical/master/mill_block1/resume_top.py
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import holes_nc as H      # noqa: E402
import ring_nc as RN      # noqa: E402
import nc_sim as N        # noqa: E402

STOPPED = os.path.join(HERE, "superseded", "before_eye_bore", "block1_TOP_w151_7_adaptive.cnc")
DONE_UP_TO = "(4 Finish walls round the parts)"       # everything before this was certainly cut


def cut_so_far():
    """The block as the stopped program left it, counting only what came
    before DONE_UP_TO (less than was really cut, which only adds pecks)."""
    lines = open(STOPPED).read().splitlines()
    k = lines.index(DONE_UP_TO)
    import tempfile
    surf = N.np.zeros((int(round(N.W / N.PX)), int(round(N.L / N.PX))))
    with tempfile.NamedTemporaryFile("w", suffix=".cnc") as fh:
        fh.write("\n".join(lines[:k])); fh.flush()
        pts, _, _ = N.moves(fh.name)
    N.cut(surf, pts, 0, lambda x, y: (x, y))
    return surf


def main():
    LAY = json.load(open(os.path.join(HERE, "block1_layout.json")))
    parts_dir = os.path.join(HERE, "nc", "parts")
    top_body = H.moved_x(H.body(os.path.join(parts_dir, "block1_1_top.cnc")), LAY.get("shift_x", 0.0))
    top_env, bot_env = N.envelopes()
    P = {n: RN.Part(n, top_env, bot_env) for n in LAY["parts"]}
    boxes = {n: LAY["parts"][n]["box"] for n in LAY["parts"]}
    inside = {n: [] for n in P}
    for t in ["5 Finish walls inside the parts", "6 Finish tops and floors"]:
        for c in RN.chunks(RN.op_lines(top_body, t), lambda x, y: (x, y), boxes):
            if c["part"]:
                inside[c["part"]].append(c)
    A = H.header(os.path.join(parts_dir, "block1_1_top.cnc"),
                 "block 1 TOP SIDE, RESUMED - the rest after the stop at 41%: finishing part by part, then the pilot holes")
    A += ["G90 G94", "G17", "G21"] + H.tool_block(20, 12000, "Finishing - T20")[1:]
    A.append("G0 Z%.1f" % RN.SAFE)
    for n in RN.order({n: P[n].centre for n in P}, (0.0, 0.0)):
        A += ["", "(Finish round the part - %s - contours 12 deep)" % n, "G0 Z%.1f" % RN.SAFE]
        lines, _ = RN.finish_code("top", P[n].finish_paths("top", 0.0, RN.TOP_FINISH[-1], RN.TOP_FINISH), RN.surface_z("top"), None)
        A += lines + ["G0 Z%.1f" % RN.SAFE]
        A += ["", "(Inside the part - %s - Fusion's passes 5, 6)" % n]
        for c in inside[n]:
            A += RN.chunk_code(c)
    A += H.end_block()
    drills, _, _ = H.plan()
    for _, tn, _, _ in H.PILOTS:
        items = [h for h in drills["top"] if h["T"] == tn]
        if items:
            A += H.drill_section("top", items, tn)
    A += ["G28", "M30", ""]
    pl, ot, sl = H.analyse(A, lambda x, y: (x, y), surf=cut_so_far())
    A = H.make_safe(A, pl, ot, sl)
    print("resume: moves down onto wood made safe %d, steep moves slowed %d, other rapids into wood %d"
          % (len([k for k in pl if k != "_patch"]), len(sl), len(ot)))
    H.write_program(os.path.join(HERE, "nc", "block1_TOP_resume.cnc"), A)


if __name__ == "__main__":
    main()
