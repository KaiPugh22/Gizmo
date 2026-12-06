"""Shared by make_template.py and import_art.py. Runs under KiCad's own Python.

Two coordinate frames:
  board  mm on the KiCad board, seen from the front, with y going down
  card   mm on the artist's portrait canvas, seen from the back, card upright, u across
         from the card's left edge and v down from the card's top edge

The card's top is the board's right-hand edge (the J22 and antenna end), so the J6 electrode
leads leave the bottom of the card. Change CARD_TOP to "left" to turn the card end for end:
the template, the import and nothing else follow it. The back labels in apply_back.py read
upright on the card for "right" only.
"""
import os
import shutil
import tempfile

import pcbnew
from PIL import Image, ImageDraw
import numpy as np

CARD_TOP = "right"          # board edge at the top of the card: "right" or "left"
PAD_CLEAR = 0.2             # ink keeps this far from bare copper and holes; JLC asks 0.15
LABEL_CLEAR = 0.2           # and from the labels
EDGE_CLEAR = 0.3            # and from the board edge
SAFE_MARGIN = 1.0           # keep anything that must not be trimmed inside this
ART_PREFIX = "BACK_ART"     # footprints with this name are the art, not an obstacle

GUIDE_CARD = (255, 0, 255)      # the template draws only in these two colours,
GUIDE_SAFE = (0, 200, 255)      # and the import treats both as blank paper

mm = pcbnew.ToMM
nm = pcbnew.FromMM


def open_board(path):
    """Load a board through a fresh temp folder; pcbnew caches a project per path.

    Only reads `path`: the copy is what pcbnew opens, so this is safe on a board that is open
    in KiCad, though it sees the last save, not unsaved edits.
    """
    path = os.path.abspath(path)
    folder = tempfile.mkdtemp(prefix="bc_eye_art_")
    src, name = os.path.split(path)
    stem = os.path.splitext(name)[0]
    for f in (stem + ".kicad_pcb", stem + ".kicad_pro", stem + ".kicad_dru", "fp-lib-table"):
        if os.path.exists(os.path.join(src, f)):
            shutil.copyfile(os.path.join(src, f), os.path.join(folder, f))
    return pcbnew.LoadBoard(os.path.join(folder, name))


def is_art(fp):
    return fp.GetFPIDAsString().split(":")[-1].startswith(ART_PREFIX)


class Frame:
    """The board outline, and the mapping between board and card."""

    def __init__(self, board):
        ps = pcbnew.SHAPE_POLY_SET()
        if not board.GetBoardPolygonOutlines(ps, False) or ps.OutlineCount() < 1:
            raise SystemExit("The board outline on Edge.Cuts is not closed.")
        chain = ps.Outline(0)
        self.outline = [(mm(chain.CPoint(i).x), mm(chain.CPoint(i).y)) for i in range(chain.PointCount())]
        xs, ys = zip(*self.outline)
        self.x0, self.x1, self.y0, self.y1 = min(xs), max(xs), min(ys), max(ys)
        self.card_w = self.y1 - self.y0     # 35: the board's short side
        self.card_h = self.x1 - self.x0     # 45: the board's long side
        self.cx, self.cy = (self.x0 + self.x1) / 2, (self.y0 + self.y1) / 2

    def to_card(self, x, y):
        """Board mm to card mm. This is the only place the rotation and mirror live.

        Seen from the back the board is mirrored left to right, then the card stands it on
        end. Both cases have determinant -1: that is the mirror the back of a board needs.
        """
        if CARD_TOP == "right":
            return self.y1 - y, self.x1 - x
        return y - self.y0, x - self.x0

    def to_board(self, u, v):
        if CARD_TOP == "right":
            return self.x1 - v, self.y1 - u
        return self.x0 + v, self.y0 + u


def poly_points(buf):
    """Outer rings of a SHAPE_POLY_SET, in mm."""
    out = []
    for i in range(buf.OutlineCount()):
        c = buf.Outline(i)
        out.append([(mm(c.CPoint(k).x), mm(c.CPoint(k).y)) for k in range(c.PointCount())])
    return out


def circle_ring(x, y, r, n=32):
    return [(x + r * np.cos(2 * np.pi * i / n), y + r * np.sin(2 * np.pi * i / n)) for i in range(n)]


def silk_box(item):
    """The item's ink as (x0, y0, x1, y1) in board mm."""
    if isinstance(item, pcbnew.PCB_TEXT):       # covers footprint fields too
        buf = pcbnew.SHAPE_POLY_SET()
        item.TransformTextToPolySet(buf, 0, nm(0.01), pcbnew.ERROR_OUTSIDE)
        c = buf.BBox()
    else:
        c = item.GetBoundingBox()
    return mm(c.GetLeft()), mm(c.GetTop()), mm(c.GetRight()), mm(c.GetBottom())


def rect_ring(box, grow):
    x0, y0, x1, y1 = box
    return [(x0 - grow, y0 - grow), (x1 + grow, y0 - grow), (x1 + grow, y1 + grow), (x0 - grow, y1 + grow)]


