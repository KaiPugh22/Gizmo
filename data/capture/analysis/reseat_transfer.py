#!/usr/bin/env python3
"""Does a closure calibration survive the crown coming off and going back on?

Replays the closure detector over every labelled eyecal capture on record, with the
fitter the calibration actually uses (software/firmware/bc_eye/tools/fit.py), and asks
four things of a threshold set that never saw the capture it is scored on:

  one capture    fitted on ONE other capture     - what calibrate.py did until 2026-12-14
  pooled         fitted on ALL the other captures - what it does now
  as shipped     the compiled defaults, 300 / 200 / 185
  own refit      fitted on the capture itself     - the ceiling, and not a fair test

each with mains taken out before the half-second statistics, and without. Every score is
summed over five alignments of the half-second grid. The write-up is
software/firmware/bc_eye/docs/seat-check.md.

    ../../../software/firmware/bc_eye/.venv/bin/python3 reseat_transfer.py

Prints the table and writes reseat_transfer.json beside itself.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(
    HERE, "..", "..", "..", "software", "firmware", "bc_eye", "tools")))
import fit as F  # noqa: E402

SHIPPED = {"eyes_rise_uv": 300.0, "eyes_rise_max_uv": 2500.0, "eyes_plateau_uv": 200.0,
           "eyes_hold_s": 3.0, "eyes_quiet_uv": 185.0}


def tally(rows):
    hits = sum(r["hits"] for r in rows)
    of = sum(r["of"] for r in rows)
    false = sum(r["false"] for r in rows)
    return {"caught": hits, "of": of, "false": false,
            "caught_pct": round(100.0 * hits / of, 1),
            "false_per_100": round(100.0 * false / of, 1)}


def run(label):
    grid, members, left_out = F.pool_scores(F.eyecal_pool())
    caps = sorted({m["capture"] for m in members})
    out = {"captures": caps,
           "left_out": sorted({m["capture"] for m in left_out} - set(caps))}

    one, pooled, shipped, own = [], [], [], []
    per_capture = {}
    for held in caps:
        test = [m for m in members if m["capture"] == held]
        rest = [m for m in members if m["capture"] != held]
        # pooled: every other capture together
        mid, _, _ = F.pool_choose(grid, rest)
        got = [F.score_member(m, mid) for m in test]
        pooled += got
        per_capture[held] = {"pooled": tally(got), "pooled_set": mid}
        # one capture: each other capture alone, in turn
        for src in caps:
            if src == held:
                continue
            mid1, _, _ = F.pool_choose(grid, [m for m in members if m["capture"] == src])
            one += [F.score_member(m, mid1) for m in test]
        shipped += [F.score_member(m, SHIPPED) for m in test]
        mid_own, _, _ = F.pool_choose(grid, test)
        own += [F.score_member(m, mid_own) for m in test]
    out.update(one_capture=tally(one), pooled=tally(pooled), shipped=tally(shipped),
               own_refit=tally(own), per_capture=per_capture)
    print(f"\n{label}: {len(caps)} captures, {len(members)} forehead channels, "
          f"{len(F.ALIGN_S)} alignments each")
    for name, key in (("fitted on one other capture", "one_capture"),
                      ("fitted on all the others", "pooled"),
                      ("as shipped, 300/200/185", "shipped"),
                      ("own refit (ceiling)", "own_refit")):
        r = out[key]
        print(f"  {name:30s} {r['caught_pct']:5.1f}% caught   "
              f"{r['false_per_100']:4.1f} false per 100 closures   "
              f"({r['caught']}/{r['of']}, {r['false']})")
    return out


def main():
    result = {"mains_removed": run("mains removed (as it runs now)")}
    # The same again on the statistic as it was: peak-to-peak with the mains left in.
    real = F.demains
    F.demains = lambda x, fs=F.FS, tail=None: (np.asarray(x, dtype=np.float64),
                                                 np.zeros(0))
    try:
        result["mains_left_in"] = run("mains left in (as it ran before)")
    finally:
        F.demains = real
    with open(os.path.join(HERE, "reseat_transfer.json"), "w") as fh:
        json.dump(result, fh, indent=2)
    plot(result["mains_removed"])


def plot(r):
    """The four rows as two small bar charts, one measure each. No second axis."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path

    rows = [("Fitted on one other seat", "how it worked until now", "one_capture"),
            ("Fitted on all the other seats", "how it works now", "pooled"),
            ("Compiled defaults", "300 / 200 / 185, from one capture", "shipped"),
            ("Refitted on that seat itself", "the ceiling - not held out", "own_refit")]
    ink, dim, grid, blue = "#191919", "#666666", "#e6e6e6", "#257de0"
    fig, axes = plt.subplots(1, 2, figsize=(11.0, 3.9), dpi=200,
                             gridspec_kw={"wspace": 0.2, "left": 0.26, "right": 0.97,
                                          "top": 0.74, "bottom": 0.14})
    panels = [("Closures caught, %", "caught_pct", 100.0, "{:.1f}%"),
              ("False fires per 100 closures", "false_per_100", 10.0, "{:.1f}")]
    for ax, (title, key, top, fmt) in zip(axes, panels):
        ax.set_xlim(0, top)
        ax.set_ylim(len(rows) - 0.45, -0.55)
        thick = 0.42
        px = ax.transData.transform([(0, 0), (top, 0)])
        radius = 4.0 * top / max(1.0, (px[1][0] - px[0][0]) / 2.0)   # 4 px at 200 dpi/2
        for i, (_, _, name) in enumerate(rows):
            v = r[name][key]
            lo, hi = i - thick / 2, i + thick / 2
            if v > 0:
                rr = min(radius, v)
                # square at the baseline, rounded at the data end
                verts = [(0, lo), (v - rr, lo), (v, lo), (v, lo + thick * 0.3),
                         (v, hi - thick * 0.3), (v, hi), (v - rr, hi), (0, hi), (0, lo)]
                codes = [Path.MOVETO, Path.LINETO, Path.CURVE3, Path.CURVE3, Path.LINETO,
                         Path.CURVE3, Path.CURVE3, Path.LINETO, Path.CLOSEPOLY]
                ax.add_patch(PathPatch(Path(verts, codes), facecolor=blue, edgecolor="none"))
            ax.text(v + top * 0.015, i, fmt.format(v), va="center", ha="left",
                    fontsize=10, color=ink)
        ax.set_title(title, loc="left", fontsize=10.5, color=ink, pad=8)
        ax.set_yticks([])
        ax.tick_params(axis="x", colors=dim, labelsize=8.5, length=0)
        ax.xaxis.grid(True, color=grid, linewidth=0.8)
        ax.set_axisbelow(True)
        for side in ("top", "right", "bottom", "left"):
            ax.spines[side].set_visible(False)
        ax.axvline(0, color=dim, linewidth=0.8)
    for i, (label, sub, _) in enumerate(rows):
        axes[0].text(-0.035, i - 0.12, label, transform=axes[0].get_yaxis_transform(),
                     ha="right", va="center", fontsize=10.5, color=ink,
                     fontweight="bold" if i == 1 else "normal")
        axes[0].text(-0.035, i + 0.2, sub, transform=axes[0].get_yaxis_transform(),
                     ha="right", va="center", fontsize=8.5, color=dim)
    fig.text(0.03, 0.93, "Does a closure calibration survive the crown going back on?",
             fontsize=13, color=ink, fontweight="bold")
    fig.text(0.03, 0.865, f"Each of {len(r['captures'])} labelled captures scored with "
             f"thresholds that never saw it, at 5 alignments of the half-second grid. "
             f"One wearer, two evenings, ear-clip reference.",
             fontsize=9, color=dim)
    out = os.path.normpath(os.path.join(HERE, "..", "..", "..", "software", "firmware",
                                        "bc_eye", "docs", "seat-check-held-out.png"))
    fig.savefig(out, facecolor="white")
    print(f"\nfigure -> {out}")


if __name__ == "__main__":
    main()
