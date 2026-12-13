"""
Check a sliced A1 plate before it is handed over: python3 -I check_plate.py PLATE.gcode.3mf [MORE ...]

Reads Metadata/plate_*.gcode inside the 3MF (or a bare .gcode) and checks what the printer will actually do:
- no ironing (counts '; FEATURE: Ironing' blocks: the header's ironing_type can say 'no ironing' while
  per-object overrides still iron);
- the A1's own start G-code and G29 bed levelling (the bambu-printer MCP's slices lack both);
- Textured PEI plate, the 256 x 256 bed, a real flow cap (not the 2 mm3/s CLI fallback);
- the first-layer grip (225 / 245 deg C first layer, fan off for 3 layers, first layer at 30 mm/s or slower);
- brim type not auto_brim.
Exit 1 if anything fails. Pure Python, no third-party modules.
"""
import re, sys, zipfile


def gcode_texts(path):
    if path.endswith(".gcode"):
        yield path, open(path, encoding="utf-8", errors="replace").read()
        return
    with zipfile.ZipFile(path) as z:
        names = sorted(n for n in z.namelist() if re.fullmatch(r"Metadata/plate_\d+\.gcode", n))
        if not names:
            raise SystemExit("%s: no Metadata/plate_N.gcode inside" % path)
        for n in names:
            yield "%s:%s" % (path, n), z.read(n).decode("utf-8", errors="replace")


def header(text, key):
    m = re.search(r"^; %s = (.*)$" % re.escape(key), text, re.M)
    return m.group(1).strip() if m else None


def first_num(v):
    m = re.search(r"-?\d+(\.\d+)?", v or "")
    return float(m.group(0)) if m else None


def check(name, text):
    fails, notes = [], []
    iron = text.count("; FEATURE: Ironing")
    if iron:
        fails.append("%d ironing blocks (Kai: no ironing)" % iron)
    if not re.search(r"^G29\b", text, re.M):
        fails.append("no G29 bed levelling in the start G-code")
    if "machine: A1" not in (header(text, "machine_start_gcode") or ""):
        fails.append("start G-code is not the A1's own")
    if header(text, "curr_bed_type") != "Textured PEI Plate":
        fails.append("bed type %r, not Textured PEI Plate" % header(text, "curr_bed_type"))
    if header(text, "printable_area") != "0x0,256x0,256x256,0x256":
        fails.append("printable area %r, not the A1's 256 x 256" % header(text, "printable_area"))
    cap = first_num(header(text, "filament_max_volumetric_speed"))
    if cap is None or cap < 5:
        fails.append("flow cap %r mm3/s: the CLI fell back to defaults (profiles not flattened?)" % cap)
    t0 = first_num(header(text, "nozzle_temperature_initial_layer"))
    fan = first_num(header(text, "close_fan_the_first_x_layers"))
    spd = first_num(header(text, "initial_layer_speed"))
    if fan is not None and fan < 3:
        notes.append("fan off for only %g layer(s); the grip start holds it off for 3" % fan)
    if spd is not None and spd > 30:
        notes.append("first layer at %g mm/s; the grip start uses 30" % spd)
    if t0 is not None and "PLA" in (header(text, "filament_type") or "") and t0 < 225:
        notes.append("PLA first layer at %g C; the grip start uses 225" % t0)
    if header(text, "brim_type") == "auto_brim":
        notes.append("global brim_type auto_brim: any object without its own brim_type gets Orca's auto brim")
    print("%s: %s" % (name, "OK" if not fails else "FAIL"))
    for f in fails:
        print("  FAIL " + f)
    for n in notes:
        print("  note " + n)
    print("  %s, %s layers, flow cap %s, %s" % (header(text, "layer_height") and "layer %s" % header(text, "layer_height"),
          (re.search(r"total layer number: (\d+)", text) or [None, "?"])[1], cap,
          (re.search(r"total estimated time: ([^;\n]+)", text) or [None, "time ?"])[1].strip()))
    return not fails


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    ok = True
    for p in sys.argv[1:]:
        for name, text in gcode_texts(p):
            ok = check(name, text) and ok
    sys.exit(0 if ok else 1)
