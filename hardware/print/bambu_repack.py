"""Repack an OrcaSlicer .gcode.3mf the way Bambu Studio 02.05.00.66 writes a sliced A1 plate.

Why: the crown bits plate hung the A1 on 2026-12-09. Our Orca files differ from every file Bambu Studio itself
makes in three ways the printer can read: they claim X-BBL-Client-Version 02.06.00.51 (newer than Kai's Studio),
leave printer_model_id empty (Bambu writes N2S for the A1), and carry every mesh (Bambu's sliced files carry none).
This keeps the plate G-code byte-identical and rebuilds only the package around it.

    python3 -I bambu_repack.py IN.gcode.3mf OUT.gcode.3mf
"""
import sys, zipfile, hashlib, re, struct, zlib

VER = '02.05.00.66'
A1_MODEL_ID = 'N2S'

MODEL = f'''<?xml version="1.0" encoding="UTF-8"?>
<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p">
 <metadata name="Application">BambuStudio-{VER}</metadata>
 <metadata name="BambuStudio:3mfVersion">1</metadata>
 <metadata name="Copyright"></metadata>
 <metadata name="CreationDate">{{date}}</metadata>
 <metadata name="Description"></metadata>
 <metadata name="Designer"></metadata>
 <metadata name="DesignerCover"></metadata>
 <metadata name="DesignerUserId"></metadata>
 <metadata name="License"></metadata>
 <metadata name="ModificationDate">{{date}}</metadata>
 <metadata name="Origin"></metadata>
 <metadata name="ProfileCover"></metadata>
 <metadata name="ProfileDescription"></metadata>
 <metadata name="ProfileTitle"></metadata>
 <metadata name="Title"></metadata>
 <resources>
 </resources>
 <build/>
</model>
'''

MODEL_SETTINGS = '''<?xml version="1.0" encoding="UTF-8"?>
<config>
  <plate>
    <metadata key="plater_id" value="1"/>
    <metadata key="plater_name" value=""/>
    <metadata key="locked" value="false"/>
    <metadata key="filament_map_mode" value="Auto For Flush"/>
    <metadata key="filament_maps" value="1"/>
    <metadata key="filament_volume_maps" value="0"/>
    <metadata key="gcode_file" value="Metadata/plate_1.gcode"/>
    <metadata key="thumbnail_file" value="Metadata/plate_1.png"/>
    <metadata key="thumbnail_no_light_file" value="Metadata/plate_no_light_1.png"/>
    <metadata key="pattern_bbox_file" value="Metadata/plate_1.json"/>
  </plate>
</config>
'''

RELS = '''<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
 <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>
 <Relationship Target="/Metadata/plate_1.png" Id="rel-2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/thumbnail"/>
 <Relationship Target="/Metadata/plate_1.png" Id="rel-4" Type="http://schemas.bambulab.com/package/2021/cover-thumbnail-middle"/>
 <Relationship Target="/Metadata/plate_1_small.png" Id="rel-5" Type="http://schemas.bambulab.com/package/2021/cover-thumbnail-small"/>
</Relationships>
'''

GCODE_RELS = '''<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
 <Relationship Target="/Metadata/plate_1.gcode" Id="rel-1" Type="http://schemas.bambulab.com/package/2021/gcode"/>
</Relationships>
'''

CONTENT_TYPES = '''<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
 <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
 <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>
 <Default Extension="png" ContentType="image/png"/>
 <Default Extension="gcode" ContentType="text/x.gcode"/>
</Types>
'''


def slice_info(s):
    s = re.sub(r'\s*<header_item key="OrcaSlicer-Version"[^>]*/>', '', s)
    s = re.sub(r'(key="X-BBL-Client-Version" value=")[^"]*', r'\g<1>' + VER, s)
    s = re.sub(r'(key="printer_model_id" value=")[^"]*', r'\g<1>' + A1_MODEL_ID, s)
    # keys Bambu 02.05 does not write
    s = re.sub(r'\s*<metadata key="(enable_filament_dynamic_map|has_filament_switcher)"[^>]*/>', '', s)
    return s


def png_bytes(px, n):
    raw = b''.join(b'\x00' + bytes(px[y * n * 3:(y + 1) * n * 3]) for y in range(n))
    chunk = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', n, n, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))


