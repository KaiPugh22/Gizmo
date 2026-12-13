"""The one-page picture for Kai: what of the eye's drive goes metal, what stays printed, and why. Usage:
    ~/.local/share/crown-cad/bin/python -I eye_links_picture.py      (after eye_links_alu.py)
writes ../docs/eye-links-alu.png. The parts are drawn to scale from the same flat STEPs the CAM cuts.
"""
import json
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.normpath(os.path.join(HERE, '..'))
OUT = os.path.join(MASTER, 'eye_links')
sys.path.insert(0, HERE)
from eye_links_check import flat_regions          # noqa: E402

S = 14.0                                           # px per mm
W, H = 2000, 1250
BG, INK, MUTE = (250, 249, 246), (30, 30, 34), (110, 110, 118)
METAL, METAL_EDGE = (176, 184, 194), (70, 78, 90)
HORN, CUT = (238, 226, 196), (200, 70, 60)
PRINT = (222, 236, 222)


def font(sz, bold=False):
    f = '/System/Library/Fonts/Supplemental/Arial Bold.ttf' if bold else '/System/Library/Fonts/Supplemental/Arial.ttf'
    return ImageFont.truetype(f, sz)


def draw_part(d, fname, ox, oy, rot=0.0, horn=None):
    """Flat outline at (ox, oy) px, turned rot degrees; horn = (blade_end, trim, stub) to show what Kai cuts."""
    outer, inner = flat_regions(fname)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    tp = lambda P: [(ox + S * (x * c - y * s), oy - S * (x * s + y * c)) for x, y in P]
    if horn:
        end, trim, stub = horn
        # the stock horn as it comes (pale), then the cuts (red dashes)
        blade = [(0, -1.5), (end, -1.5), (end, 1.5), (0, 1.5)] if end > 0 else [(end, -1.5), (0, -1.5), (0, 1.5), (end, 1.5)]
        d.polygon(tp(blade), fill=HORN)
        sb = [(-2.5 if end > 0 else 0, -1.5), (0 if end > 0 else 2.5, -1.5), (0 if end > 0 else 2.5, 1.5), (-2.5 if end > 0 else 0, 1.5)]
        d.polygon(tp(sb), fill=HORN)
        d.ellipse([ox - S * 2.44, oy - S * 2.44, ox + S * 2.44, oy + S * 2.44], fill=HORN)
    d.polygon(tp(outer), fill=METAL, outline=METAL_EDGE)
    for q in inner:
        d.polygon(tp(q), fill=BG, outline=METAL_EDGE)
    if horn:
        end, trim, stub = horn
        sg = 1 if end > 0 else -1
        d.polygon(tp([(sg * min(abs(end), trim), -1.5), (sg * min(abs(end), trim), 1.5), (0, 1.5), (0, -1.5)]),
                  fill=HORN)
        d.ellipse([ox - S * 2.44, oy - S * 2.44, ox + S * 2.44, oy + S * 2.44], fill=HORN)
        for x0 in ([sg * trim] if trim < abs(end) else []) + [-sg * 2.45]:
            p0, p1 = tp([(x0, -2.2), (x0, 2.2)])
            for k in range(6):
                a = k / 6.0; b = a + 1 / 12.0
                d.line([(p0[0] + (p1[0] - p0[0]) * a, p0[1] + (p1[1] - p0[1]) * a),
                        (p0[0] + (p1[0] - p0[0]) * b, p0[1] + (p1[1] - p0[1]) * b)], fill=CUT, width=3)


