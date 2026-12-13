"""As-sliced height of each printed spacer (and each foot), read from the plate G-code.
Counts only real extrusions (XY and E > 0; arcs followed), so unretracts and travel are never mistaken for a layer.
    python3 -I spacer_heights.py Wings_precision_A1_PLA.gcode.3mf plate_boxes_precision.json
"""
import zipfile, re, json, math, sys, collections
g = zipfile.ZipFile(sys.argv[1]).read('Metadata/plate_1.gcode').decode().splitlines()
boxes = json.load(open(sys.argv[2]))
DESIGN = [3.45, 3.90, 3.90, 1.00, 21.55]               # wings.py column_hardware, in the STL's x order
FOOT = {0: 1.0, 4: 1.0}                                # the 3.45 and 21.55 spacers' 9 mm feet, 1.0 thick
CX = [4.5 + 12 * k for k in range(5)]; CY = 4.5       # tube centres in the posed STL (its min corner at 0, 0)
num = re.compile(r'\b([XYZEIJ])(-?\d*\.?\d+)')
obj = pend = feat = None; Z = 0.0; cur = [None, None]
pts = collections.defaultdict(list)                    # (object, tube) -> [(z, r)]
for ln in g:
    if ln.startswith('; printing object '): pend = ln.split('; printing object ')[1].rsplit(' id:', 1)[0].strip()
    elif ln.startswith('; start printing object'): obj = pend
    elif ln.startswith('; stop printing object, unique label'): obj = None
    elif ln.startswith('; FEATURE: '): feat = ln[11:].strip()
    elif ln[:3] in ('G1 ', 'G2 ', 'G3 '):
        v = {k: float(q) for k, q in num.findall(ln)}
        Z = v.get('Z', Z)
        if obj in ('spacers', 'spacers_2') and feat != 'Brim' and v.get('E', 0) > 0 and ('X' in v or 'Y' in v):
            x, y = v.get('X', cur[0]), v.get('Y', cur[1])
            bx, by = boxes[obj][0]
            for k, cx in enumerate(CX):
                r = math.hypot(x - bx - cx, y - by - CY)
                if r < 5.0:
                    pts[(obj, k)].append((Z, r))
        cur = [v.get('X', cur[0]), v.get('Y', cur[1])]
print('%-10s %-6s %7s %9s %7s   %s' % ('object', 'tube', 'design', 'as sliced', 'error', 'foot (design 1.00)'))
for (o, k), P in sorted(pts.items()):
    top = max(z for z, r in P)
    foot = ''
    if k in FOOT:
        wide = [z for z, r in P if r > 3.6]
        foot = '%.2f' % max(wide) if wide else 'none'
    print('%-10s %-6d %7.2f %9.2f %+7.2f   %s' % (o, k + 1, DESIGN[k], top, top - DESIGN[k], foot))
