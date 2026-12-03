#!/usr/bin/env python3
"""Generate the "Carvera Z1" Fusion tool library and machine definition.

Why the numbers are what they are: see ../docs/feeds-and-speeds.md
Install + workflow notes: see ../docs/handoff.md

Run:  python3 -I cnc/tools/build_library.py
Writes: cnc/Carvera Z1.json, cnc/Carvera Z1.mch, cnc/docs/feeds-and-speeds.md
"""

import json
import math
import pathlib
import uuid

OUT = pathlib.Path(__file__).resolve().parent.parent
NS = uuid.UUID("6f1a2c4e-0b7d-4f8a-9c3e-2d5b7a1e9f04")  # stable guid namespace

# ---------------------------------------------------------------- machine ---
N_MAX = 13000        # spindle ceiling, Makera spec
N_CAP = 12000        # working ceiling, leaves closed-loop headroom
N_FLOOR = 7000       # below this small cutters start rubbing in wood
VF_MACHINE = 1200    # max travel speed, Makera spec
VF_CAP = 1000        # working feed cap, keeps margin under VF_MACHINE
LIB_NAME = "Carvera Z1"

# ------------------------------------------------------------ feeds model ---
# fz = k * D, k by material. Floors stop tiny cutters from rubbing.
K_ALU, K_HARD, K_SOFT, K_PCB = 0.012, 0.030, 0.040, 0.008
FZ_FLOOR_ALU = 0.010
VF_CAP_PCB = 600
VF_PER_MM = 320      # per-diameter feed ceiling: a 17 kg lead-screw machine
VF_CAP_ALU_CORN = 600
VC_MIN_WOOD = 40.0   # m/min, below this small cutters burn instead of cut
# Wood runs harder than the rest (Kai, 2026-11-26: "could be run a lot more
# aggressively"): the feed goes to the machine's own ceiling and adaptive
# takes a wider bite. Aluminium and PCB keep the margins above.
VF_CAP_WOOD = VF_MACHINE
VF_PER_MM_WOOD = 400
AE_HARD, AE_SOFT = 0.38, 0.40    # adaptive radial engagement, x D
# Material removal ceiling in wood: ~60 W at the cutter out of a 150 W spindle.
# Only binds on deep passes - every shallow preset is far below it - but it is
# what stops a full-depth compression cut from stalling the spindle.
MRR_CAP_WOOD = 15000             # mm^3/min


def r_n(n):      return int(round(n / 100.0) * 100)
def r_vf(v):     return int(round(v / 10.0) * 10)
def r_mm(x):     return round(x, 3)


def vc(dc, n):   return math.pi * dc * n / 1000.0


def cap(d, *extra):
    return min(VF_CAP, VF_PER_MM * d, *extra) if extra else min(VF_CAP, VF_PER_MM * d)


def alu(d, z, lcf, kind, corn=False):
    """kind: 'slot' | 'adaptive'. Returns (n, vf, ap, ae)."""
    fz = max(K_ALU * d, FZ_FLOOR_ALU if d >= 1.0 else K_ALU * d)
    lim = cap(d, VF_CAP_ALU_CORN) if corn else cap(d)
    n = N_CAP
    if kind == "slot":
        return n, min(n * z * fz, lim), max(0.07 * d, 0.05), d
    ap = min(0.6 * d, 0.8 * lcf)
    vf = min(n * z * fz * 1.5, lim)      # 1.5x for chip thinning at ae=10%D
    return n, vf, ap, 0.10 * d


def chip_thinning(ae_frac):
    """Feed uplift that keeps the real chip at fz when the cut is narrower
    than half the cutter."""
    if ae_frac >= 0.5:
        return 1.0
    return 1.0 / math.sqrt(1.0 - (1.0 - 2.0 * ae_frac) ** 2)


def wood(d, z, lcf, species, kind):
    k = K_HARD if species == "hard" else K_SOFT
    fz = max(k * d, 0.008)
    lim = min(VF_CAP_WOOD, VF_PER_MM_WOOD * d)
    n_min = min(N_CAP, max(6000.0, VC_MIN_WOOD * 1000.0 / (math.pi * d)))
    n = min(max(lim / (z * fz), n_min), N_CAP)
    if kind == "slot":
        ap = (0.35 if species == "hard" else 0.6) * d
        return n, mrr_clamp(min(n * z * fz, lim), ap, d), ap, d
    ap = min((1.0 if species == "hard" else 1.5) * d, 0.8 * lcf)
    ae = AE_HARD if species == "hard" else AE_SOFT
    vf = min(n * z * fz * chip_thinning(ae), lim)
    return n, mrr_clamp(vf, ap, ae * d), ap, ae * d


