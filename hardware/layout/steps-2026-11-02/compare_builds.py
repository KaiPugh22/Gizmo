#!/usr/bin/env python3
"""BC-EYE: are two builds of the board the same geometry? Plain Python, reads text only.

    compare_builds.py A.kicad_pcb B.kicad_pcb

KiCad gives every new item a random id, and sorts items that tie on everything else by that id, so
two good builds differ byte for byte. This parses both files, drops the ids (uuid, tstamp, group
member lists), sorts items at the levels where their order means nothing, and compares what is left.
Point lists keep their order. Exit 0 same, 1 different; a difference is printed, shortest item first.
"""
import collections
import re
import sys

DROP = {"uuid", "tstamp"}
UNORDERED = {"kicad_pcb", "footprint", "group", "zone"}     # children here may be in any order
TOKEN = re.compile(r'\s*("(?:[^"\\]|\\.)*"|[()]|[^\s()"]+)')


def parse(text):
    stack, cur = [], []
    pos, end = 0, len(text.rstrip())
    while pos < end:
        m = TOKEN.match(text, pos)
        if not m:
            raise ValueError(f"cannot read at {pos}")
        pos = m.end()
        t = m.group(1)
        if t == "(":
            stack.append(cur)
            cur = []
        elif t == ")":
            done, cur = cur, stack.pop()
            cur.append(done)
        else:
            cur.append(t)
    return cur[0]


def canon(node):
    """Text of a node with its ids dropped and its loose children sorted."""
    if not isinstance(node, list):
        return node
    head = node[0] if node and isinstance(node[0], str) else ""
    if head == "members":
        return f"(members {len(node) - 1})"     # ids of the group's items
    kids = [canon(k) for k in node if not (isinstance(k, list) and k and k[0] in DROP)]
    if head in UNORDERED:
        first = kids[:2] if head in ("footprint", "group") else kids[:1]
        kids = first + sorted(kids[len(first):])
    return "(" + " ".join(kids) + ")"


def items(path):
    with open(path) as f:
        root = parse(f.read())
    out = collections.Counter()
    for kid in root[1:]:
        out[canon(kid) if isinstance(kid, list) else kid] += 1
    return out


def name(item):
    return " ".join(item.split()[:3])[:70]


def main():
    a, b = items(sys.argv[1]), items(sys.argv[2])
    only_a, only_b = sorted(a - b, key=len), sorted(b - a, key=len)
    kinds = collections.Counter(k.split()[0].lstrip("(") for k in a.elements())
    print(f"items: {sum(a.values())} and {sum(b.values())}. Kinds in A: {dict(sorted(kinds.items()))}")
    print(f"only in A: {len(only_a)}, only in B: {len(only_b)}")
    for k in only_a[:15]:
        print("  A", name(k), "...")
    for k in only_b[:15]:
        print("  B", name(k), "...")
    print("SAME GEOMETRY" if not only_a and not only_b else "DIFFERENT")
    return 0 if not only_a and not only_b else 1


if __name__ == "__main__":
    sys.exit(main())
