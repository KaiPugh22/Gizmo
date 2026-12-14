"""
The hand-over wing assembly guide: one PDF a friend can build both wings from, with nothing else to read.

    ~/.local/share/crown-cad/bin/python -I friend_guide.py

It draws one new page ("Read this first") and bundles the step pages that already exist, in build order, onto A4:
the Lego-style fan head pages (lego_manual.py), the servo and glue pages, the base and mount sheets
(assembly_diagrams.py) and the wiring page (servo_wiring_page.py). Nothing is re-rendered from the CAD, so re-run
those scripts first if a part changed. Output: docs/assembly/friend_guide/wing_assembly_guide.pdf.
"""
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'docs', 'assembly')
OUT = os.path.join(SRC, 'friend_guide')
A4 = (2480, 3508)                      # portrait, 300 dpi
INK, GREY, ORANGE, RED, GREEN = (28, 28, 32), (110, 110, 120), (245, 120, 20), (200, 35, 35), (40, 150, 70)
BOX_FILL, BOX_EDGE = (222, 236, 250), (120, 150, 190)
WARN_FILL, WARN_EDGE = (255, 244, 214), (214, 160, 40)

# (section title, [files under docs/assembly])
SECTIONS = [
    ('The finished wing, and which way round the servos go', ['01_overview.png', 'lego_leads/01_which_way.png']),
    ('Parts, and the glue jobs to do the day before (steps 1-6)',
     ['lego/page_01.png', 'lego/page_02.png', 'lego/page_03.png', 'lego/follower_epoxy.png',
      'lego/petg_tubes_where.png']),
    ('The fan head (steps 7-45)', ['lego/page_%02d.png' % n for n in range(4, 26)]),
    ('The base, then the head onto its turntable', ['06_base_stack.png']),
    ('Onto the crown', ['07_mount.png']),
    ('Plugging the four servos in', ['lego/servo_wiring_board.png']),
]


def font(px, bold=False):
    return ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', px, index=1 if bold else 0)


def wrap(d, txt, f, w):
    out, line = [], ''
    for word in txt.split():
        t = (line + ' ' + word).strip()
        if d.textlength(t, font=f) <= w or not line:
            line = t
        else:
            out.append(line)
            line = word
    return out + [line]


def para(d, xy, txt, f, w, fill=INK, lead=1.28):
    x, y = xy
    for ln in wrap(d, txt, f, w):
        d.text((x, y), ln, font=f, fill=fill)
        y += int(f.size * lead)
    return y


def bullets(d, xy, items, f, w, lead=1.28, gap=14, dot=ORANGE):
    x, y = xy
    for it in items:
        r = f.size * 0.22
        cy = y + f.size * 0.55
        d.ellipse([x + 6 - r, cy - r, x + 6 + r, cy + r], fill=dot)
        y = para(d, (x + 50, y), it, f, w - 50, lead=lead) + gap
    return y


def box(d, x0, y0, x1, y1, fill, edge):
    d.rounded_rectangle([x0, y0, x1, y1], radius=28, fill=fill, outline=edge, width=5)