def label_bars(board, grow):
    """Board-level back silk as rings. The labels of one line of one group make a single bar.

    A bar costs the art nothing a row of boxes would not, and it leaves no specks of art
    between two labels, which would read as punctuation.
    """
    bars, rings = {}, []
    for d in board.GetDrawings():
        if d.GetLayer() != pcbnew.B_SilkS:
            continue
        group = d.GetParentGroup()
        if group is None or not isinstance(d, pcbnew.PCB_TEXT):
            rings.append(rect_ring(silk_box(d), grow))
            continue
        c = d.GetPosition()
        across = c.y if d.GetTextAngleDegrees() % 180 == 0 else c.x
        key = (group.GetName(), d.GetTextAngleDegrees() % 180, round(mm(across), 1))
        a = silk_box(d)
        b = bars.get(key, a)
        bars[key] = (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))
    return rings + [rect_ring(b, grow) for b in bars.values()]


def no_print(board, print_over_vias=False, grown=True):
    """What the art must stay off, as {kind: [ring in board mm]}, grown by the clearance.

    grown=False gives the true shapes, for drawing a preview.

    pads    copper bare on the back: pads and anything with a mask opening
    holes   every drilled hole in a pad, tented or not
    tie     the net tie NT1: its two pads and the strip between them
    labels  everything else on B.SilkS: the BACK_LABELS groups and any text the owner added
    vias    every via, tented or not. Ink over a 0.15 mm hole lands on a dimple and breaks up.
            print_over_vias leaves out tented ones, for a board with filled and capped vias,
            which are flat.
    """
    out = {"pads": [], "holes": [], "tie": [], "labels": [], "vias": []}
    pad_clear = PAD_CLEAR if grown else 0.0
    label_clear = LABEL_CLEAR if grown else 0.0
    for fp in board.GetFootprints():
        if is_art(fp):
            continue
        for p in fp.Pads():
            layers = p.GetLayerSet()
            if layers.Contains(pcbnew.B_Mask):
                buf = pcbnew.SHAPE_POLY_SET()
                grow = nm(pad_clear) + p.GetSolderMaskExpansion(pcbnew.B_Mask)
                p.TransformShapeToPolygon(buf, pcbnew.B_Cu, grow, nm(0.01), pcbnew.ERROR_OUTSIDE)
                out["pads"] += poly_points(buf)
            elif p.GetDrillSize().x > 0:
                c = p.GetPosition()
                r = mm(max(p.GetDrillSize().x, p.GetDrillSize().y)) / 2 + pad_clear
                out["holes"].append(circle_ring(mm(c.x), mm(c.y), r))
            elif fp.IsNetTie() and layers.Contains(pcbnew.B_Cu):
                buf = pcbnew.SHAPE_POLY_SET()
                p.TransformShapeToPolygon(buf, pcbnew.B_Cu, nm(pad_clear), nm(0.01), pcbnew.ERROR_OUTSIDE)
                out["tie"] += poly_points(buf)
        if fp.IsNetTie():
            for g in fp.GraphicalItems():
                if g.GetLayer() == pcbnew.B_Cu:
                    buf = pcbnew.SHAPE_POLY_SET()
                    g.TransformShapeToPolygon(buf, pcbnew.B_Cu, nm(pad_clear), nm(0.01), pcbnew.ERROR_OUTSIDE)
                    out["tie"] += poly_points(buf)
        items = [fp.Reference(), fp.Value()] + list(fp.GraphicalItems()) + list(fp.GetFields())
        for g in items:
            if g.GetLayer() == pcbnew.B_SilkS and (not isinstance(g, pcbnew.PCB_TEXT) or g.IsVisible()):
                out["labels"].append(rect_ring(silk_box(g), label_clear))
    out["labels"] += label_bars(board, label_clear)
    for t in board.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T and t.IsOnLayer(pcbnew.B_Cu):
            if not print_over_vias or not t.IsTented(pcbnew.B_Mask):
                c = t.GetPosition()
                r = mm(t.GetWidth(pcbnew.B_Cu)) / 2 + pad_clear
                out["vias"].append(circle_ring(mm(c.x), mm(c.y), r))
    return out


def card_ring(frame, ring):
    return [frame.to_card(x, y) for x, y in ring]


def blocked_mask(frame, shapes, px_per_mm, oversample=4):
    """Bool array on the card, True where ink may not go: the no-print shapes and the edge."""
    s = px_per_mm * oversample
    w, h = int(round(frame.card_w * px_per_mm)), int(round(frame.card_h * px_per_mm))
    im = Image.new("L", (w * oversample, h * oversample), 255)
    d = ImageDraw.Draw(im)
    edge = [(u * s, v * s) for u, v in card_ring(frame, frame.outline)]
    d.polygon(edge, fill=0)
    d.line(edge + edge[:1], fill=255, width=int(round(2 * EDGE_CLEAR * s)), joint="curve")
    for rings in shapes.values():
        for ring in rings:
            d.polygon([(u * s, v * s) for u, v in card_ring(frame, ring)], fill=255)
    return np.asarray(im.reduce(oversample)) > 0
