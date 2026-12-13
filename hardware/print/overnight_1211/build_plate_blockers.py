import os
ROOT = os.environ.get("THIRDEYE_ROOT", os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")))
VER = os.environ.get("THIRDEYE_VER", "v11")   # design generation folder: ROOT/<VER>/world, ROOT/<VER>/print

"""Build an Orca/Bambu project 3MF: one object per eye part (positions from the one-plate layout), with per-object
support/brim settings. The global profile still comes from the slicer's --load-settings."""
import numpy as np, os, json, zipfile, uuid, sys

SRC = os.path.join(ROOT, VER, 'print', 'parts')
OUT = sys.argv[1]
dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])

POS = {  # v11 changed parts only (eyeball, coupler, sockets, yaw link carry over from v10)
    'frame': (8, 8), 'cover': (131, 8),
    'core_pip': (8, 78), 'upper_lid': (90, 78), 'lower_lid': (90, 116),
    'link_upper': (158, 78), 'link_lower': (168, 78),
}
SMALL = dict(enable_support='0', brim_type='no_brim')
BRIMMED = dict(brim_type='outer_only', brim_width='5')
RAFT = dict(raft_layers='3')
SHELLS = dict(enable_support='0', brim_type='no_brim', sparse_infill_density='5%', wall_loops='3', sparse_infill_pattern='lightning')
OVR = {
    'frame': dict(SHELLS, ironing_type='top'), 'cover': dict(SHELLS),
    'upper_lid': RAFT, 'lower_lid': RAFT, 'eyeball': dict(BRIMMED, support_critical_regions_only='1'),
    'core_pip': dict(enable_support='0', brim_type='no_brim'),     # print-in-place: designed fins carry the stubs
    'pitch_coupler': SMALL, 'socket_upper': SMALL, 'socket_lower': SMALL, 'socket_yaw': SMALL,
    'link_upper': SMALL, 'link_lower': SMALL, 'link_yaw': SMALL,
}
# Optional layout file, so another design line can drive this without editing the table above:
#   python3 build_plate.py <out.3mf> <layout.json>      {"POS": {...}, "OVR": {...}, "title": "..."}
# The compact line needs it - its parts are named differently and the normal line's POS would
# send it looking for frame.stl / cover.stl that do not exist in c2/print/parts.
TITLE = 'Third Eye v11 - changed parts'
if len(sys.argv) > 2:
    _cfg = json.load(open(sys.argv[2]))
    POS = {k: tuple(v) for k, v in _cfg['POS'].items()}
    OVR = _cfg['OVR']
    TITLE = _cfg.get('title', TITLE)
import math
def prism(poly, z0, z1):
    """closed prism mesh from a CCW polygon (list of (x, y)) between z0 and z1 -> (verts, tris)"""
    n = len(poly)
    V = [(x, y, z0) for x, y in poly] + [(x, y, z1) for x, y in poly] + [(0, 0, z0), (0, 0, z1)]
    cx = sum(p[0] for p in poly) / n; cy = sum(p[1] for p in poly) / n
    V[2 * n] = (cx, cy, z0); V[2 * n + 1] = (cx, cy, z1)
    T = []
    for i in range(n):
        j = (i + 1) % n
        T += [(i, j, n + j), (i, n + j, n + i), (2 * n, j, i), (2 * n + 1, n + i, n + j)]
    return np.array(V, float), np.array(T)
def box(x0, x1, y0, y1, z0, z1):
    return prism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)
def ring(r, z0, z1, n=64):
    return prism([(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n)) for k in range(n)], z0, z1)
BLOCKERS = {}
# Local change (crown_bits_1209, 2026-12-09): support blockers from the layout file, as boxes in each part's own
# posed-STL coordinates: {"BLOCKERS": {"saddle": [[x0, x1, y0, y1, z0, z1], ...]}}. README.md, "Saddle".
ROT_SHELL = np.eye(3)
design_min = np.zeros(3)
if len(sys.argv) > 2 and 'BLOCKERS' in _cfg:
    for _n, _boxes in _cfg['BLOCKERS'].items():
        BLOCKERS[_n] = [('blocker %d' % (_i + 1), box(*_b)) for _i, _b in enumerate(_boxes)]