def mrr_clamp(vf, ap, ae):
    return min(vf, MRR_CAP_WOOD / (ap * ae))


def pcb(d, z):
    fz = max(K_PCB * d, 0.004)
    n = N_CAP
    vf = min(n * z * fz, VF_CAP_PCB, VF_PER_MM * d)
    return n, vf, min(0.6, 0.5 * d), d


def preset(name, desc, category, query, n, vf, ap, ae, z, dc, plunge_ratio=0.4,
           key=""):
    n, vf = r_n(n), r_vf(vf)
    fz = vf / (n * z)                      # recomputed so stored values agree
    p = {
        "description": desc,
        "f_n": fz,
        "f_z": fz,
        "guid": str(uuid.uuid5(NS, key + name)),
        "material": {"category": category, "query": query, "use-hardness": False},
        "n": float(n),
        "n_ramp": float(n),
        "name": name,
        "ramp-angle": 2.0,
        "tool-coolant": "air",
        "use-stepdown": ap is not None,
        "use-stepover": ae is not None,
        "v_c": vc(dc, n),
        "v_f": float(vf),
        "v_f_leadIn": float(vf),
        "v_f_leadOut": float(vf),
        "v_f_plunge": float(r_vf(vf * plunge_ratio)),
        "v_f_ramp": float(vf),
        "v_f_transition": float(vf),
    }
    if ap is not None:
        p["stepdown"] = r_mm(ap)
    if ae is not None:
        p["stepover"] = r_mm(ae)
    return p


MAT_ALU = ("metal", "Aluminum")
MAT_WOOD = ("wood", "")
MAT_ANY = ("all", "")


def tool(key, ttype, desc, geom, vendor, product_id="", product_link="",
         presets=(), extra=None):
    t = {
        "BMC": "carbide",
        "description": desc,
        "geometry": geom,
        "guid": str(uuid.uuid5(NS, key)),
        "post-process": {
            "break-control": False,
            "comment": "",
            "diameter-offset": 0.0,
            "length-offset": 0.0,
            "live": True,
            "manual-tool-change": False,
            "number": 0.0,
            "turret": 0.0,
        },
        "product-id": product_id,
        "product-link": product_link,
        "start-values": {"presets": list(presets)},
        "type": ttype,
        "unit": "millimeters",
        "vendor": vendor,
    }
    if extra:
        t.update(extra)
    return t


def straight_geom(dc, lcf, sfdm, oal, nof, lb=None):
    lb = lb if lb is not None else min(lcf + 8.0, oal - 10.0)
    return {
        "CSP": False,
        "DC": float(dc),
        "HAND": True,
        "LB": float(lb),
        "LCF": float(lcf),
        "NOF": float(nof),
        "OAL": float(oal),
        "SFDM": float(sfdm),
        "assemblyGaugeLength": float(lb),
        "shoulder-diameter": float(sfdm),
        "shoulder-length": float(lcf),
    }


def chamfer_geom(dc, tip, included_deg, lcf, sfdm, oal, nof):
    ta = included_deg / 2.0
    lb = min(lcf + 10.0, oal - 10.0)
    return {
        "CSP": False,
        "DC": float(dc),
        "HAND": True,
        "LB": float(lb),
        "LCF": float(lcf),
        "NOF": float(nof),
        "OAL": float(oal),
        "SFDM": float(sfdm),
        "TA": float(ta),
        "assemblyGaugeLength": float(lb),
        "shoulder-diameter": float(sfdm),
        "shoulder-length": float(lcf),
        "tip-diameter": float(tip),
    }


def cone_len(dc, tip, included_deg):
    return (dc - tip) / 2.0 / math.tan(math.radians(included_deg / 2.0))


TOOLS = []
ROWS = []          # for the docs table


def note(tool_name, preset_name, n, vf, ap, ae, source):
    ROWS.append((tool_name, preset_name, n, vf, ap, ae, source))


# =============================================================== stock bits ==
# Makera ship 6 bits with the Z1: 2x spiral 'O' 3.175*12 for metal,
# 2x 30 deg x 0.3 mm engraving for metal, 2x 90 deg chamfering.
# Their own published parameters are used verbatim for the full-width presets.

