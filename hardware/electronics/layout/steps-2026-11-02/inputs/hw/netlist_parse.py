#!/usr/bin/env python3
"""Parse the plain-text Tarot Crown netlist into machine-readable forms.

The source netlist is written for humans: pin NAMES not numbers, ranges like
`D14-D29.VDD`, inline notes, `(DNP)` markers and arrow chains. This turns it
into JSON/CSV, and into a KiCad netlist skeleton.

It deliberately reports every line it could not interpret rather than dropping
it silently - a netlist tool that quietly loses a connection is worse than no
tool at all.

Usage:
    python netlist_parse.py netlist.txt [-o outdir]
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

# A net name starts at column 0: uppercase letters, digits, underscore, dots.
NET_RE = re.compile(r"^([A-Z0-9][A-Z0-9_]*(?:\.\.[A-Z0-9_]+)?)\s*(\(.*\))?\s*$")
# A member reference: R12.1, U10.IN1P, J1.D+, U12./WP(IO2), SW1.A_COM
REF_RE = re.compile(r"\b([A-Z]{1,4}\d+)\.([A-Za-z0-9_/+\-]+(?:\([A-Za-z0-9]+\))?)")
# A bare range of designators: D14-D29, P8-P14, C22-C33
RANGE_RE = re.compile(r"\b([A-Z]{1,4})(\d+)\s*-\s*(?:[A-Z]{1,4})?(\d+)\b")
SECTION_RE = re.compile(r"^-{10,}$")
# Sections that are documentation, not connectivity. Their bodies are prose and
# tables and must never be read as nets.
PROSE_SECTION_RE = re.compile(r"^\d+\.\s+(ASSEMBLY SPLIT|CHECKLIST)\b", re.I)
# Unindented group labels in section 7 that look like net names but are headings.
GROUP_LABELS = {"I2C", "LEDS", "HAPTICS", "DEBUG", "QSPI", "ADS", "EPD"}
# A net name is a single ALL-CAPS token. Anything else unindented is a HEADING
# ("U10 control", "CHANNEL MAP", "DIFFERENTIAL INPUT FILTER") and must CLEAR the
# current net, or the lines beneath it silently join the net above. That bug class
# has bitten three times: 3V3_MCU absorbing 18 members, E_CH1 splitting in two,
# and REF_BUS swallowing the entire ADS1299 control group - which would have
# shorted ADS_START/RESET/PWDN/CLK together in the emitted KiCad netlist.
NET_NAME_RE = re.compile(r"^[A-Z][A-Z0-9_]*(?:\.\.[A-Z0-9_]+)?$")
# Section 7 style: "ADS_SCLK   U11 -> U10.SCLK" - net name then an arrow chain.
# Also bare chains: "U8.ISET  -> R11 -> GND_MAIN".
ARROW_RE = re.compile(r"->")
# Placeholder GPIO/AIN assignments: U11.<GPIO CHG_EEG>
PLACEHOLDER_RE = re.compile(r"\b([A-Z]{1,4}\d+)\.<\s*(GPIO|AIN)\s+([A-Za-z0-9_]+)\s*>")
# A bare list of designators with an implied pin 1: "P1, P2, P3, P4"
BARE_LIST_RE = re.compile(r"^([A-Z]{1,4}\d+)(\s*,\s*[A-Z]{1,4}\d+)+\s*$")
NAME_TOKEN_RE = re.compile(r"^([A-Z][A-Z0-9_]{2,})\s+(.*)$")
NOTE_MARKERS = ("[verify]", "(DNP)", "DNP")


# "P0.11" / "P1.07" are nRF52840 PORT names. Without this every prose mention of
# a port invents a phantom component called P0 or P1.
PORT_PREFIXES = {"P0", "P1"}


def _plausible_ref(ref: str) -> bool:
    """Reject part numbers misread as designators: ADS1299, FS8205A, DW01A, MCP73831."""
    if ref in PORT_PREFIXES:
        return False
    m = re.match(r"^([A-Z]{1,4})(\d+)$", ref)
    if not m:
        return False
    prefix, num = m.group(1), int(m.group(2))
    # real designators here are 1-3 digits; a 4-digit tail is a part number
    return num <= 999 and len(m.group(2)) <= 3


@dataclass
class Node:
    ref: str
    pin: str
    note: str = ""
    inferred: bool = False   # pin identity guessed, not stated in the source

    def key(self) -> tuple[str, str]:
        return (self.ref, self.pin)


@dataclass
class Net:
    name: str
    comment: str = ""
    section: str = ""
    nodes: list[Node] = field(default_factory=list)
    raw: list[str] = field(default_factory=list)

    @property
    def dnp(self) -> bool:
        return any("DNP" in n.note for n in self.nodes)


@dataclass
class ParseResult:
    nets: list[Net]
    unparsed: list[tuple[int, str]]
    sections: list[str]

    @property
    def components(self) -> dict[str, set[str]]:
        out: dict[str, set[str]] = {}
        for net in self.nets:
            for node in net.nodes:
                out.setdefault(node.ref, set()).add(node.pin)
        for ref in NETLESS:
            out.setdefault(ref, set())
        return out


def _expand_range(text: str) -> list[str]:
    """D14-D29 -> [D14, D15, ... D29]. Returns [] if not a range."""
    m = RANGE_RE.search(text)
    if not m:
        return []
    prefix, start, end = m.group(1), int(m.group(2)), int(m.group(3))
    if end < start or end - start > 200:
        return []
    return [f"{prefix}{i}" for i in range(start, end + 1)]


def _get_net(nets: list[Net], name: str, section: str) -> Net:
    for n in nets:
        if n.name == name:
            return n
    net = Net(name=name, section=section)
    nets.append(net)
    return net


def _chain_nodes(chunk: str, note: str) -> list[Node]:
    """Nodes from one link of an arrow chain."""
    out: list[Node] = []
    for m in PLACEHOLDER_RE.finditer(chunk):
        out.append(Node(m.group(1), f"<{m.group(2)} {m.group(3)}>", note or "unassigned pin"))
    if out:
        return out
    for m in REF_RE.finditer(chunk):
        if _plausible_ref(m.group(1)):
            out.append(Node(m.group(1), m.group(2), note))
    if out:
        return out
    # a bare designator, e.g. "R11" in "U8.ISET -> R11 -> GND_MAIN": two-terminal,
    # orientation inferred
    m = re.match(r"^([A-Z]{1,4}\d+)\b", chunk.strip())
    if m and not chunk.strip().startswith(("GND", "VBUS", "VBAT", "VSYS", "3V3", "1V8")):
        return [Node(m.group(1), "<unassigned>", note or "pin not yet assigned",
                     inferred=True)]
    return []


PAREN_RE = re.compile(r"\([^()]*\)")
_ASSIGN_RE = re.compile(
    r"((?:[A-Z]{1,4}\d+\.[A-Za-z0-9_+\-]+)(?:\s*,\s*[A-Z]{1,4}\d+\.[A-Za-z0-9_+\-]+)*)"
    r"\s*->\s*([A-Z][A-Z0-9_]{2,})\b")
# Mounting holes carry no net, so no node ever names them. Listing them here keeps them in
# crown.net, so a netlist import puts them on the board instead of leaving them out.
NETLESS = ("H1", "H2", "H3")

_KNOWN_PREFIX = ("U", "J", "R", "C", "D", "Q", "L", "F", "FB", "SW", "NT", "TP")


def _hoist_paren_assignments(line: str) -> tuple[str, list[tuple[str, list["Node"]]]]:
    """Treat parenthetical text as a COMMENT, except explicit "REF.PIN -> NET" assignments.

    Without this, "C10.1  (C10.2 -> GND_EEG)" put BOTH pins on the enclosing net, and a
    comment such as "(P1.07 -> U22.OE)" minted a part called P1. The assignments are
    returned so they land on the net they name; everything else in parentheses is dropped.
    """
    extras: list[tuple[str, list[Node]]] = []
    for group in PAREN_RE.findall(line):
        for m in _ASSIGN_RE.finditer(group):
            target = m.group(2)
            if re.fullmatch(r"[A-Z]{1,4}\d+", target):      # "-> U22" is a part, not a net
                continue
            nodes = [Node(r, pin, "") for r, pin in REF_RE.findall(m.group(1))
                     if re.match(r"[A-Z]+", r).group(0) in _KNOWN_PREFIX]
            if nodes:
                extras.append((target, nodes))
    return PAREN_RE.sub(" ", line).strip(), extras


def _parse_special(line: str, note: str) -> tuple[bool, list[tuple[str | None, list[Node]]]]:
    """Handle formats the simple member form misses. Returns (handled, [(net, nodes)])."""
    text = re.sub(r"\[verify\]|\(DNP\)|\((?:interrupt|both[^)]*)\)", "", line).strip()

    if ARROW_RE.search(text):
        name: str | None = None
        body = text
        m = NAME_TOKEN_RE.match(text)
        if m and "." not in m.group(1) and "->" not in m.group(1):
            name, body = m.group(1), m.group(2)
        links = [c.strip() for c in body.split("->") if c.strip()]
        if len(links) >= 2:
            if name is not None:
                # one named net joining every endpoint on the line
                nodes: list[Node] = []
                for link in links:
                    nodes.extend(_chain_nodes(link, note))
                return True, [(name, nodes)]
            # unnamed chain: each adjacent pair shares an implicit net
            out: list[tuple[str | None, list[Node]]] = []
            for a, b in zip(links, links[1:]):
                na, nb = _chain_nodes(a, note), _chain_nodes(b, note)
                if not na and not nb:
                    continue
                if not any(not x.inferred for x in na + nb):
                    continue  # prose, not a connection
                label = None
                for cand in (a, b):
                    if re.match(r"^(GND|VBUS|VBAT|VSYS|3V3|1V8)[A-Z0-9_]*$", cand.strip()):
                        label = cand.strip()
                if label:
                    out.append((label, na + nb))
                else:
                    out.append((f"_CHAIN:{a}>{b}", na + nb))
            return bool(out), out

    m = NAME_TOKEN_RE.match(text)
    if m and "," in m.group(2) and "." not in m.group(1):
        nodes: list[Node] = []
        for chunk in m.group(2).split(","):
            nodes.extend(_chain_nodes(chunk, note))
        if nodes:
            return True, [(m.group(1), nodes)]

    hits = list(PLACEHOLDER_RE.finditer(text))
    if hits:
        return True, [(None, [Node(m.group(1), f"<{m.group(2)} {m.group(3)}>",
                                   note or "unassigned pin") for m in hits])]

    # "J20.1  E_CH1" - a connector pin followed by the net it carries.
    m = re.match(r"^([A-Z]{1,4}\d+)\.([A-Za-z0-9_+\-]+)\s+([A-Z0-9][A-Z0-9_]{2,})"
                 r"\s*(?:\([^)]*\))?\s*$", text)
    if m and _plausible_ref(m.group(1)):
        return True, [(m.group(3), [Node(m.group(1), m.group(2), note)])]

    if BARE_LIST_RE.match(text):
        refs = [r.strip() for r in text.split(",")]
        return True, [(None, [Node(r, "1", note, inferred=True) for r in refs])]

    return False, []


def parse(path: Path) -> ParseResult:
    nets: list[Net] = []
    unparsed: list[tuple[int, str]] = []
    sections: list[str] = []
    current: Net | None = None
    section = ""
    in_header = True
    in_prose = False

    lines = path.read_text().splitlines()
    for lineno, line in enumerate(lines, 1):
        stripped = line.strip()
        if not stripped or SECTION_RE.match(stripped):
            continue
        # numbered section headings: "5. ADS1299 (U10)"
        if re.match(r"^\d+\.\s+\S", stripped):
            section = stripped
            sections.append(section)
            in_header = False
            in_prose = bool(PROSE_SECTION_RE.match(stripped))
            current = None
            continue
        if in_header or in_prose:
            continue
        if stripped.startswith(("[", "NOTE", "Note", "ALT", "Addresses", "Suggested", "Each island",
                               "Buffer wiring", "Guard:", "Optional", "Assign", "Keep NFC")):
            # prose and checklist lines: captured as notes on the current net if any
            if current is not None:
                current.raw.append(stripped)
            continue

        # A net header is unindented; members are indented.
        indented = line[:1] in (" ", "\t")
        if not indented:
            m = NET_RE.match(stripped)
            if m and m.group(1).upper() in GROUP_LABELS:
                current = None
                continue
            if not m and not ARROW_RE.search(stripped) and not BARE_LIST_RE.match(stripped):
                first = stripped.split()[0] if stripped.split() else ""
                if not NET_NAME_RE.match(first) or len(stripped.split()) > 1:
                    current = None
            if m:
                # Reuse an existing net of this name: a net can be introduced by a
                # connector pin line (section 5b) before its own header appears, and
                # appending a second Net with the same name silently splits it in two.
                current = _get_net(nets, m.group(1), section)
                if not current.comment:
                    current.comment = (m.group(2) or "").strip("() ")
                continue
            handled, extra = _parse_special(stripped, "")
            if handled:
                for net_name, nodes in extra:
                    if net_name is None:
                        continue
                    n = _get_net(nets, net_name, section)
                    n.nodes.extend(nodes)
                    n.raw.append(stripped)
                current = None
                continue
            # unindented but not a net name: a prose block like "U8 programming"
            if REF_RE.search(stripped):
                current = Net(name=f"_BLOCK:{stripped}", comment="prose block", section=section)
                nets.append(current)
                current.raw.append(stripped)
                continue
            unparsed.append((lineno, stripped))
            continue

        note = " ".join(t for t in NOTE_MARKERS if t in stripped)
        stripped, hoisted = _hoist_paren_assignments(stripped)
        for h_net, h_nodes in hoisted:
            hn = _get_net(nets, h_net, section)
            hn.nodes.extend(h_nodes)
            hn.raw.append(stripped)
        if not stripped:
            continue

        # Arrow chains and placeholders carry their own net name, so they are valid
        # even with no current net - section 7 is written entirely in that form.
        consumed, extra = _parse_special(stripped, note)
        if consumed:
            for net_name, nodes in extra:
                label = net_name or (current.name if current else None)
                if label and not label.startswith("_"):
                    for nd in nodes:
                        if nd.pin == "<unassigned>":
                            nd.pin = f"<{label}>"
                if net_name is None and current is None:
                    continue
                # An unnamed chain written under a net header belongs to that net
                # (e.g. "U18.OUT -> U17.VDD" beneath "1V8_PPG").
                if net_name and net_name.startswith("_CHAIN:") and current is not None:
                    net_name = None
                target = current if net_name is None else _get_net(nets, net_name, section)
                target.nodes.extend(nodes)
                target.raw.append(stripped)
            continue

        if current is None:
            unparsed.append((lineno, stripped))
            continue

        current.raw.append(stripped)
        found = False
        # Ranges first: "D14-D29.VDD", "C63-C78.1", "P8-P14, J10.1 (DNP), R31.1"
        for chunk in re.split(r",", stripped):
            chunk = chunk.strip()
            if not chunk:
                continue
            rng = _expand_range(chunk)
            if rng:
                pin_m = re.search(r"-\s*[A-Z]{1,4}\d+\.([A-Za-z0-9_/+\-]+)", chunk)
                pin = pin_m.group(1) if pin_m else "1"
                for ref in rng:
                    current.nodes.append(Node(ref, pin, note))
                found = True
                continue
            for m in REF_RE.finditer(chunk):
                if not _plausible_ref(m.group(1)):
                    continue
                current.nodes.append(Node(m.group(1), m.group(2), note))
                found = True
        if not found and not stripped.startswith(("->", "(")):
            unparsed.append((lineno, stripped))

    # de-duplicate nodes within a net, keeping order
    for net in nets:
        seen: set[tuple[str, str]] = set()
        unique: list[Node] = []
        for node in net.nodes:
            if node.key() in seen:
                continue
            seen.add(node.key())
            unique.append(node)
        net.nodes = unique

    return ParseResult(nets, unparsed, sections)


def write_json(result: ParseResult, out: Path) -> None:
    payload = {
        "sections": result.sections,
        "nets": [
            {
                "name": n.name, "comment": n.comment, "section": n.section, "dnp": n.dnp,
                "nodes": [{"ref": x.ref, "pin": x.pin, "note": x.note,
                           "inferred": x.inferred} for x in n.nodes],
            }
            for n in result.nets
        ],
        "components": {ref: sorted(pins) for ref, pins in sorted(result.components.items())},
        "unparsed": [{"line": ln, "text": t} for ln, t in result.unparsed],
    }
    out.write_text(json.dumps(payload, indent=2))


def write_csvs(result: ParseResult, outdir: Path) -> None:
    with (outdir / "nets.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["net", "section", "dnp", "ref", "pin_name", "inferred", "note"])
        for net in result.nets:
            for node in net.nodes:
                w.writerow([net.name, net.section, int(net.dnp), node.ref, node.pin,
                            int(node.inferred), node.note])
    with (outdir / "components.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["ref", "pin_count", "pins", "part", "footprint"])
        for ref, pins in sorted(result.components.items(), key=lambda kv: (kv[0][0], int(re.sub(r"\D", "", kv[0]) or 0))):
            w.writerow([ref, len(pins), " ".join(sorted(pins)), "", ""])


def write_kicad(result: ParseResult, out: Path, pinmap: dict[str, dict[str, str]]) -> int:
    """Emit a KiCad s-expression netlist. Pin NUMBERS come from `pinmap`.

    Any pin with no mapping is emitted with the name in `pinfunction` and a
    placeholder number, and counted - so the gap is visible, not silent.
    """
    missing = 0
    lines = ['(export (version "E")', "  (components"]
    for ref in sorted(result.components):
        entry = pinmap.get(ref, {})
        value = entry.get("_value") or entry.get("_part") or ref
        fp = entry.get("_footprint", "")
        fields = [(k, entry.get(f"_{k.lower()}", "")) for k in ("LCSC", "Fit")]
        fields = "".join(f' (field (name "{k}") "{v}")' for k, v in fields if v)
        lines.append(f'    (comp (ref "{ref}") (value "{value}")'
                     + (f' (footprint "{fp}")' if fp else "")
                     + (f" (fields{fields})" if fields else "") + ")")
    lines.append("  )")
    lines.append("  (nets")
    code = 0
    for net in result.nets:
        if net.name.startswith("_BLOCK:") or not net.nodes:
            continue
        code += 1
        lines.append(f'    (net (code "{code}") (name "{net.name}")')
        for node in net.nodes:
            num = pinmap.get(node.ref, {}).get(node.pin)
            if num is None:
                missing += 1
                num = f"?{node.pin}"
            # A pin name shared by several pads (ADS1299 AVDD x5, ISP1807 GND x10)
            # maps to a list: every one of those pads joins the net.
            for pad in (num if isinstance(num, list) else [num]):
                lines.append(f'      (node (ref "{node.ref}") (pin "{pad}") '
                             f'(pinfunction "{node.pin}"))')
        lines.append("    )")
    lines.append("  )")
    lines.append(")")
    out.write_text("\n".join(lines) + "\n")
    return missing


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("netlist", type=Path)
    ap.add_argument("-o", "--outdir", type=Path, default=Path("."))
    ap.add_argument("--emit-pinmap-template", action="store_true",
                    help="write pinmap.template.json: every ref and pin name, numbers blank")
    ap.add_argument("--pinmap", type=Path, default=None,
                    help="JSON: {ref: {_part, _footprint, <pinname>: <pinnumber>}}")
    args = ap.parse_args()
    args.outdir.mkdir(parents=True, exist_ok=True)

    result = parse(args.netlist)
    pinmap = json.loads(args.pinmap.read_text()) if args.pinmap and args.pinmap.exists() else {}

    if args.emit_pinmap_template:
        template = {}
        for ref, pins in sorted(result.components.items()):
            entry: dict[str, str] = {"_part": pinmap.get(ref, {}).get("_part", ""),
                                     "_footprint": pinmap.get(ref, {}).get("_footprint", "")}
            for pin in sorted(pins):
                entry[pin] = pinmap.get(ref, {}).get(pin, "")
            template[ref] = entry
        tpath = args.outdir / "pinmap.template.json"
        tpath.write_text(json.dumps(template, indent=2))
        print(f"  wrote {tpath.name}: {len(template)} components, "
              f"{sum(len(v)-2 for v in template.values())} pin names to number")

    write_json(result, args.outdir / "netlist.json")
    write_csvs(result, args.outdir)
    missing = write_kicad(result, args.outdir / "crown.net", pinmap)

    real = [n for n in result.nets if not n.name.startswith("_BLOCK:")]
    nodes = sum(len(n.nodes) for n in real)
    print(f"parsed {len(real)} nets, {nodes} nodes, {len(result.components)} components")
    print(f"  wrote netlist.json, nets.csv, components.csv, crown.net")
    if missing:
        print(f"  crown.net: {missing}/{nodes} pins have NO number yet "
              f"(emitted as ?NAME) - fill in a --pinmap to resolve")
    if result.unparsed:
        print(f"\n{len(result.unparsed)} lines not interpreted - CHECK THESE, "
              f"they may contain real connections:")
        for ln, text in result.unparsed:
            print(f"  line {ln}: {text[:96]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