def read(p):
    b = open(p, 'rb').read(); n = int.from_bytes(b[80:84], 'little')
    return np.frombuffer(b, dt, count=n, offset=84).copy()

meshes = {}
for name, (px, py) in POS.items():
    v = read(os.path.join(SRC, name + '.stl'))['v'].reshape(-1, 3).astype(np.float64)
    mn = v.min(0)
    v -= np.array([mn[0] - px, mn[1] - py, mn[2]])
    meshes[name] = v
allv = np.concatenate(list(meshes.values()))
AT = _cfg.get('AT', (128, 128)) if len(sys.argv) > 2 else (128, 128)
shift = np.array([AT[0] - (allv[:, 0].min() + allv[:, 0].max()) / 2, AT[1] - (allv[:, 1].min() + allv[:, 1].max()) / 2, 0])

def weld(v):
    q = np.round(v, 5)
    uniq, inv = np.unique(q, axis=0, return_inverse=True)
    return uniq, inv.reshape(-1, 3)

NS = ('xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
      'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p"')
z = zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED)
res, items, rels, ms = [], [], [], []
plate_inst = []
for i, (name, v) in enumerate(meshes.items()):
    v = v + shift
    c = (v.min(0) + v.max(0)) / 2
    verts, tris = weld(v - c)
    mesh_id, obj_id = 2 * i + 1, 2 * i + 2
    path = '/3D/Objects/%s_%d.model' % (name, i + 1)
    vx = '\n'.join('     <vertex x="%.6f" y="%.6f" z="%.6f"/>' % tuple(p) for p in verts)
    tx = '\n'.join('     <triangle v1="%d" v2="%d" v3="%d"/>' % tuple(t) for t in tris)
    z.writestr(path[1:], '<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" %s>\n'
               ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n <resources>\n  <object id="%d" p:UUID="%s" type="model">\n'
               '   <mesh>\n    <vertices>\n%s\n    </vertices>\n    <triangles>\n%s\n    </triangles>\n   </mesh>\n  </object>\n'
               ' </resources>\n <build/>\n</model>\n' % (NS, mesh_id, uuid.uuid4(), vx, tx))
    tr = '1 0 0 0 1 0 0 0 1 %.6f %.6f %.6f' % tuple(c)
    extra_comp, extra_parts = '', ''
    for bi, (bname, (bv, bt)) in enumerate(BLOCKERS.get(name, [])):
        bid = 200 + 10 * i + bi
        to_print = (v.min(0) - design_min)                     # design -> print translation for this part
        bvl = bv @ ROT_SHELL.T + to_print - c
        bpath = '/3D/Objects/%s_blocker_%d.model' % (name, bi + 1)
        z.writestr(bpath[1:], '<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" %s>\n'
                   ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n <resources>\n  <object id="%d" p:UUID="%s" type="model">\n'
                   '   <mesh>\n    <vertices>\n%s\n    </vertices>\n    <triangles>\n%s\n    </triangles>\n   </mesh>\n  </object>\n'
                   ' </resources>\n <build/>\n</model>\n' % (NS, bid, uuid.uuid4(),
                   '\n'.join('     <vertex x="%.6f" y="%.6f" z="%.6f"/>' % tuple(p) for p in bvl),
                   '\n'.join('     <triangle v1="%d" v2="%d" v3="%d"/>' % tuple(t) for t in bt)))
        extra_comp += '\n    <component p:path="%s" objectid="%d" p:UUID="%s" transform="%s"/>' % (bpath, bid, uuid.uuid4(), tr)
        rels.append(' <Relationship Target="%s" Id="rel-b%d" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>' % (bpath, bid))
        extra_parts += ('\n    <part id="%d" subtype="support_blocker">\n      <metadata key="name" value="%s"/>\n'
                        '      <metadata key="matrix" value="1 0 0 %.6f 0 1 0 %.6f 0 0 1 %.6f 0 0 0 1"/>\n    </part>' % (bid, bname, *c))
        bb = bvl + c
        print('   + %-42s X %.1f..%.1f  Y %.1f..%.1f  Z %.1f..%.1f' % (bname, bb[:, 0].min(), bb[:, 0].max(), bb[:, 1].min(), bb[:, 1].max(), bb[:, 2].min(), bb[:, 2].max()))
    res.append('  <object id="%d" p:UUID="%s" type="model">\n   <components>\n    <component p:path="%s" objectid="%d" p:UUID="%s" transform="%s"/>'
               '%s\n   </components>\n  </object>' % (obj_id, uuid.uuid4(), path, mesh_id, uuid.uuid4(), tr, extra_comp))
    items.append('  <item objectid="%d" p:UUID="%s" transform="1 0 0 0 1 0 0 0 1 0 0 0" printable="1"/>' % (obj_id, uuid.uuid4()))
    rels.append(' <Relationship Target="%s" Id="rel-%d" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>' % (path, i + 1))
    ov = ''.join('\n    <metadata key="%s" value="%s"/>' % kv for kv in OVR[name].items())
    m = '1 0 0 %.6f 0 1 0 %.6f 0 0 1 %.6f 0 0 0 1' % tuple(c)
    ms.append('  <object id="%d">\n    <metadata key="name" value="%s"/>\n    <metadata key="extruder" value="1"/>%s\n'
              '    <part id="%d" subtype="normal_part">\n      <metadata key="name" value="%s"/>\n      <metadata key="matrix" value="%s"/>\n'
              '      <metadata key="source_file" value="%s.stl"/>\n    </part>%s\n  </object>' % (obj_id, name, ov, mesh_id, name, m, name, extra_parts))
    plate_inst.append('    <model_instance>\n      <metadata key="object_id" value="%d"/>\n      <metadata key="instance_id" value="0"/>\n'
                      '      <metadata key="identify_id" value="%d"/>\n    </model_instance>' % (obj_id, 100 + i))
    print('%-16s %6d verts %6d tris  centre (%.1f, %.1f, %.1f)  %s' % (name, len(verts), len(tris), *c, OVR[name] or 'profile defaults'))

