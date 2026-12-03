#!/usr/bin/env python3
"""BC-EYE: the four power part changes of 2026-11-02, on a netlist.txt and parts.csv.

    python3 apply_parts.py HW_DIR

HW_DIR holds netlist.txt and parts.csv. Run it on a copy. It touches the designator rows in
parts.csv and the lines of netlist.txt that state these parts' value and code. Its other prose
(sink capacitance sums, line fee counts) is the design notes' job, not this step's.

    C111  22 uF 10 V 0603, C86295 (same land)
    R79   0.5R 1206, C2934295 (same land)
    R76, R77  10R 0402, C25077 (bigger land; footprint comes from the package column)

Repeatable: a text already changed counts as done. An expected text that is in neither form
stops the run with nothing written.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROWS = {  # designator: (value, package, lcsc)
    "C111": ("22uF 10V X5R", "0603", "C86295"),
    "R79": ("0.5R 1%", "1206", "C2934295"),
    "R76": ("10R 1%", "0402", "C25077"),
    "R77": ("10R 1%", "0402", "C25077"),
}
TEXT = [  # (old, new) in netlist.txt, each must occur exactly once
    ("through R76 || R77 (two 10R 0201\n    off the panel, 5R)", "through R76 || R77 (two 10R 0402,\n    C25077, 5R)"),
    ("    C12, C111                    4.7 uF 16 V 0603: on V5, which a hot-plug can ring\n",
     "    C12                          4.7 uF 16 V 0603, and C111, 22 uF 10 V 0603: on V5, which a hot-plug can ring\n"),
    ("  R79.1                  (1R 1206, C17928 - damping leg", "  R79.1                  (0.5R 1206, C2934295 - damping leg"),
    ("  C111.1                 (U6's own CIN, 4.7 uF 16 V 0603, C19666, AT the VIN pin",
     "  C111.1                 (U6's own CIN, 22 uF 10 V 0603, C86295, AT the VIN pin"),
    ("  R76.2, R77.2           (10R 0201, C106226, in parallel", "  R76.2, R77.2           (10R 0402, C25077, in parallel"),
]


def main() -> int:
    hw = Path(sys.argv[1])
    src = (hw / "netlist.txt").read_text()
    out = src
    for old, new in TEXT:
        n = out.count(old)
        if n == 1:
            out = out.replace(old, new)
        elif not (n == 0 and out.count(new) == 1):
            print(f"REFUSED: netlist.txt has {n} of {old!r}", file=sys.stderr)
            return 1

    raw = (hw / "parts.csv").read_text()
    lines = raw.splitlines(keepends=True)
    seen = set()
    for i, line in enumerate(lines):
        if line.startswith("#") or "," not in line:
            continue
        ref = line.split(",", 1)[0]
        if ref not in ROWS:
            continue
        row = line.split(",", 4)    # ref, value, package, lcsc, the rest stays as written
        if len(row) != 5:
            print(f"REFUSED: parts.csv row for {ref} is short", file=sys.stderr)
            return 1
        row[1], row[2], row[3] = ROWS[ref]
        lines[i] = ",".join(row)
        seen.add(ref)
    if seen != set(ROWS):
        print(f"REFUSED: parts.csv is missing {sorted(set(ROWS) - seen)}", file=sys.stderr)
        return 1

    (hw / "netlist.txt").write_text(out)
    (hw / "parts.csv").write_text("".join(lines))
    print(f"parts: {', '.join(sorted(ROWS))} set in {hw}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