def main():
    rec = json.load(open(os.path.join(OUT, 'eye_links_alu.json')))
    P = rec['parts']
    im = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(im)
    d.text((60, 40), "The eye's drive in aluminium", font=font(46, True), fill=INK)
    d.text((60, 100), "All from one 2 mm 6061 plate, one setup, one program (hardware/cnc/eye_links). Horns epoxied in. "
           "Drawn to scale from the files the CAM cuts.", font=font(24), fill=MUTE)
    # ---- left: the metal parts
    d.text((60, 160), "GOES METAL", font=font(30, True), fill=INK)
    y = 260
    draw_part(d, 'link_upper_flat.step', 120, y)
    d.text((440, y - 30), "Upper lid link", font=font(26, True), fill=INK)
    d.text((440, y + 4), "%.2f g (printed 0.13 g). Slot + Ø3.55 seat for the click pin;" % P['link_upper']['mass_g'],
           font=font(21), fill=MUTE)
    d.text((440, y + 30), "Ø2.2 hole for the M2 x 4 into the lid's crank, as before.", font=font(21), fill=MUTE)
    y = 400
    draw_part(d, 'link_lower_flat.step', 120, y)
    d.text((560, y - 30), "Lower lid link", font=font(26, True), fill=INK)
    d.text((560, y + 4), "%.2f g (printed 0.18 g). Same ends, longer bar." % P['link_lower']['mass_g'], font=font(21), fill=MUTE)
    y = 600
    draw_part(d, 'socket_flat.step', 160, y, horn=(9.44, rec['WIN']['blade_trim'], True))
    d.text((390, y - 70), "Horn socket, upper and lower (x2)", font=font(26, True), fill=INK)
    for k, ln in enumerate(("%.2f g + PETG pin %.2f g (printed socket 0.25 g)." % (P['socket_upper']['mass_g'], P['click_pin_upper']['mass_g']),
                            "Horn epoxied into the window. Cut the blade square at r 6.0",
                            "and file the short back stub flush with the hub (red dashes).",
                            "The click pin glues into the Ø2.2 hole at r 9: it is the spring",
                            "that holds the link on, as the printed click fork did.")):
        d.text((390, y - 34 + 26 * k), ln, font=font(21), fill=MUTE)
    y = 870
    draw_part(d, 'yaw_crank_flat.step', 250, y, horn=(-9.44, 99.0, True))
    d.text((470, y - 70), "Yaw crank", font=font(26, True), fill=INK)
    for k, ln in enumerate(("%.2f g (printed 0.41-0.58 g): lighter than the print." % P['yaw_crank']['mass_g'],
                            "Yaw horn epoxied in, full blade; file its back stub flush.",
                            "Ø3.3 hole for the yaw rod's printed ball pin, as before.",
                            "Replaces the crank that \"has never printed right\".")):
        d.text((470, y - 34 + 26 * k), ln, font=font(21), fill=MUTE)
    d.text((60, 1010), "Cut: 2 sets on a 26.1 x 124.2 strip, ~24 min, T2 marks then the 3.175 O-flute; checks clean.",
           font=font(22, True), fill=INK)
    d.text((60, 1042), "No corn bit needed: every window is the 3.175's own width. Thicker plate buys nothing: each part's",
           font=font(21), fill=MUTE)
    d.text((60, 1068), "thickness is set by the gap it runs in (links 0.25 each side, socket pin spring, crank between rod and back).",
           font=font(21), fill=MUTE)
    # ---- right: stays printed
    x0 = 1240
    d.rectangle([x0 - 30, 150, W - 40, 1000], fill=PRINT)
    d.text((x0, 160), "STAYS PRINTED", font=font(30, True), fill=INK)
    rows = (("Upper and lower lid", "3.0 g and 2.3 g printed; about 2.2x in aluminium, and",
             "they are most of what the lid servos move. Domes, not plates."),
            ("Click pins (PETG, x2)", "The spring for the link's slot. Every pivot runs along x and",
             "the only way in is from the back, so a bolt can't be reached there."),
            ("Yaw rod", "3D: two ball pins at right angles, and its snap heads are the",
             "assembly. Metal would need miniature ball links; not worth it."),
            ("Gimbal ring, yaw member, eyeball", "The core: print-in-place, and weight on the gimbal.", ""),
            ("Pitch drive", "Nothing to make: the stock two-blade horn sits in the", "core's own boss."),
            ("Spacers", "None left: the click pin's collar is the spacer.", ""))
    y = 220
    for t, a, b in rows:
        d.text((x0, y), t, font=font(24, True), fill=INK)
        d.text((x0, y + 32), a, font=font(20), fill=MUTE)
        if b:
            d.text((x0, y + 56), b, font=font(20), fill=MUTE)
        y += 100 if b else 76
    d.text((x0, y + 10), "WHAT THE SERVOS FEEL", font=font(26, True), fill=INK)
    for k, ln in enumerate(("Moving inertia at each horn, printed -> aluminium:",
                            "  upper lid  1136 -> 1173 g mm2   (+3%)",
                            "  lower lid    694 ->  781 g mm2   (+12%, its link is longer)",
                            "  yaw        lighter (the crank loses about 0.1 g)",
                            "Blinks at most ~6% slower; holding load is unchanged.")):
        d.text((x0, y + 50 + 28 * k), ln, font=font(21), fill=INK if k in (0, 4) else MUTE)
    d.text((60, H - 70), "Clearance sweep over every range (lids -5..50 / -50..5, yaw +-36, pitch +-25) against the oak front, "
           "the milled back, v63's shell and servos: nothing overlaps.", font=font(20), fill=MUTE)
    d.text((60, H - 42), "Tightest: lower link to the upper-lid servo 0.04 at -50 deg (v63's own); yaw crank to the back 0.43 at -36. "
           "hardware/cad/master/docs/eye-links-alu.md", font=font(20), fill=MUTE)
    im.save(os.path.join(MASTER, 'docs', 'eye-links-alu.png'))
    print('wrote docs/eye-links-alu.png')


if __name__ == '__main__':
    main()
