"""Write lids_studio.3mf: the lids plate as an UNSLICED project in Bambu Studio's own layout, for Kai to open and
slice in Studio 02.05 (it crashes re-reading our Orca G-code). Why, and what was checked: README.md, "Bambu Studio".

    ~/.local/share/crown-gaze-venv/bin/python -I make_studio_project.py

Meshes, positions, per-object settings and blockers come from lids.3mf (make_layout.py + build_plate_blockers.py),
unchanged. Settings: Studio's own normalised copy of this plate's settings (studio_settings_base.json, saved by
Studio 02.05 on 2026-12-11), with this plate's profile values put back where Studio changed them.
"""
import glob, json, os, re, uuid, zipfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC, OUT = os.path.join(HERE, 'lids.3mf'), os.path.join(HERE, 'lids_studio.3mf')
BASE = os.path.join(HERE, 'studio_settings_base.json')
z = zipfile.ZipFile(SRC)
root = z.read('3D/3dmodel.model').decode()
ms = z.read('Metadata/model_settings.config').decode()


def mat(s):
    a = list(map(float, s.split())); M = np.eye(4); M[:3, :3] = np.array(a[:9]).reshape(3, 3).T; M[:3, 3] = a[9:12]
    return M


def mesh(path, oid):
    t = z.read(path.lstrip('/')).decode()
    o = re.search(r'<object id="%s"[^>]*>(.*?)</object>' % oid, t, re.S).group(1)
    v = np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', o), float)
    f = np.array(re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', o), int)
    return v, f


# --- read our project: per object, its settings and its parts in world (bed) coordinates ---------------------------
objs = []
for m in re.finditer(r'<object id="(\d+)"[^>]*>\s*<components>(.*?)</components>', root, re.S):
    oid = m.group(1)
    item = re.search(r'<item objectid="%s"[^>]*?(?:transform="([^"]+)")?[^>]*/>' % oid, root)
    IT = mat(item.group(1)) if item and item.group(1) else np.eye(4)
    cfg = re.search(r'<object id="%s">(.*?)</object>' % oid, ms, re.S).group(1)
    okeys = re.findall(r'^    <metadata key="([^"]+)" value="([^"]*)"/>', cfg, re.M)
    subtypes = dict(re.findall(r'<part id="(\d+)" subtype="([^"]+)">', cfg))
    names = dict(re.findall(r'<part id="(\d+)" subtype="[^"]+">\s*<metadata key="name" value="([^"]*)"', cfg))
    parts = []
    for path, sub, tr in re.findall(r'<component p:path="([^"]+)" objectid="(\d+)"[^>]*transform="([^"]+)"', m.group(2)):
        v, f = mesh(path, sub)
        W = (IT @ mat(tr) @ np.c_[v, np.ones(len(v))].T).T[:, :3]
        parts.append(dict(name=names[sub], subtype=subtypes[sub], v=W, f=f))
    objs.append(dict(keys=okeys, parts=parts))
assert [o['parts'][0]['subtype'] for o in objs] == ['normal_part'] * len(objs)

# --- extra: the pink stone's cradle (Kai, 2026-12-11: "add the cradle for the pink stone"), beside the lids.
# The mesh comes from the stone cups plate it printed from: stl/cradle_pink.stl holds garbage floats (README.md).
# Its settings there: tree supports from the bed under the rim, 30 deg; the brim is 5 now (memory: brims back on).
STONES = os.path.join(HERE, '..', 'stones', 'stone_cups_sliced.3mf')
PINK_AT = (200.0, 128.0)
t = zipfile.ZipFile(STONES).read('3D/Objects/cradle_pink.stl_3.model').decode()
pv = np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', t), float)
pf = np.array(re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', t), int)
pv = pv - [(pv[:, 0].min() + pv[:, 0].max()) / 2 - PINK_AT[0], (pv[:, 1].min() + pv[:, 1].max()) / 2 - PINK_AT[1], pv[:, 2].min()]
objs.append(dict(keys=[('name', 'cradle_pink'), ('extruder', '1'), ('enable_support', '1'), ('support_type', 'tree(auto)'),
                       ('support_on_build_plate_only', '1'), ('support_threshold_angle', '30'),
                       ('brim_type', 'outer_only'), ('brim_width', '5')],
                 parts=[dict(name='cradle_pink', subtype='normal_part', v=pv, f=pf)]))

# --- write Studio's layout: one Objects/object_N.model per object, ids unique across the package --------------------
NS = ('xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/'
      'package/2021" xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p"')
HEAD = '<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" %s>\n' % NS
U = lambda: str(uuid.uuid4())
files, res, build, mset, inst = {}, [], [], [], []
sub_id, obj_id = 1, 1000
for n, o in enumerate(objs, 1):
    allv = np.concatenate([p['v'] for p in o['parts']])
    org = np.array([(allv[:, 0].min() + allv[:, 0].max()) / 2, (allv[:, 1].min() + allv[:, 1].max()) / 2, allv[:, 2].min()])
    body, comps, pset = [], [], []
    for p in o['parts']:
        c = (p['v'].min(0) + p['v'].max(0)) / 2
        local = p['v'] - c; off = c - org
        vx = '\n'.join('     <vertex x="%.6f" y="%.6f" z="%.6f"/>' % tuple(q) for q in local)
        tx = '\n'.join('     <triangle v1="%d" v2="%d" v3="%d"/>' % tuple(t) for t in p['f'])
        body.append('  <object id="%d" p:UUID="%s" type="%s">\n   <mesh>\n    <vertices>\n%s\n    </vertices>\n'
                    '    <triangles>\n%s\n    </triangles>\n   </mesh>\n  </object>'
                    % (sub_id, U(), 'model' if p['subtype'] == 'normal_part' else 'other', vx, tx))
        tr = '1 0 0 0 1 0 0 0 1 %.6f %.6f %.6f' % tuple(off)
        comps.append('    <component p:path="/3D/Objects/object_%d.model" objectid="%d" p:UUID="%s" transform="%s"/>'
                     % (n, sub_id, U(), tr))
        pset.append('    <part id="%d" subtype="%s">\n      <metadata key="name" value="%s"/>\n'
                    '      <metadata key="matrix" value="1 0 0 %.6f 0 1 0 %.6f 0 0 1 %.6f 0 0 0 1"/>\n'
                    '      <mesh_stat face_count="%d" edges_fixed="0" degenerate_facets="0" facets_removed="0" '
                    'facets_reversed="0" backwards_edges="0"/>\n    </part>'
                    % (sub_id, p['subtype'], p['name'], off[0], off[1], off[2], len(p['f'])))
        sub_id += 1
    files['3D/Objects/object_%d.model' % n] = (HEAD + ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n <resources>\n'
                                              + '\n'.join(body) + '\n </resources>\n <build/>\n</model>\n')
    res.append('  <object id="%d" p:UUID="%s" type="model">\n   <components>\n%s\n   </components>\n  </object>'
               % (obj_id, U(), '\n'.join(comps)))
    build.append('  <item objectid="%d" p:UUID="%s" transform="1 0 0 0 1 0 0 0 1 %.6f %.6f %.6f" printable="1"/>'
                 % (obj_id, U(), *org))
    keys = '\n'.join('    <metadata key="%s" value="%s"/>' % kv for kv in o['keys'])
    mset.append('  <object id="%d">\n%s\n    <metadata face_count="%d"/>\n%s\n  </object>'
                % (obj_id, keys, sum(len(p['f']) for p in o['parts']), '\n'.join(pset)))
    inst.append('    <model_instance>\n      <metadata key="object_id" value="%d"/>\n      <metadata key="instance_id" '
                'value="0"/>\n      <metadata key="identify_id" value="%d"/>\n    </model_instance>' % (obj_id, 100 + n))
    obj_id += 1

files['3D/3dmodel.model'] = (HEAD + ' <metadata name="Application">BambuStudio-02.05.00.66</metadata>\n'
                             ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
                             ' <metadata name="Title">Eyelids clean reprint (unsliced, for Bambu Studio)</metadata>\n'
                             ' <resources>\n' + '\n'.join(res) + '\n </resources>\n <build p:UUID="%s">\n' % U()
                             + '\n'.join(build) + '\n </build>\n</model>\n')
files['3D/_rels/3dmodel.model.rels'] = (
    '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
    + '\n'.join(' <Relationship Target="/3D/Objects/object_%d.model" Id="rel-%d" Type="http://schemas.microsoft.com/'
                '3dmanufacturing/2013/01/3dmodel"/>' % (n, n) for n in range(1, len(objs) + 1)) + '\n</Relationships>')
files['Metadata/model_settings.config'] = (
    '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n' + '\n'.join(mset) + '\n  <plate>\n'
    '    <metadata key="plater_id" value="1"/>\n    <metadata key="plater_name" value="Eyelids"/>\n'
    '    <metadata key="locked" value="false"/>\n    <metadata key="filament_map_mode" value="Auto For Flush"/>\n'
    '    <metadata key="filament_maps" value="1"/>\n' + '\n'.join(inst) + '\n  </plate>\n</config>\n')
files['Metadata/cut_information.xml'] = ('<?xml version="1.0" encoding="utf-8"?>\n<objects>\n' + ''.join(
    ' <object id="%d">\n  <cut_id id="0" check_sum="1" connectors_cnt="0"/>\n </object>\n' % n
    for n in range(1, len(objs) + 1)) + '</objects>')
files['Metadata/filament_sequence.json'] = '{"plate_1":{"sequence":[]}}'
files['Metadata/slice_info.config'] = ('<?xml version="1.0" encoding="UTF-8"?>\n<config>\n  <header>\n'
                                       '    <header_item key="X-BBL-Client-Type" value="slicer"/>\n'
                                       '    <header_item key="X-BBL-Client-Version" value="02.05.00.66"/>\n'
                                       '  </header>\n</config>\n')
files['[Content_Types].xml'] = (
    '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
    ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
    ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
    ' <Default Extension="png" ContentType="image/png"/>\n <Default Extension="gcode" ContentType="text/x.gcode"/>\n</Types>')
files['_rels/.rels'] = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/'
                        'package/2006/relationships">\n <Relationship Target="/3D/3dmodel.model" Id="rel-1" '
                        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>')

# --- settings: Studio's normalised copy, with this plate's profile values put back -------------------------------
S = json.load(open(BASE))
ref = {}
for f in ('machine_a1', 'process_lids_0.08_grip', 'filament_pla_grip'):
    ref.update(json.load(open(os.path.join(HERE, 'profiles', f + '.json'))))
SKIP = {'name', 'inherits', 'from', 'setting_id', 'filament_settings_id', 'print_settings_id', 'printer_settings_id',
        'version', 'compatible_printers', 'compatible_printers_condition', 'instantiation', 'type', 'filament_id',
        'is_custom_defined', 'best_object_pos', 'change_filament_gcode', 'upward_compatible_machine',
        'enable_prime_tower'}   # formatting only, Studio's newer template, or one filament (no tower)
put = []
for k, v in ref.items():
    if k in SKIP or k not in S:
        continue
    want = [str(x) for x in (v if isinstance(v, list) else [v])]
    have = [str(x) for x in (S[k] if isinstance(S[k], list) else [S[k]])]
    if want != have:
        S[k] = v if isinstance(S[k], list) == isinstance(v, list) else (want if isinstance(S[k], list) else want[0])
        put.append(k)
S['print_settings_id'] = 'Lids clean 0.08 @BBL A1 (grip start)'
S['version'] = '02.05.00.66'
files['Metadata/project_settings.config'] = json.dumps(S, indent=4)

with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as w:
    for name, data in files.items():
        w.writestr(name, data)
print('wrote', OUT, '| profile values put back over Studio\'s:', ', '.join(put) or 'none')
for o in objs:
    p = o['parts'][0]; mn, mx = p['v'].min(0), p['v'].max(0)
    print('  %-10s bed x %.1f..%.1f  y %.1f..%.1f  z %.2f..%.2f  + %d blockers'
          % (p['name'], mn[0], mx[0], mn[1], mx[1], mn[2], mx[2], len(o['parts']) - 1))