def makera_preset(name, desc, mat, n, vf, pfeed, ap, ae, z, dc, key):
    p = preset(name, desc, mat[0], mat[1], n, vf, ap, ae, z, dc, key=key)
    p["v_f_plunge"] = float(pfeed)
    p["v_f_ramp"] = float(vf)
    return p


# --- T1  spiral 'O' single flute for metal, 3.175 x 12 -----------------------
g = straight_geom(3.175, 12.0, 3.175, 38.0, 1)
ps = []
# Wood rows are Makera's (10000 RPM, 1000 mm/min, 1.0 / 2.0 deep) raised to
# the machine's feed ceiling, with the speed raised so the chip stays 0.1 mm,
# and 1.5 deep in hardwood instead of 1.0.
for nm, mat, n, vf, pf, ap, src in [
    ("Aluminium - slot & profile", MAT_ALU, 12000, 500, 200, 0.2, "Makera"),
    ("Hardwood - slot & profile", MAT_WOOD, 12000, 1200, 400, 1.5, "Makera, raised"),
    ("Softwood / ply / MDF - slot & profile", MAT_WOOD, 12000, 1200, 400, 2.0, "Makera, raised"),
]:
    desc = "Makera published parameters" if src == "Makera" else "Makera's, raised to the feed ceiling"
    ps.append(makera_preset(nm, desc, mat, n, vf, pf,
                            ap, 3.175, 1, 3.175, key="t1" + nm))
    note("Spiral O 3.175 x 12 (1F, metal)", nm, n, vf, ap, 3.175, src)
for nm, mat, args in [
    ("Aluminium - adaptive", MAT_ALU, alu(3.175, 1, 12.0, "adaptive")),
    ("Hardwood - adaptive", MAT_WOOD, wood(3.175, 1, 12.0, "hard", "adaptive")),
]:
    n, vf, ap, ae = args
    ps.append(preset(nm, "Calculated - low radial engagement", mat[0], mat[1],
                     n, vf, ap, ae, 1, 3.175, key="t1" + nm))
    note("Spiral O 3.175 x 12 (1F, metal)", nm, r_n(n), r_vf(vf), round(ap, 2),
         round(ae, 2), "calc")
TOOLS.append(tool("z1-spiral-o-3175x12", "flat end mill",
                  'Makera Spiral "O" 1F 3.175 x 12 (metal) - Z1 stock bit', g,
                  "Makera", "spiral-o-single-flute-bit-for-metal-1-8-shank",
                  "https://global.makera.com/products/"
                  "spiral-o-single-flute-bit-for-metal-1-8-shank", ps))

# --- T2  30 deg x 0.3 mm single flute engraving bit for metal ----------------
lcf2 = cone_len(3.175, 0.3, 30)
g = chamfer_geom(3.175, 0.3, 30, lcf2, 3.175, 38.0, 1)
ps = []
for nm, mat, n, vf, pf, ap in [
    ("Aluminium - engrave", MAT_ALU, 12000, 500, 200, 0.2),
    ("Hardwood - engrave / V-carve", MAT_WOOD, 12000, 1000, 500, 1.0),
    ("Softwood / ply / MDF - V-carve", MAT_WOOD, 12000, 1000, 500, 2.0),
    ("PCB - isolation routing", MAT_ANY, 12000, 500, 200, 0.1),
]:
    ps.append(makera_preset(nm, "Makera published parameters", mat, n, vf, pf,
                            ap, None, 1, 3.175, key="t2" + nm))
    note("Engraving V-bit 30 deg x 0.3 (1F, metal)", nm, n, vf, ap, "-", "Makera")
TOOLS.append(tool("z1-engrave-30deg-03", "chamfer mill",
                  "Makera engraving bit 30 deg x 0.3 mm 1F (metal) - Z1 stock bit",
                  g, "Makera", "single-flute-engraving-bit-for-metal-1-8-shank",
                  "https://global.makera.com/products/"
                  "single-flute-engraving-bit-for-metal-1-8-shank", ps))

