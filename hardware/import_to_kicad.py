#!/usr/bin/env python3
"""Import crown.net into the KiCad board - the scripted equivalent of
PCB Editor > File > Import > Netlist.

Run it with KiCad's own Python (it needs pcbnew). With the board closed:

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 \
        import_to_kicad.py crown.net "../PCB/EEG 1/EEG 1.kicad_pcb"

With it open in the PCB Editor, go through the MCP server's kicad_live.py, which saves
the editor, runs this, and reloads the editor with the result. KiCad stays open:

    python3 ~/KiCAD-MCP-Server/python/kicad_live.py run --board "../PCB/EEG 1/EEG 1.kicad_pcb" -- \
        python3 import_to_kicad.py crown.net "../PCB/EEG 1/EEG 1.kicad_pcb"

What it does, so a re-import never costs placement work:
  * a footprint already on the board with the SAME footprint keeps its position,
    rotation, side, tracks and everything else; only value, fields and pad nets change
  * a footprint whose land changed (0603 -> 0402, WSON-10 -> WSON-12 ...) is swapped
    for the new one AT THE OLD POSITION
  * a new designator goes to a staging grid below the board's existing parts
  * a designator no longer in the netlist is deleted, unless it has no connected pads:
    mounting holes and other board-only footprints you drew are kept
  * every pad gets the net crown.net gives it; a pad crown.net does not mention gets
    no net (mounting tabs, NC pads, the HJ-840's DEC and DCCH pads)
  * fit from parts.csv: DNP and HAND -> KiCad's DNP flag; HAND and PCB -> excluded from
    the position file and BOM, so a KiCad-made JLC CPL never asks them to place it
  * 4 copper layers, to match the sunstone panel

--fresh re-grids everything instead of keeping positions (for a board with no real
placement yet). A copy of the board is saved next to it before anything is written.

The schematic in that project is EMPTY: the design lives in netlist.txt. Never run
"Update PCB from Schematic" on this board - it would delete every footprint.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

import pcbnew

STOCK = Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints")
HERE = Path(__file__).resolve().parent
LOCAL_LIBS = {"Crown": HERE / "Crown.pretty"}


def parse_net(path: Path):
    text = path.read_text()
    comps = {}
    for m in re.finditer(r'\(comp \(ref "([^"]+)"\) \(value "([^"]*)"\)(?: \(footprint "([^"]*)"\))?'
                         r'(?: \(fields(.*?)\))?\)\n', text):
        fields = dict(re.findall(r'\(field \(name "([^"]+)"\) "([^"]*)"\)', m.group(4) or ""))
        comps[m.group(1)] = {"value": m.group(2), "footprint": m.group(3) or "", "fields": fields}
    nets = {}
    for m in re.finditer(r'\(net \(code "\d+"\) \(name "([^"]+)"\)(.*?)\n    \)', text, re.S):
        nets[m.group(1)] = re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', m.group(2))
    return comps, nets


def load_footprint(fpid: str):
    lib, name = fpid.split(":", 1)
    path = LOCAL_LIBS.get(lib, STOCK / f"{lib}.pretty")
    fp = pcbnew.FootprintLoad(str(path), name)
    if fp is None:
        raise SystemExit(f"footprint {fpid} not found in {path}")
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("netlist", type=Path)
    ap.add_argument("board", type=Path)
    ap.add_argument("--fresh", action="store_true", help="re-grid every footprint")
    args = ap.parse_args()

    # KiCad keeps its own copy in memory: writing the file under it loses one side's work.
    lock = args.board.with_name(f"~{args.board.name}.lck")
    if lock.exists() and not os.environ.get("KICAD_LIVE_EDIT"):
        print(f"ABORTED - {args.board.name} is open in KiCad ({lock.name} exists).")
        print("Run this through kicad_live.py (see the top of this file), or close the PCB Editor.")
        return 1

    comps, nets = parse_net(args.netlist)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = args.board.with_name(f"{args.board.stem}.before-import-{stamp}.kicad_pcb")
    shutil.copy2(args.board, backup)

    board = pcbnew.LoadBoard(str(args.board))
    board.SetCopperLayerCount(4)
    existing = {f.GetReference(): f for f in board.GetFootprints()}
    # Every footprint taken off the board stays referenced until the script ends.
    # Letting pcbnew's SWIG wrapper of a removed FOOTPRINT be garbage-collected
    # corrupts the type table (KiCad 10): the next FootprintLoad or GetPosition
    # comes back as a bare SwigPyObject.
    graveyard = []

    # Mounting holes, fiducials and logos are drawn on the board, not in the netlist.
    # Anything with no netlist entry AND no connected pad is left alone.
    def board_only(fp):
        return not any(p.GetNetCode() > 0 for p in fp.Pads())
    removed = sorted(r for r in existing if r not in comps and not board_only(existing[r]))
    for r in removed:
        graveyard.append(existing.pop(r))
        board.Remove(graveyard[-1])

    # Staging grid: below everything already on the board (or at the origin).
    ys = [f.GetPosition().y for f in existing.values()] if not args.fresh else []
    stage_y = (max(ys) + pcbnew.FromMM(15)) if ys else pcbnew.FromMM(20)
    # Shelf-packed by each footprint's own size, 1.5 mm apart, rows 150 mm wide.
    x0, gap, row_w = pcbnew.FromMM(10), pcbnew.FromMM(1.5), pcbnew.FromMM(150)
    cur_x, cur_y, row_h = x0, stage_y, 0
    order = sorted(comps, key=lambda r: (re.match(r"[A-Z]+", r).group(0) not in ("U", "J"),
                                         re.match(r"[A-Z]+", r).group(0), int(re.sub(r"\D", "", r))))

    added, swapped, kept = [], [], []
    placed = {}
    for ref in order:
        c = comps[ref]
        old = existing.get(ref)
        if old is not None and not args.fresh and str(old.GetFPID().GetUniStringLibId()) == c["footprint"]:
            fp = old
            kept.append(ref)
        else:
            fp = load_footprint(c["footprint"])
            fp.SetReference(ref)
            if old is not None and not args.fresh:
                fp.SetPosition(old.GetPosition())
                fp.SetOrientation(old.GetOrientation())
                if old.GetLayer() != fp.GetLayer():
                    fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
                graveyard.append(old)
                board.Remove(old)
                swapped.append(ref)
            else:
                if old is not None:
                    graveyard.append(old)
                    board.Remove(old)
                bb = fp.GetBoundingBox(False)
                w, h = bb.GetWidth(), bb.GetHeight()
                if cur_x > x0 and cur_x + w > x0 + row_w:
                    cur_x, cur_y, row_h = x0, cur_y + row_h + gap, 0
                off = fp.GetPosition() - bb.GetOrigin()      # anchor -> bbox corner
                fp.SetPosition(pcbnew.VECTOR2I(cur_x + off.x, cur_y + off.y))
                cur_x += w + gap
                row_h = max(row_h, h)
                added.append(ref)
            board.Add(fp)
        fp.SetValue(c["value"])
        for k, v in c["fields"].items():
            fp.SetField(k, v)
        # New fields default to visible silkscreen text. LCSC and Fit are data, not ink.
        for field in fp.GetFields():
            if field.GetName() in c["fields"]:
                field.SetVisible(False)
        fit = c["fields"].get("Fit", "")
        # HAND counts as DNP for the flag: JLC does not fit the hand-soldered headers
        # (J5, J6, J18, J22, J24), and the board carries DNP on them. fit == "DNP" alone
        # would clear that flag on the next import.
        fp.SetDNP(fit in ("DNP", "HAND"))
        off_order = fit in ("HAND", "PCB")
        fp.SetExcludedFromPosFiles(off_order or fit == "DNP")
        fp.SetExcludedFromBOM(off_order)
        placed[ref] = fp

    # Nets. Clear every pad first, then assign exactly what crown.net says.
    netinfo = {}
    for name in nets:
        ni = board.FindNet(name)
        if ni is None:
            ni = pcbnew.NETINFO_ITEM(board, name)
            board.Add(ni)
        netinfo[name] = ni
    for fp in placed.values():
        for pad in fp.Pads():
            pad.SetNetCode(0)
    missing = []
    for name, nodes in nets.items():
        for ref, num in nodes:
            pads = [p for p in placed[ref].Pads() if p.GetNumber() == num]
            if not pads:
                missing.append(f"{ref}.{num} ({name})")
            for p in pads:
                p.SetNet(netinfo[name])

    if missing:
        print("ABORTED - pads named in crown.net that the footprint does not have:")
        for m in missing:
            print("  ", m)
        backup.unlink()
        return 1

    board.BuildConnectivity()
    pcbnew.SaveBoard(str(args.board), board)
    connected = sum(1 for fp in placed.values() for p in fp.Pads() if p.GetNetCode() > 0)
    print(f"imported {args.netlist.name} into {args.board.name}")
    print(f"  {len(placed)} footprints: {len(kept)} kept in place, {len(swapped)} swapped at the old "
          f"position, {len(added)} new (staging grid), {len(removed)} removed")
    if removed:
        print(f"  removed: {', '.join(removed)}")
    print(f"  {len(nets)} nets, {connected} pads connected, 4 copper layers")
    print(f"  backup: {backup.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
