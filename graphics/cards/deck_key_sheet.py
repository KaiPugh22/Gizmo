#!/usr/bin/env python3
"""The whole firmware deck on one sheet with every card named, and the reading rule under it (Kai, 2026-12-13:
"put them on one big sheet ... and make a key"). Names come from software/crown/cards/deck.json; the rule is KEY.md.

    python3 graphics/cards/deck_key_sheet.py         writes deck_key_<date>.svg; render with cairosvg (see export.py)
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DECK = json.load(open(os.path.join(ROOT, 'software/crown/cards/deck.json')))
OUT = os.path.join(HERE, 'out')
DATE = sys.argv[1] if len(sys.argv) > 1 else '2026-12-13'

W, H, G, M, COLS = 128, 296, 14, 30, 14
FONT = 'Helvetica, Arial, sans-serif'
TOP, NAME_H = 70, 40
RH = 26 + H + NAME_H + 10
RANKS = [r['name'] for r in DECK['ranks']]
SUITS = DECK['suits']
MAJORS = DECK['majors']

rows = [('Major arcana: no ring, a picture of its own, numeral at the foot',
         [(f'major-{m["index"]:02d}.svg', m['name'], m['of']) for m in MAJORS[:11]]),
        ('', [(f'major-{m["index"]:02d}.svg', m['name'], m['of']) for m in MAJORS[11:]])]
for s in SUITS:
    rows.append((f'{s["title"]}: {s["reads"].lower()}, {s["short"]}',
                 [(f'{s["name"]}-{r:02d}.svg', f'{RANKS[r - 1]} of {s["title"]}', '') for r in range(1, 15)]))

LEGEND = [
    ('Reading a minor card', [
        'The rank is the number of points on the figure inside the ring, the first point at the top.',
        'Ace: one point at the centre. Two: an axis. Three: a triangle. Four: a square on its corner. Five: a pentagram.',
        'Six: two triangles. Seven to Ten: one unbroken star of that many points.',
        'The foot repeats the count: filled dots for a pip, one per point; open rings for a court, one (Page) to four (King).',
        'Courts: Page, a lantern. Knight, a great helm. Queen, an open diadem. King, a closed crown with the orb.']),
    ('The suit is how the figure is drawn (and which stone lights)', [
        'Cups (alpha, calm, settled): chords bow inward, points are open circles.',
        'Swords (beta, busy, active): straight chords, every point spiked outward.',
        'Pentacles (theta, grounded, inward): the figure shut inside two rings, points solid.',
        'Wands (movement, restless): straight chords, a ray leaving every point.']),
    ('Every card', [
        'The octagonal frame, the small eye and its ray fan at the head, and the scattered stars are the deck, not the card.',
        'A reversed card is drawn the same as upright: only its name and explanation say it was reversed.']),
]
LH = 24
legend_h = sum(34 + LH * len(lines) + 14 for _, lines in LEGEND) + 20

TW = M * 2 + COLS * W + (COLS - 1) * G
TH = TOP + len(rows) * RH + legend_h + M


def esc(t):
    return t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def card(path):
    s = open(path).read().strip()
    s = re.sub(r'^<svg[^>]*>', '', s)
    return re.sub(r'</svg>\s*$', '', s)


out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {TW} {TH}" width="{TW * 2}" height="{TH * 2}">',
       f'<rect width="{TW}" height="{TH}" fill="#1b1b1b"/>',
       f'<text x="{M}" y="44" font-family="{FONT}" font-size="26" fill="#ececec">BC-EYE pendant deck: the key. '
       f'All 78 cards in the firmware, as the screen draws them</text>']
for r, (label, cards) in enumerate(rows):
    y = TOP + r * RH
    if label:
        out.append(f'<text x="{M}" y="{y + 18}" font-family="{FONT}" font-size="18" fill="#c8c8c8">{esc(label)}</text>')
    for c, (f, name, sub) in enumerate(cards):
        x = M + c * (W + G)
        out.append(f'<svg x="{x}" y="{y + 26}" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{card(os.path.join(OUT, f))}</svg>')
        cx = x + W / 2
        size = 13 if len(name) <= 19 else 11.5
        out.append(f'<text x="{cx}" y="{y + 26 + H + 17}" text-anchor="middle" font-family="{FONT}" '
                   f'font-size="{size}" fill="#ececec">{esc(name)}</text>')
        if sub:
            out.append(f'<text x="{cx}" y="{y + 26 + H + 33}" text-anchor="middle" font-family="{FONT}" '
                       f'font-size="10.5" font-style="italic" fill="#9a9a9a">{esc(sub)}</text>')
y = TOP + len(rows) * RH + 10
for title, lines in LEGEND:
    out.append(f'<text x="{M}" y="{y + 22}" font-family="{FONT}" font-size="20" fill="#ececec">{esc(title)}</text>')
    y += 34
    for ln in lines:
        out.append(f'<text x="{M + 14}" y="{y + 16}" font-family="{FONT}" font-size="16" fill="#c8c8c8">{esc(ln)}</text>')
        y += LH
    y += 14
out.append('</svg>')
p = os.path.join(HERE, f'deck_key_{DATE}.svg')
open(p, 'w').write('\n'.join(out))
print(p, TW, TH, sum(len(c) for _, c in rows), 'cards')