# --- T3  90 deg chamfering bit ----------------------------------------------
lcf3 = cone_len(3.175, 0.1, 90)
g = chamfer_geom(3.175, 0.1, 90, lcf3, 3.175, 38.0, 2)
ps = []
for nm, mat, n, vf, pf, ap in [
    ("Aluminium - chamfer", MAT_ALU, 12000, 600, 200, 0.2),
    ("Hardwood - chamfer", MAT_WOOD, 12000, 1200, 500, 1.0),
    ("Softwood / ply / MDF - chamfer", MAT_WOOD, 12000, 1200, 500, 2.0),
    ("PCB - chamfer / deburr", MAT_ANY, 12000, 500, 200, 0.1),
]:
    src = "Makera, raised" if nm.startswith("Hardwood") else "Makera"
    ps.append(makera_preset(nm, "Makera published parameters" if src == "Makera"
                            else "Makera's, raised to the feed ceiling", mat, n, vf, pf,
                            ap, None, 2, 3.175, key="t3" + nm))
    note("Chamfer 90 deg 3.175 (2F)", nm, n, vf, ap, "-", src)
TOOLS.append(tool("z1-chamfer-90", "chamfer mill",
                  "Makera chamfering bit 90 deg, 1/8\" shank - Z1 stock bit", g,
                  "Makera", "chamfering-bit",
                  "https://global.makera.com/products/chamfering-bit", ps))

# ========================================== Genmitsu corn cob (PCB) bits ====
# 10-piece 1/8" shank set. Flute lengths follow the published figures for the
# equivalent corn-bit range; they affect collision display only, not feeds.
CORN = [(0.8, 5.5), (1.0, 7.0), (1.2, 7.0), (1.5, 8.5), (1.8, 9.5),
        (2.0, 10.5), (2.4, 10.5), (2.5, 10.5), (3.0, 12.0), (3.175, 12.0)]
for d, lcf in CORN:
    z = 4            # geometric flute count
    ze = 2           # effective teeth for feed: serrations do not each take a
                     # full chip, so feeding them as 4 real flutes overruns
    g = straight_geom(d, lcf, 3.175, 38.0, z)
    ps = []
    specs = [("Aluminium - slot & profile", MAT_ALU, alu(d, ze, lcf, "slot", corn=True), 0.4),
             ("Hardwood - slot & profile", MAT_WOOD, wood(d, ze, lcf, "hard", "slot"), 0.35),
             ("Softwood / ply / MDF - slot", MAT_WOOD, wood(d, ze, lcf, "soft", "slot"), 0.35),
             ("PCB / FR4 - cut out", MAT_ANY, pcb(d, ze), 0.3)]
    if d >= 1.5:
        specs.insert(1, ("Aluminium - adaptive", MAT_ALU,
                         alu(d, ze, lcf, "adaptive", corn=True), 0.4))
        specs.insert(3, ("Hardwood - adaptive", MAT_WOOD,
                         wood(d, ze, lcf, "hard", "adaptive"), 0.35))
    for nm, mat, (n, vf, ap, ae), pr in specs:
        ps.append(preset(nm, "Calculated for the Z1", mat[0], mat[1], n, vf, ap,
                         ae, z, d, plunge_ratio=pr, key=f"corn{d}{nm}"))
        note(f"Corn cob {d} x {lcf} (4F)", nm, r_n(n), r_vf(vf), round(ap, 2),
             round(ae, 2), "calc")
    TOOLS.append(tool(f"genmitsu-corn-{d}", "flat end mill",
                      f"Genmitsu corn cob (PCB) {d} x {lcf}, 1/8\" shank", g,
                      "Genmitsu", presets=ps))