z.writestr('3D/3dmodel.model', '<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" %s>\n'
           ' <metadata name="Application">BambuStudio-02.06.00.51</metadata>\n <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
           ' <metadata name="Title">%s</metadata>\n <resources>\n%s\n </resources>\n <build p:UUID="%s">\n%s\n </build>\n</model>\n'
           % (NS, TITLE, '\n'.join(res), uuid.uuid4(), '\n'.join(items)))
z.writestr('3D/_rels/3dmodel.model.rels', '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n%s\n</Relationships>\n' % '\n'.join(rels))
z.writestr('Metadata/model_settings.config', '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n%s\n  <plate>\n    <metadata key="plater_id" value="1"/>\n'
           '    <metadata key="plater_name" value="Third Eye - all parts"/>\n    <metadata key="locked" value="false"/>\n%s\n  </plate>\n  <assemble>\n  </assemble>\n</config>\n'
           % ('\n'.join(ms), '\n'.join(plate_inst)))
z.writestr('Metadata/project_settings.config', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'project_settings.config'), 'rb').read())
z.writestr('[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
           ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
           ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
           ' <Default Extension="png" ContentType="image/png"/>\n <Default Extension="gcode" ContentType="text/x.gcode"/>\n</Types>\n')
z.writestr('_rels/.rels', '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
           ' <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n')
z.close()
print('wrote', OUT, os.path.getsize(OUT), 'bytes')

# layout.json beside the output (render_plate.py labels the parts with it)
_M = {}
for _k, (_px, _py) in POS.items():
    _v = read(os.path.join(SRC, _k + '.stl'))['v'].reshape(-1, 3).astype(float)
    _mn = _v.min(0); _M[_k] = _v - np.array([_mn[0] - _px, _mn[1] - _py, _mn[2]])
_all = np.concatenate(list(_M.values()))
_sh = np.array([AT[0] - (_all[:, 0].min() + _all[:, 0].max()) / 2, AT[1] - (_all[:, 1].min() + _all[:, 1].max()) / 2])
json.dump({k: [list(v[:, :2].min(0) + _sh), list(v[:, :2].max(0) + _sh)] for k, v in _M.items()},
          open(os.path.join(os.path.dirname(os.path.abspath(OUT)), 'layout.json'), 'w'))
