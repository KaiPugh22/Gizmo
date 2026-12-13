"""The proposal sheet for Kai: each eye drive part that could go metal, its options (pick first), stock, tools,
setups, weight at the servo, and how it attaches. Usage:
    ~/.local/share/crown-cad/bin/python -I eye_links_proposal.py      (after eye_links_alu.py)
writes ../docs/eye-links-proposal.png. Flat shapes to scale from the files the CAM would cut.
"""
import json
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.normpath(os.path.join(HERE, '..'))
sys.path.insert(0, HERE)
import eye_links_picture as PIC                    # noqa: E402

W, H = 2000, 1680
PICK, ALT, NO = (46, 120, 70), (110, 110, 118), (170, 60, 50)


def main():
    rec = json.load(open(os.path.join(MASTER, 'eye_links', 'eye_links_alu.json')))
    P = rec['parts']
    im = Image.new('RGB', (W, H), PIC.BG)
    d = ImageDraw.Draw(im)
    f = PIC.font
    d.text((60, 36), "Proposal: which eye drive parts go metal", font=f(44, True), fill=PIC.INK)
    d.text((60, 92), "Pick per row. My pick is first and green. All metal parts: 2 mm 6061, one setup, tape, T2 marks + T1 3.175 "
           "O-flute. The 0.8 corn (T4) isn't needed.", font=f(22), fill=PIC.MUTE)
    rows = [
        ("1  Lid links (x2)", 'link_lower_flat.step', 70, 0, None,
         [("A  2 mm plate, click pin at the servo end", PICK, "+0.21 / +0.31 g on the lid servos (upper +3%, lower +12% inertia)"),
          ("B  keep printed", ALT, "no change")],
         "M2 x 4 into the lid crank, as now; the servo end clicks onto a pin"),
        ("2  Horn sockets (x2)", 'socket_flat.step', 150, 0, (9.44, rec['WIN']['blade_trim'], True),
         [("A  aluminium plate, horn LAID IN from the face, epoxied; PETG click pin glued in", PICK,
           "%.2f + 0.06 g vs 0.25 g printed. Nothing threads into a closed ring: the window is open both faces" % P['socket_upper']['mass_g']),
          ("B  the same shape printed in PETG (open-face, 0.2 epoxy gap)", ALT, "no metal, same easy fit; 0.2 g"),
          ("C  no socket, pin through the horn", NO, "no: the pin must sit at r 9 (the lid's crank), the blade's last 0.4 mm")],
         "cut the blade square at r 6.0, file the back stub flush, epoxy"),
        ("3  Yaw crank", 'yaw_crank_flat.step', 190, 0, (-9.44, 99.0, True),
         [("A  aluminium plate, horn laid in and epoxied", PICK, "%.2f g vs 0.41-0.58 g printed: lighter" % P['yaw_crank']['mass_g']),
          ("B  the same shape printed in PETG", ALT, "no metal; replaces the scabbard that \"has never printed right\""),
          ("C  no crank, ball pin in the horn", NO, "no: the ball hole is at r 9.2, past the blade on the far side")],
         "file the yaw horn's back stub flush, epoxy; the rod's ball pin runs in a 3.3 hole"),
        ("4  Yaw rod", None, 0, 0, None,
         [("A  keep printed", PICK, "its two ball joints are at right angles and snap in: that is the assembly"),
          ("B  two 2 mm plates bolted at the bend, printed ball pins glued in", ALT,
           "about +0.4 g on the yaw drive, three parts and an M2, for no gain")],
         ""),
        ("5  Pitch drive", None, 0, 0, None,
         [("nothing to make", ALT, "the stock two-blade horn sits straight in the core's boss")], ""),
        ("6  Lids, core, eyeball", None, 0, 0, None,
         [("keep printed", ALT, "lids about 2.2x heavier in metal and most of the load; core prints in place")], ""),
    ]
    y = 170
    for title, flat, ox, rot, horn, opts, attach in rows:
        h = max(200 if flat else 112, 30 + 50 * len(opts) + (44 if attach else 14))
        d.rectangle([40, y, W - 40, y + h - 12], outline=(214, 212, 206), width=2)
        d.text((60, y + 14), title, font=f(28, True), fill=PIC.INK)
        if flat:
            PIC.draw_part(d, flat, 60 + ox, y + 120, rot, horn=horn)
        tx = 640 if flat else 420
        for k, (o, col, wt) in enumerate(opts):
            d.text((tx, y + 16 + 50 * k), o, font=f(23, True), fill=col)
            d.text((tx + 24, y + 42 + 50 * k), wt, font=f(19), fill=PIC.MUTE)
        if attach:
            d.text((tx, y + h - 42), "Attach: " + attach, font=f(19), fill=PIC.INK)
        y += h
    d.rectangle([40, y + 4, W - 40, y + 118], fill=(252, 240, 222))
    d.text((60, y + 14), "Quick fix for the sockets you have now", font=f(26, True), fill=PIC.INK)
    d.text((60, y + 48), "As drawn the round hub ring is \u00d85.00 for the horn's \u00d84.88 hub (0.06 a side), and it prints undersize, so it's a press fit."
           " The blade slot is 3.24 for 3.0.", font=f(20), fill=PIC.INK)
    d.text((60, y + 76), "Open the ring and its mouth to \u00d85.3 (a 5.3 drill by hand, or sand), and the blade slot to 3.4. The M2 cross bolt holds it,"
           " not the fit. Reprinting: ring \u00d85.4, mouth 5.4, slot 3.4.", font=f(20), fill=PIC.INK)
    y += 130
    d.text((60, y + 16), "If all the picks: two sets on a 26.1 x 124.2 strip, ~24 min, checks clean; nothing overlaps over the full "
           "ranges (tightest 0.04, v63's own). Thicker plate buys nothing: the gaps set the thickness.", font=f(20), fill=PIC.MUTE)
    im = im.crop((0, 0, W, y + 60))
    im.save(os.path.join(MASTER, 'docs', 'eye-links-proposal.png'))
    print('wrote docs/eye-links-proposal.png')


if __name__ == '__main__':
    main()