# ================================================= user-supplied extra bits ==
# --- tapered ball nose R0.5 x 15 x D3.175 x 38L, 2F --------------------------
# Taper half-angle from the vendor's own family rule (reproduces every angle in
# their D6/D8 table): tan A = (shank_radius - R) / flute_length.
# DC then follows Fusion's tapered-ball convention, which is the diameter of the
# extended cone at the tip plane, not the ball diameter. See docs.
ta = math.degrees(math.atan((3.175 / 2 - 0.5) / 15.0))
_a = math.radians(ta)
RE_T = 0.5
dc_t = 2 * RE_T * (math.cos(_a) - (1 - math.sin(_a)) * math.tan(_a))
lb = 15.0 + 8.0
g = {
    "CSP": False, "DC": dc_t, "HAND": True, "LB": lb, "LCF": 15.0, "NOF": 2.0,
    "OAL": 38.0, "RE": RE_T, "SFDM": 3.175, "TA": ta,
    "assemblyGaugeLength": lb,
    "shoulder-diameter": dc_t + 2 * 15.0 * math.tan(_a),
    "shoulder-length": 15.0,
}
ps = []
for nm, mat, (n, vf, ap, ae), so in [
    ("Aluminium - 3D finish", MAT_ALU, alu(1.0, 2, 15.0, "slot"), 0.12),
    ("Hardwood - 3D finish", MAT_WOOD, wood(1.0, 2, 15.0, "hard", "slot"), 0.20),
    ("Softwood / ply / MDF - 3D finish", MAT_WOOD, wood(1.0, 2, 15.0, "soft", "slot"), 0.25),
]:
    ps.append(preset(nm, "Calculated - scallop finishing at the 1.0 mm ball tip",
                     mat[0], mat[1], n, vf, None, so, 2, 1.0, key="taper" + nm))
    note("Tapered ball nose R0.5 x 15 (2F)", nm, r_n(n), r_vf(vf), "-", so, "calc")
TOOLS.append(tool("ali-taper-ball-r05-15", "tapered mill",
                  "Tapered ball nose R0.5 x 15 x 3.175 shank x 38L, 2F "
                  f"({ta:.2f} deg per side)", g, "", presets=ps,
                  extra={"tapered-type": "tapered_ball"}))

# --- 2.0 x 12 two flute flat, 3.175 shank, 38L -------------------------------
for key, d, lcf, z, label in [
    ("ali-flat-2x12-2f", 2.0, 12.0, 2, "2 x 12 x 3.175 x 38L, 2F up-cut"),
    ("ali-flat-2x10-1f", 2.0, 10.0, 1, "2 x 10 x 3.175 x 38L, single flute"),
]:
    g = straight_geom(d, lcf, 3.175, 38.0, z)
    ps = []
    for nm, mat, args, pr in [
        ("Aluminium - adaptive", MAT_ALU, alu(d, z, lcf, "adaptive"), 0.4),
        ("Aluminium - slot & profile", MAT_ALU, alu(d, z, lcf, "slot"), 0.4),
        ("Hardwood - adaptive", MAT_WOOD, wood(d, z, lcf, "hard", "adaptive"), 0.35),
        ("Hardwood - slot & profile", MAT_WOOD, wood(d, z, lcf, "hard", "slot"), 0.35),
        ("Softwood / ply / MDF - slot", MAT_WOOD, wood(d, z, lcf, "soft", "slot"), 0.35),
    ]:
        n, vf, ap, ae = args
        ps.append(preset(nm, "Calculated for the Z1", mat[0], mat[1], n, vf, ap,
                         ae, z, d, plunge_ratio=pr, key=key + nm))
        note(f"Flat {d} x {lcf} ({z}F)", nm, r_n(n), r_vf(vf), round(ap, 2),
             round(ae, 2), "calc")
    TOOLS.append(tool(key, "flat end mill", label, g, "", presets=ps))

# --- M3 x 0.5 thread mill, DM153 --------------------------------------------
NT = 18          # full-form: 9 mm cutting length / 0.5 mm pitch
lb = 9.0 + 8.0
g = {
    "CSP": False, "DC": 2.4, "HAND": True, "LB": lb, "LCF": 9.0, "NOF": 3.0,
    "NT": float(NT), "OAL": 50.0, "SFDM": 4.0, "TP": 0.5, "TPN": 0.5, "TPX": 0.5,
    "assemblyGaugeLength": lb, "shoulder-diameter": 4.0, "shoulder-length": 9.0,
    "thread-profile-angle": 60.0, "thread-tip-type": "point",
}
ps = []
for nm, mat, n, vf, dc in [
    ("Aluminium - thread mill M3 x 0.5", MAT_ALU, 8000, 240, 2.4),
    ("Hardwood - thread mill M3 x 0.5", MAT_WOOD, 10000, 600, 2.4),
]:
    ps.append(preset(nm, "Calculated - feed is at the cutter centre line",
                     mat[0], mat[1], n, vf, None, None, 3, dc,
                     plunge_ratio=0.3, key="thread" + nm))
    note("Thread mill M3 x 0.5 (DM153, 3F)", nm, n, vf, "-", "-", "calc")
TOOLS.append(tool("ali-threadmill-m3x05", "thread mill",
                  "Thread mill M3 x 0.5 (DM153) d2.4 x 9 CEL, 4 mm shank, 3F "
                  "- NEEDS 4 mm COLLET", g, "", presets=ps))