def cover(ranges):
    im = Image.new('RGB', A4, 'white')
    d = ImageDraw.Draw(im)
    L, R = 110, A4[0] - 110
    W = R - L
    d.text((L, 100), 'Wing assembly guide', font=font(150, True), fill=INK)
    y = para(d, (L, 290), 'Two wings, one on each side of the crown. Each wing is a FAN HEAD (three blades that '
             'spread) riding on a BASE with a turntable that swings it in front of the eye. Every picture shows the '
             'RIGHT wing. The LEFT wing is its mirror image: use the left-hand set of parts and mirror each picture.',
             font(50), W)

    # how to read
    y += 40
    y0 = y
    box(d, L, y0, R, y0 + 470, BOX_FILL, BOX_EDGE)
    d.text((L + 40, y0 + 28), 'How to read the step pages', font=font(62, True), fill=INK)
    bullets(d, (L + 40, y0 + 125), [
        'In colour: the part you add in this step. Faded grey: what is already built.',
        'Orange arrow: the way the part moves. The blue box: what you need for the step.',
        'Round bubble with a green tick: check this before going on. Red cross: the wrong way.',
        'Screws in the blue boxes are drawn real size (print on A4 at 100 %): lay the screw on the picture.',
    ], font(46), W - 80, gap=10)
    y = y0 + 470 + 50

    # order
    d.text((L, y), 'Build in this order', font=font(62, True), fill=INK)
    y += 95
    for i, ((ttl, _), (a, b)) in enumerate(zip(SECTIONS, ranges)):
        pg = 'page %d' % a if a == b else 'pages %d-%d' % (a, b)
        d.text((L, y), chr(65 + i), font=font(64, True), fill=ORANGE)
        d.text((L + 90, y + 8), ttl, font=font(50), fill=INK)
        d.text((R - d.textlength(pg, font=font(50, True)), y + 8), pg, font=font(50, True), fill=INK)
        y += 84
    y += 30

    # rules
    y0 = y
    box(d, L, y0, R, y0 + 800, WARN_FILL, WARN_EDGE)
    d.text((L + 40, y0 + 28), 'Six rules that save the build', font=font(62, True), fill=INK)
    bullets(d, (L + 40, y0 + 125), [
        'A servo must sit at its FOLDED angle when its gear is pressed on (the 16T at step 36, the 25T on the base '
        'page). Plug it into the board first (last page); the board holds it there. Never turn a shaft by hand '
        'afterwards.',
        'Never force a bolt through the plate stack. Push every plate to the fan-folded stop and the holes line up '
        '(the two tinted check pages after step 19).',
        'Grease goes on the three follower sleeves only. Keep every glue off them: each sleeve must spin.',
        'Glue needs a night. Do steps 1-6 the day before.',
        'Printed tubes and sleeves: tighten only until snug. If a blade or the turntable stiffens, back off.',
        'The two bolts into the hanger (onto the crown): gentle, two fingers on the short end of the hex key.',
    ], font(45), W - 80, gap=10, dot=WARN_EDGE)
    y = y0 + 800 + 50

    # corrections
    y0 = y
    box(d, L, y0, R, y0 + 520, (253, 232, 232), RED)
    d.text((L + 40, y0 + 28), 'Three things changed after the pages were drawn', font=font(62, True), fill=RED)
    bullets(d, (L + 40, y0 + 125), [
        'No Loctite 638. Where a page shows the green 638 bottle (the followers, steps 4-6), use EPOXY, as on '
        'page %d: a thin smear on the top 1.5 mm of the screw only.' % (ranges[1][0] + 3),
        'The two stack bolts (step 37) go in dry. Blue Loctite 243 on them and on the hanger bolts is optional. '
        'Never epoxy a bolt.',
        'Fan servo into the oak block (step 11): if the M2 x 8 screws bottom out, use M2 x 6. The holes are 5 deep.',
    ], font(45), W - 80, gap=10, dot=RED)

    d.text((L, A4[1] - 130), 'Stuck? The check pages and bubbles answer most things. Otherwise stop and ask Kai '
           'before forcing anything.', font=font(42), fill=GREY)
    return im


def on_a4(src):
    """Fit an image onto a white A4 page (portrait, or landscape for a wide image) without cropping."""
    if src.size == A4:
        return src.copy()
    page = (A4[1], A4[0]) if src.size[0] > src.size[1] * 1.6 else A4
    if src.size[0] > src.size[1] and page == A4 and src.size[0] / src.size[1] > 1.25:
        page = (A4[1], A4[0])
    m = 70
    s = min((page[0] - 2 * m) / src.size[0], (page[1] - 2 * m) / src.size[1])
    r = src.resize((round(src.size[0] * s), round(src.size[1] * s)), Image.LANCZOS)
    im = Image.new('RGB', page, 'white')
    im.paste(r, ((page[0] - r.size[0]) // 2, m))
    return im


def tag(im, n, total, section):
    """The guide's own page number, in the top margin (the pages keep their own numbers and step numbers)."""
    d = ImageDraw.Draw(im)
    t = 'Wing guide  %s  page %d of %d' % (section, n, total)
    f = font(34)
    w = d.textlength(t, font=f)
    d.rectangle([im.size[0] - 70 - w - 14, 6, im.size[0] - 56, 52], fill='white')
    d.text((im.size[0] - 70 - w, 12), t, font=f, fill=GREY)


def main():
    os.makedirs(OUT, exist_ok=True)
    ranges, n = [], 2
    for _, files in SECTIONS:
        ranges.append((n, n + len(files) - 1))
        n += len(files)
    total = n - 1
    pages = [cover(ranges)]
    tag(pages[0], 1, total, '')
    k = 2
    for i, (_, files) in enumerate(SECTIONS):
        for f in files:
            im = on_a4(Image.open(os.path.join(SRC, f)).convert('RGB'))
            tag(im, k, total, chr(65 + i))
            pages.append(im)
            k += 1
    pages[0].save(os.path.join(OUT, 'page_01_read_this_first.png'))
    pdf = os.path.join(OUT, 'wing_assembly_guide.pdf')
    pages[0].save(pdf, save_all=True, append_images=pages[1:], resolution=300)
    # a contact sheet, to look the whole thing over at once
    cols, tw = 8, 300
    th = round(tw * A4[1] / A4[0])
    rows = (len(pages) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * (tw + 10) + 10, rows * (th + 10) + 10), (235, 235, 238))
    for j, p in enumerate(pages):
        t = p.copy()
        t.thumbnail((tw, th), Image.LANCZOS)
        sheet.paste(t, (10 + (j % cols) * (tw + 10), 10 + (j // cols) * (th + 10)))
    sheet.save(os.path.join(OUT, 'contact_sheet.png'))
    print(pdf, len(pages), 'pages', round(os.path.getsize(pdf) / 1e6, 1), 'MB')


if __name__ == '__main__':
    main()
