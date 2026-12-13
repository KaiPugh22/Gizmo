"""Finish the cap, leaf and clamp and leave both racks in the plate, uncut (Kai, 2026-12-11, after a second 0.8 bit
broke in the rack teeth: "it's broken off again. I don't think this is going to work.").

    ~/.local/share/crown-cad/bin/python -I hardware/cnc/wing_alu5_nest/finish_without_racks.py

Reads nc/2_SETUP2_TOP_UP_ALL_IN_ONE_ORIGIN_FRONT_LEFT.cnc and writes its sections after the teeth (chamfer and
countersinks, engraving, outlines, freeing) with every RACK block taken out: the two racks' outline channels and
finishing laps, and the racks' own freeing laps. Nothing else changes. The racks stay joined to the plate all round,
with their tip channels and holes already cut, for another go at the teeth later.
It checks that only whole rack blocks were removed and that every block that stays starts from the same safe height,
feed, spindle speed and motion mode as in the reviewed file. README.md, "After the broken bit".
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
NC = os.path.join(HERE, "nc")
SRC = os.path.join(NC, "2_SETUP2_TOP_UP_ALL_IN_ONE_ORIGIN_FRONT_LEFT.cnc")
PLAIN = re.compile(r"^[^()]*\([^()]*\)\s*$")
START = re.compile(r"^\(((right|left) (cap|leaf|clamp|rack) - outline|Freeing, )")
RACK = re.compile(r"^\(((right|left) rack - outline|Freeing, the part - )")


def state_walk(lines):
    """Modal state before each line: (x, y, z, f, s, g)."""
    st = dict(x=None, y=None, z=None, f=None, s=None, g=None)
    out = []
    for l in lines:
        out.append(dict(st))
        c = re.sub(r"\(.*$", "", l)
        for k, v in re.findall(r"([XYZFS])([-+]?\d*\.?\d+)", c):
            st[k.lower()] = float(v)
        m = re.findall(r"\bG([0123])\b", c)
        if m:
            st["g"] = int(m[-1])
    return out


def build(ls, sec, engraving):
    s3, s4, s5 = ls[sec[2]:sec[3]], (ls[sec[3]:sec[4]] if engraving else []), ls[sec[4]:]
    end = max(i for i, l in enumerate(s5) if l.startswith("G0 Z20"))
    starts = [i for i, l in enumerate(s5[:end]) if START.match(l)]
    pre = s5[:starts[0]]
    kept, dropped, blocks = list(pre), [], []
    st5 = state_walk(s5)
    for n, i0 in enumerate(starts):
        i1 = starts[n + 1] if n + 1 < len(starts) else end
        blk = s5[i0:i1]
        is_rack = bool(RACK.match(blk[0]))
        # every block must begin and end clear of the metal, or taking one out would change what the next one does
        z_in, z_out = st5[i0]["z"], st5[i1]["z"]
        assert z_in is not None and z_in >= 2.0 and z_out >= 2.0, (blk[0][:60], z_in, z_out)
        first_xy = next(l for l in blk if re.search(r"[XY]", re.sub(r"\(.*$", "", l)))
        assert re.sub(r"\(.*$", "", first_xy).strip().startswith("G0"), first_xy
        blocks.append((blk[0][:70], is_rack, len(blk)))
        if is_rack:
            dropped.append((i0, i1))
        else:
            kept += blk
    kept += s5[end:]
    # modal state at the start of every kept block is what it was in the reviewed file
    new_starts = [i for i, l in enumerate(kept[:len(kept)]) if START.match(l)]
    stn = state_walk(kept)
    old_kept_starts = [i for i in starts if not RACK.match(s5[i])]
    assert len(new_starts) == len(old_kept_starts)
    for a, b in zip(old_kept_starts, new_starts):
        assert s5[a] == kept[b]
        for k in ("s", "g"):
            assert st5[a][k] == stn[b][k], (s5[a][:50], k, st5[a][k], stn[b][k])
        assert stn[b]["z"] >= 2.0
        # the first feed move of the block must carry its own F, so a removed block's feed cannot leak into it
        blk_end = next((x for x in new_starts if x > b), len(kept))
        first_feed = next(l for l in kept[b:blk_end] if re.match(r"^G[123]\b", re.sub(r"\(.*$", "", l).strip()))
        assert "F" in re.sub(r"\(.*$", "", first_feed), (kept[b][:50], first_feed)
    title = ("(WING NEST, 5 mm 6061 L PLATE - SETUP 2, FINISH WITHOUT THE RACKS%s: chamfer and countersinks T3, %soutlines and freeing of the CAP, LEAF and CLAMP with T1 - "
             "ORIGIN AT THE FRONT-LEFT, same zero: do not move the plate or re-zero XY)" % ("" if engraving else ", NO ENGRAVING", "cap engraving T2, " if engraving else ""))
    hdr = [title,
           "(BOTH RACKS STAY IN THE PLATE, UNCUT: their outline channels and freeing laps are taken out of this file. Their tip channels and holes are already cut. The 0.8 bit is not used)",
           "(SAME MOVES AS THE REVIEWED FILE for everything else, in the same order. The last section frees the cap, the leaf and the clamp onto the tape; lift them off, then the plate with the racks still in it)"]
    out = hdr + s3 + s4 + kept
    bad = [i + 1 for i, l in enumerate(out) if ("(" in l or ")" in l) and not PLAIN.match(l)]
    assert not bad, "comment with a bracket inside it on lines %s" % bad[:5]
    # only whole rack blocks were removed: put them back and the reviewed section returns
    back, k = list(pre), 0
    for n, i0 in enumerate(starts):
        i1 = starts[n + 1] if n + 1 < len(starts) else end
        back += s5[i0:i1]
    back += s5[end:]
    assert back == s5
    tools = [re.search(r"T(\d+)\s*M6", l).group(1) for l in out if re.search(r"T\d+\s*M6", re.sub(r"\(.*$", "", l))]
    assert "4" not in tools, tools
    return out, blocks, tools


def main():
    ls = open(SRC).read().splitlines()
    sec = [i for i, l in enumerate(ls) if l.startswith("(===")]
    assert len(sec) == 5
    for eng in (True, False):
        out, blocks, tools = build(ls, sec, eng)
        f = "2R3_FINISH_cap_leaf_clamp_RACKS_LEFT_IN%s_ORIGIN_FRONT_LEFT.cnc" % ("" if eng else "_no_engraving")
        open(os.path.join(NC, f), "w").write("\n".join(out) + "\n")
        print("%s: %d lines, tools T%s; kept %d blocks, removed %d rack blocks (%d lines)" % (
            f, len(out), ", T".join(tools), sum(1 for b in blocks if not b[1]), sum(1 for b in blocks if b[1]), sum(b[2] for b in blocks if b[1])))
    for b in blocks:
        print("   %s %5d lines  %s" % ("REMOVED" if b[1] else "kept   ", b[2], b[0]))
    sys.exit(0)


if __name__ == "__main__":
    main()