# --- 3 mm chamfer mills, 90 deg and 60 deg, 2F uncoated ----------------------
for key, inc in [("ali-chamfer-3mm-90", 90), ("ali-chamfer-3mm-60", 60)]:
    g = chamfer_geom(3.0, 0.2, inc, 8.0, 3.0, 50.0, 2)
    ps = []
    for nm, mat, n, vf, ap, pr in [
        ("Aluminium - chamfer", MAT_ALU, 12000, 500, 0.2, 0.4),
        ("Hardwood - chamfer", MAT_WOOD, 12000, 1000, 1.0, 0.5),
        ("Softwood / ply / MDF - chamfer", MAT_WOOD, 12000, 1000, 2.0, 0.5),
    ]:
        ps.append(preset(nm, "Calculated at the mid-cone effective diameter",
                         mat[0], mat[1], n, vf, ap, None, 2, 3.0,
                         plunge_ratio=pr, key=key + nm))
        note(f"Chamfer {inc} deg 3 mm (2F)", nm, n, vf, ap, "-", "calc")
    TOOLS.append(tool(key, "chamfer mill",
                      f"Chamfer mill 3 mm {inc} deg, 2F uncoated, 3 mm shank x "
                      "50L - NEEDS 3 mm COLLET", g, "Yangou", presets=ps))

# --- compression (up & down cut) 3.175 x 17, 2F, 38.5 OAL --------------------
# Fusion has no compression type, so this is a flat end mill: the geometry is a
# plain 2-flute cylinder, only the helix flips direction part way up. What the
# presets have to respect is the up-cut zone at the tip - any pass shallower
# than that is a down-cut bit with nowhere to put its chips.
# Every wood preset here stays at the working spindle ceiling instead of
# dropping RPM to chase chip load: a deep pass needs the spindle near rated
# speed to make its power. Feed is then whatever the removal-rate cap allows.
UPCUT_ZONE = 3.0        # typical up-cut length on a 1/8" compression bit
AP_MIN_COMP = 5.0       # minimum pass depth, up-cut zone plus margin
g = straight_geom(3.175, 17.0, 3.175, 38.5, 2, lb=20.0)
ps = []
for nm, ap, ae, desc in [
    ("Ply / laminate - one pass to 6 mm", 6.0, 3.175,
     "Through the sheet in one pass, so both faces stay clean. Removal-rate limited."),
    ("Ply / sheet - 7 mm passes", 7.0, 3.175,
     "For sheet over 6 mm. Each pass still clears the up-cut zone."),
    ("Hardwood - slot & profile", AP_MIN_COMP, 3.175,
     "5 mm is the shallowest pass that still gets past the up-cut zone."),
    ("Hardwood - adaptive, deep", 10.0, round(AE_HARD * 3.175, 2),
     "Deep and narrow: this bit's best mode on this machine."),
    ("Softwood / MDF - slot", 6.0, 3.175,
     "Removal-rate limited, same as ply."),
]:
    vf = mrr_clamp(VF_CAP_WOOD, ap, ae)
    ps.append(preset(nm, desc, MAT_WOOD[0], MAT_WOOD[1], N_CAP, vf, ap, ae, 2,
                     3.175, plunge_ratio=0.3, key="comp" + nm))
    note("Compression 3.175 x 17 (2F)", nm, N_CAP, r_vf(vf), ap, ae, "calc")
ALU_OFF_LABEL = ("Compression geometry packs chips into the cut in metal. "
                 "Reach for T1 or T15 in aluminium unless you have a reason.")
ps.append(preset("Aluminium - profile (off-label)", ALU_OFF_LABEL, MAT_ALU[0],
                 MAT_ALU[1], 12000, 500, 0.3, 3.175, 2, 3.175,
                 plunge_ratio=0.3, key="compalu"))
note("Compression 3.175 x 17 (2F)", "Aluminium - profile (off-label)", 12000,
     500, 0.3, 3.175, "calc")
TOOLS.append(tool("ali-compression-3175x17", "flat end mill",
                  "Compression up & down cut 3.175 x 17, 2F, 1/8\" shank x "
                  "38.5L - no pass shallower than 5 mm", g, "", presets=ps))