def draw_thumb(g, n):
    """Top-down plate preview from the extrusion moves, for slices that carry no thumbnail (Orca's CLI with the
    headband profiles writes none). Fitted to the parts, brighter with height."""
    segs, x, y, z = [], 0.0, 0.0, 0.0
    for line in g.decode(errors='ignore').splitlines():
        if not line.startswith(('G0', 'G1', 'G2', 'G3')):
            continue
        w = dict((t[0], t[1:]) for t in line.split(';')[0].split()[1:] if t[0] in 'XYZE')
        try:
            nx, ny = float(w.get('X', x)), float(w.get('Y', y))
            z = float(w.get('Z', z))
            e = float(w.get('E', 0))
        except ValueError:
            continue
        if e > 0 and line[1] != '0' and z > 0:
            segs.append((x, y, nx, ny, z))
        x, y = nx, ny
    xs = [s[0] for s in segs] + [s[2] for s in segs]
    ys = [s[1] for s in segs] + [s[3] for s in segs]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    zmax = max(s[4] for s in segs)
    k = (n - 8) / max(x1 - x0, y1 - y0, 1)
    ox, oy = (n - (x1 - x0) * k) / 2, (n - (y1 - y0) * k) / 2
    px = bytearray(b'\x1e\x22\x28' * (n * n))
    for ax, ay, bx, by, sz in sorted(segs, key=lambda s: s[4]):
        t = 0.35 + 0.65 * sz / zmax
        c = bytes((int(80 * t), int(220 * t), int(140 * t)))
        steps = max(1, int(max(abs(bx - ax), abs(by - ay)) * k))
        for i in range(steps + 1):
            u = i / steps
            cx = int(ox + (ax + (bx - ax) * u - x0) * k)
            cy = n - 1 - int(oy + (ay + (by - ay) * u - y0) * k)
            if 0 <= cx < n and 0 <= cy < n:
                j = (cy * n + cx) * 3
                px[j:j + 3] = c
    return png_bytes(px, n)


def main(src, dst):
    z = zipfile.ZipFile(src)
    g = z.read('Metadata/plate_1.gcode')
    head = g[:400].decode(errors='ignore')
    assert 'Bambu Lab A1' in g[:200000].decode(errors='ignore'), 'not an A1 plate'
    date = re.search(r'on (\d{4}-\d{2}-\d{2})', head).group(1)
    names = z.namelist()
    png = z.read('Metadata/plate_1.png') if 'Metadata/plate_1.png' in names else draw_thumb(g, 512)
    small = z.read('Metadata/plate_1_small.png') if 'Metadata/plate_1_small.png' in names else draw_thumb(g, 128)
    ps = z.read('Metadata/project_settings.config').decode()
    ps = re.sub(r'("version":\s*")[^"]*', r'\g<1>' + VER, ps)
    entries = [
        ('[Content_Types].xml', CONTENT_TYPES.encode(), zipfile.ZIP_DEFLATED),
        ('Metadata/plate_1.png', png, zipfile.ZIP_STORED),
        ('Metadata/plate_1_small.png', small, zipfile.ZIP_STORED),
        ('Metadata/plate_no_light_1.png', png, zipfile.ZIP_STORED),
        ('Metadata/plate_1.json', z.read('Metadata/plate_1.json'), zipfile.ZIP_DEFLATED),
        ('3D/3dmodel.model', MODEL.replace('{date}', date).encode(), zipfile.ZIP_DEFLATED),
        ('Metadata/project_settings.config', ps.encode(), zipfile.ZIP_DEFLATED),
        ('Metadata/plate_1.gcode.md5', hashlib.md5(g).hexdigest().upper().encode(), zipfile.ZIP_DEFLATED),
        ('Metadata/plate_1.gcode', g, zipfile.ZIP_DEFLATED),
        ('Metadata/_rels/model_settings.config.rels', GCODE_RELS.encode(), zipfile.ZIP_DEFLATED),
        ('Metadata/model_settings.config', MODEL_SETTINGS.encode(), zipfile.ZIP_DEFLATED),
        ('Metadata/slice_info.config', slice_info(z.read('Metadata/slice_info.config').decode()).encode(), zipfile.ZIP_DEFLATED),
        ('Metadata/filament_sequence.json', z.read('Metadata/filament_sequence.json'), zipfile.ZIP_DEFLATED),
        ('_rels/.rels', RELS.encode(), zipfile.ZIP_DEFLATED),
    ]
    with zipfile.ZipFile(dst, 'w') as out:
        for name, data, comp in entries:
            out.writestr(zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0)), data, compress_type=comp)
    # check
    o = zipfile.ZipFile(dst)
    assert o.testzip() is None
    g2 = o.read('Metadata/plate_1.gcode')
    assert g2 == g and o.read('Metadata/plate_1.gcode.md5').decode() == hashlib.md5(g2).hexdigest().upper()
    print(dst, 'ok', len(o.namelist()), 'entries,', sum(i.compress_size for i in o.infolist()) // 1000, 'kB packed')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
