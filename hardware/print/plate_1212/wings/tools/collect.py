import json, os, sys, subprocess, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from health import health
P='/Users/kai/Documents/SideProjects/Gizmo/hardware/print'; S=os.path.dirname(os.path.abspath(__file__))
OUT='/Users/kai/Documents/SideProjects/Gizmo/hardware/print/plate_1212/wings/parts'
L={k:json.load(open(os.path.join(P,k,f)))['OVR'] for k,f in [('wings_parallel_1211','layout_parallel.json'),('rack_1211','layout_racks.json'),('wings_1209','layout_precision.json')]}
pp=lambda pl,f: os.path.join(P,pl,'build/c2/print/parts',f)
GEAR='modelled 5 mm one-layer ring 0.1 off the first-layer convex hull is part of the STL (spans tooth spaces, never enters one); keep Orca brim off'
# name, file, posed source, design source, qty, tier, ovr (layout, key), note
R=[
 ('sector_R','sector_R.stl',pp('wings_parallel_1211','sector.stl'),'cad/wings/stl/sector.stl',1,1,('wings_parallel_1211','sector'),
  '23T half gear + arm, parallel redesign. Flat on its underside, teeth and arm on the bed, 12.5 tall; two horizontal insert holes bridge. '+GEAR),
 ('sector_L','sector_L.stl',pp('wings_parallel_1211','sector_L.stl'),'cad/wings/stl/left/sector_L.stl',1,1,('wings_parallel_1211','sector_L'),'as sector_R, mirror. '+GEAR),
 ('pinion24_R','pinion24_R.stl',pp('wings_parallel_1211','pinion24.stl'),'cad/wings/stl/pinion24.stl',1,1,('wings_parallel_1211','pinion24'),
  '25T swing pinion (name kept). Gear face down, hub up; profile default walls/infill (3 walls, 15 %). '+GEAR),
 ('pinion24_L','pinion24_L.stl',pp('wings_parallel_1211','pinion24_L.stl'),'cad/wings/stl/left/pinion24_L.stl',1,1,('wings_parallel_1211','pinion24_L'),'as pinion24_R. '+GEAR),
 ('base_lower_print_R','base_lower_print_R.stl',pp('wings_parallel_1211','base_lower_print.stl'),'cad/wings/stl/base_lower_print.stl',1,1,('wings_parallel_1211','base_lower_print'),
  'printed lower base layer under the 3.0 alu top, flat underside down, 3.95 tall (3.92 as sliced at 0.12). Orca outer_only 5 mm brim: stays out of the five 3.6 holes and the servo window.'),
 ('base_lower_print_L','base_lower_print_L.stl',pp('wings_parallel_1211','base_lower_print_L.stl'),'cad/wings/stl/left/base_lower_print_L.stl',1,1,('wings_parallel_1211','base_lower_print_L'),'as _R, the left plan (bigger).'),
 ('rack_print','rack_print.stl',pp('rack_1211','rack_print.stl'),'cad/wings/stl/rack_print.stl',2,1,('rack_1211','rack_print'),
  'printed stand-in rack, one per wing (the left is the same prism turned over). Flat, 5.0 tall, either face down. '+GEAR+' (also spans the two Ø3.4 slots).'),
 ('pinion16_R','pinion16_R.stl',pp('wings_1209','pinion16.stl'),'cad/wings/stl/pinion16.stl',1,2,('wings_1209','pinion16'),
  'fan 16T, 7 thick, straight; flipped so the spline socket opens upward. '+GEAR),
 ('pinion16_L','pinion16_L.stl',pp('wings_1209','pinion16_L.stl'),'cad/wings/stl/left/pinion16_L.stl',1,2,('wings_1209','pinion16_L'),'as pinion16_R. '+GEAR),
 ('cassette_spacer_R','cassette_spacer_R.stl',pp('wings_1209','cassette_spacer.stl'),'cad/wings/stl/cassette_spacer.stl',1,2,('wings_1209','cassette_spacer'),
  'flat, 5.0 tall, the two Ø4.0 insert holes up. Modelled 5 mm hull ring in the STL; keep Orca brim off.'),
 ('cassette_spacer_L','cassette_spacer_L.stl',pp('wings_1209','cassette_spacer_L.stl'),'cad/wings/stl/left/cassette_spacer_L.stl',1,2,('wings_1209','cassette_spacer_L'),'as _R. Modelled ring in the STL.'),
 ('cassette_clamp_L','cassette_clamp_L.stl',pp('wings_1209','cassette_clamp_L.stl'),'cad/wings/stl/left/cassette_clamp_L.stl',1,2,('wings_1209','cassette_clamp_L'),
  'LEFT only: the right clamp was cut in 6061 on 2026-12-11. Flat, countersinks up, 3.0 tall. Modelled ring in the STL.'),
 ('leaf_L','leaf_L.stl',os.path.join(S,'leaf_L_current_aligned.stl'),'cad/wings/stl/left/leaf_L.stl',1,2,('wings_1209','leaf_L'),
  'LEFT only: the right leaf was cut in 6061 on 2026-12-11. Flat, countersinks up, 3.6 tall, 4 walls 40 % gyroid. Re-posed from the CURRENT source with wings_1209/place_parts.py and turned -6.000 deg about z to its min-area box (pose only): the posed leaf_L on wings_1209/short/overnight is the pre-parallel export (11042 tris; same volume 1847.5 and bed face, vertices within 0.21). Modelled ring in the STL.'),
 ('spacers','spacers.stl',pp('wings_1209','spacers.stl'),'cad/wings/stl/spacers.stl',2,2,('wings_1209','spacers'),
  'one set per wing (symmetric): five Ø6.15/Ø3.3 tubes upright, Ø9 feet down (3.45, 3.9, 3.9, 1.0, 21.55). Orca outer_only 5 mm brim (round tubes, no gap to fill).'),
 ('assembly_shim','assembly_shim.stl',pp('wings_1209','assembly_shim_1.stl'),'cad/wings/stl/assembly_shim.stl',4,2,('wings_1209','assembly_shim_1'),
  'two per wing (symmetric), an assembly tool, 2.36 as sliced. Modelled 3 mm hull ring spans the fork slot; keep Orca brim off.'),
]
rows=[]; tot=0; brimtot=0
for name,f,src,dsrc,q,tier,(lay,key),note in R:
    h=health(src); dst=os.path.join(OUT,f)
    subprocess.run(['cp','-n',src,dst],check=True)
    assert hashlib.md5(open(dst,'rb').read()).hexdigest()==h['md5'], name
    ovr=L[lay][key]; sx,sy,sz=h['size']
    orca=ovr.get('brim_type')=='outer_only'; bw=float(ovr.get('brim_width',0)) if orca else 0
    fp=(sx+2*bw)*(sy+2*bw)
    tot+=q*sx*sy; brimtot+=q*fp
    rows.append(dict(name=name,file=f,src=os.path.relpath(src,'/Users/kai/Documents/SideProjects/Gizmo') if src.startswith('/Users') else 'fresh re-pose of '+dsrc+' (scratch)',
        design_src='hardware/'+dsrc,md5=h['md5'],qty=q,tier=tier,footprint_xy=[sx,sy],footprint_with_orca_brim_xy=[round(sx+2*bw,2),round(sy+2*bw,2)],
        height=sz,tris=h['tris'],health=dict(finite=h['finite'],closed=h['closed'],bad_edges=h['bad_edges'],degenerate=h['degenerate'],zmin=h['zmin'],volume_mm3=h['volume'],bed_face_mm2=h['bed_face']),
        ovr=ovr,layout_from=lay+'/'+key,note=note))
    print('%-19s q%d t%d %6.2f x %6.2f x %5.2f %6d tris closed=%s fin=%s zmin=%s %s'%(name,q,tier,sx,sy,sz,h['tris'],h['closed'],h['finite'],h['zmin'],h['md5']))
print('bbox area sum (x qty) %.0f mm2; with Orca brims %.0f mm2'%(tot,brimtot))
for t in (1,2): print('tier',t,'%.0f mm2'%sum(r['qty']*r['footprint_with_orca_brim_xy'][0]*r['footprint_with_orca_brim_xy'][1] for r in rows if r['tier']==t))
json.dump(rows,open(os.path.join(S,'wings_parts.draft.json'),'w'),indent=1)