# ------------------------------------------------------------------ output ---
for i, t in enumerate(TOOLS, start=1):
    t["post-process"]["number"] = float(i)
    t["post-process"]["length-offset"] = float(i)
    t["post-process"]["diameter-offset"] = float(i)

lib = {"data": TOOLS, "version": 36}
(OUT / f"{LIB_NAME}.json").write_text(json.dumps(lib, indent=1, sort_keys=True))
print(f"{LIB_NAME}.json: {len(TOOLS)} tools, "
      f"{sum(len(t['start-values']['presets']) for t in TOOLS)} presets")

# generated reference doc: the model, then every preset in the library
preamble = f"""# Feeds, speeds and depth of cut - Carvera Z1

Generated by `tools/build_library.py`. Edit the model there, not this file.

## What constrains this machine

| Limit | Value | Where it comes from |
|---|---|---|
| Spindle | 0 - {N_MAX} RPM, 150 W, closed loop | Makera Z1 spec |
| Working spindle ceiling used here | {N_CAP} RPM | leaves closed-loop headroom under load |
| Max travel speed | {VF_MACHINE} mm/min | Makera Z1 spec - this is the hard ceiling |
| Working feed cap used here | {VF_CAP} mm/min in aluminium; {VF_CAP_WOOD} in wood | margin under the travel limit, except in wood, which runs at it (Kai, 2026-11-26) |
| Per-diameter feed cap | {VF_PER_MM} x D mm/min; {VF_PER_MM_WOOD} x D in wood | 17 kg frame on Acme lead screws: small cutters are deflection limited long before they are chip limited |
| Aluminium single-pass depth | under 1 mm | Makera's own published guidance |
| Resolution | 0.02 mm | Makera Z1 spec |

## The model

Chip load scales with diameter: `fz = k x D`, with k = {K_ALU} in aluminium,
{K_HARD} in hardwood, {K_SOFT} in softwood/ply/MDF and {K_PCB} in FR4. Spindle speed
in aluminium sits at the working ceiling because the machine is RPM limited, not
power limited, at these diameters. In wood the speed is chosen so the chip load
lands in range *under* the feed cap, with a floor that keeps surface speed above
{VC_MIN_WOOD} m/min so small cutters cut rather than burn.

Adaptive presets take ~10% radial engagement in aluminium, {AE_HARD:.0%} in hardwood
and {AE_SOFT:.0%} in softwood, at a full cutter's depth or more. In wood the feed
carries the chip-thinning uplift for that width. Slot presets are full width.

**Wood was made more aggressive on 2026-11-26**, at Kai's word, after the
pendant ran in oak: feed to the machine's {VF_MACHINE} mm/min, adaptive from 25% to
{AE_HARD:.0%} of the cutter, and the 3.175 single flute's hardwood slotting from 1.0 to
1.5 mm deep. On the 3.175 mm single flute that roughly doubles the adaptive's
material removal (about 2.4 to 4.5 cm3/min in hardwood). Listen to the first
cut at these numbers. To go back, the previous wood model was: feed cap 1000
mm/min and 320 x D, adaptive at 25% engagement with a flat 1.4 feed uplift,
and Makera's own 10000 RPM / 1000 mm/min / 1.0 mm (hardwood) and 2.0 mm
(softwood) for the single flute's slotting, 1000 mm/min for the 90 deg chamfer
in hardwood. On the 3.175 single flute that gave hardwood adaptive at 10500
RPM, 1000 mm/min, 3.17 x 0.79.

Where Makera publish numbers for their own bits, those are used verbatim rather
than calculated - they are marked "Makera" in the table, or "Makera, raised" where the wood
numbers were pushed past them. The calculated model
reproduces them to within a few percent on the 3.175 mm single flute, which is
the cross-check that the model is sane.

Corn cob bits are fed as 2 effective teeth, not 4. The serrations do not each
take a full chip, and feeding them as four real flutes overruns the machine.

Everything here is a *starting* point. Listen to the cut.

## Every preset in the library

"""
lines = ["| Tool | Preset | RPM | Feed mm/min | Stepdown mm | Stepover mm | Source |",
         "|---|---|---:|---:|---:|---:|---|"]
for r in ROWS:
    lines.append("| " + " | ".join(str(x) for x in r) + " |")
(OUT / "docs" / "feeds-and-speeds.md").write_text(preamble + "\n".join(lines) + "\n")
print("docs/feeds-and-speeds.md written")
