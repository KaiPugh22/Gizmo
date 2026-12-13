#!/usr/bin/env python3
"""Make an Orca-sliced, Bambu-repacked .gcode.3mf openable in Bambu Studio 02.05.

Usage: python3 -I patch_for_studio.py IN.gcode.3mf OUT.gcode.3mf [--force]

Why, and what it changes: see README.md next to this file.
Pure stdlib. Never changes a motion line: only comment lines in the G-code's
HEADER_BLOCK / CONFIG_BLOCK, the md5 entry, and Metadata/project_settings.config.
"""
import hashlib
import io
import json
import os
import re
import sys
import zipfile

DEFAULT_VERSION = "02.05.00.66"

# Keys GCodeProcessor::apply_config reads (or Studio's own A1 files carry) that
# Orca 2.4.1 leaves out. Values are what Studio 02.05.00.66 itself writes for an
# A1 (single extruder). kind: "fil" = one value per filament, "ext" = one per
# extruder, "scalar" = single value.
GCODE_KEYS = {
    "filament_map_2": ("fil", "0"),
    "filament_nozzle_map": ("fil", "0"),
    "filament_volume_map": ("fil", "0"),
    "filament_pre_cooling_temperature": ("fil", "0"),
    "extruder_nozzle_stats": ("ext", "Standard#1"),
    "extruder_max_nozzle_count": ("ext", "1"),
    "hotend_cooling_rate": ("ext", "2"),
    "hotend_heating_rate": ("ext", "2"),
    "enable_pre_heating": ("scalar", "0"),
    "machine_hotend_change_time": ("scalar", "0"),
    "machine_switch_extruder_time": ("scalar", "0"),
    "machine_prepare_compensation_time": ("scalar", "260"),
}
# project_settings.config has no filament_map_2 in Studio's own files; leave it out there.
PROJECT_KEYS = {k: v for k, v in GCODE_KEYS.items() if k != "filament_map_2"}


def die(msg):
    sys.stderr.write("patch_for_studio: " + msg + "\n")
    sys.exit(1)


def values_for(kind, val, n_fil, n_ext):
    if kind == "fil":
        return [val] * n_fil
    if kind == "ext":
        return [val] * n_ext
    return val


def is_comment(line):
    return line.lstrip(b" \t").startswith(b";") or line.strip() == b""


def patch_gcode(data, version, n_fil, n_ext, log):
    lines = data.splitlines(keepends=True)
    eol = b"\r\n" if lines and lines[0].endswith(b"\r\n") else b"\n"

    def idx(tag):
        for i, l in enumerate(lines):
            if l.rstrip(b"\r\n") == tag:
                return i
        die("G-code has no %r line" % tag.decode())

    h0, h1 = idx(b"; HEADER_BLOCK_START"), idx(b"; HEADER_BLOCK_END")
    c0, c1 = idx(b"; CONFIG_BLOCK_START"), idx(b"; CONFIG_BLOCK_END")
    e0 = idx(b"; EXECUTABLE_BLOCK_START")
    if not (h0 < h1 < c0 < c1 < e0):
        die("unexpected block order in G-code")

    # 1. Producer line. Studio only reads the CONFIG_BLOCK of G-code whose comments
    #    contain "BambuStudio", and load_from_gcode_file wants a line starting "; BambuStudio".
    header = lines[h0 + 1:h1]
    if any(l.startswith(b"; BambuStudio") for l in lines[:e0]):
        log.append("producer line already present")
        new_header = header
    else:
        new_header = [("; BambuStudio %s" % version).encode() + eol] + header
        log.append("added header line '; BambuStudio %s'" % version)

    # 2. Config keys: add if missing, fill if present but empty.
    cfg = lines[c0 + 1:c1]
    keyre = re.compile(rb"^; ([A-Za-z0-9_]+) = ?(.*?)\r?\n?$")
    present = {}
    for i, l in enumerate(cfg):
        m = keyre.match(l)
        if m:
            present[m.group(1).decode()] = (i, m.group(2))
    for key, (kind, val) in sorted(GCODE_KEYS.items()):
        v = values_for(kind, val, n_fil, n_ext)
        text = v if isinstance(v, str) else ",".join(v)
        newline = ("; %s = %s" % (key, text)).encode() + eol
        if key in present and present[key][1].strip() != b"":
            continue
        if key in present:
            cfg[present[key][0]] = newline
            log.append("filled empty config key %s = %s" % (key, text))
        else:
            # keep the block alphabetical, like both slicers write it
            pos = len(cfg)
            for i, l in enumerate(cfg):
                m = keyre.match(l)
                if m and m.group(1).decode() > key:
                    pos = i
                    break
            cfg.insert(pos, newline)
            log.append("added config key %s = %s" % (key, text))
        present = {}
        for i, l in enumerate(cfg):
            m = keyre.match(l)
            if m:
                present[m.group(1).decode()] = (i, m.group(2))

    out = lines[:h0 + 1] + new_header + lines[h1:c0 + 1] + cfg + lines[c1:]
    new = b"".join(out)

    # Proofs: every added/changed line is a comment; non-comment lines identical;
    # everything from EXECUTABLE_BLOCK_START to the end is byte-identical.
    for l in new_header + cfg:
        if not is_comment(l):
            die("internal error: a patched line is not a comment")
    old_cmd = [l for l in lines if not is_comment(l)]
    new_cmd = [l for l in out if not is_comment(l)]
    if old_cmd != new_cmd:
        die("internal error: non-comment lines differ")
    old_exe = b"".join(lines[e0:])
    if not new.endswith(old_exe):
        die("internal error: executable block differs")
    log.append("non-comment lines identical: %d lines" % len(old_cmd))
    log.append("executable block identical: %d bytes, sha1 %s"
               % (len(old_exe), hashlib.sha1(old_exe).hexdigest()))
    return new


def patch_project(data, n_fil, n_ext, log):
    d = json.loads(data.decode("utf-8"))
    was_sorted = list(d) == sorted(d)
    added = []
    for key, (kind, val) in PROJECT_KEYS.items():
        if key not in d or d[key] in ("", []):
            d[key] = values_for(kind, val, n_fil, n_ext)
            added.append(key)
    if not added:
        return data
    if was_sorted:
        d = dict(sorted(d.items()))
    text = json.dumps(d, indent="\t", ensure_ascii=False)
    if data.endswith(b"\n"):
        text += "\n"
    log.append("project_settings.config: added " + ", ".join(sorted(added)))
    return text.encode("utf-8")


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    force = "--force" in argv
    if len(args) != 2:
        die("usage: patch_for_studio.py IN.gcode.3mf OUT.gcode.3mf [--force]")
    src, dst = args
    if os.path.abspath(src) == os.path.abspath(dst):
        die("OUT must differ from IN")
    if os.path.exists(dst) and not force:
        die("%s exists; pass --force to replace it" % dst)

    zin = zipfile.ZipFile(src)
    names = zin.namelist()
    proj = json.loads(zin.read("Metadata/project_settings.config")) \
        if "Metadata/project_settings.config" in names else {}
    version = proj.get("version") or DEFAULT_VERSION
    n_fil = len(proj.get("filament_colour", ["x"])) or 1
    n_ext = len(proj.get("nozzle_diameter", ["x"])) or 1

    log = []
    replaced = {}
    gcodes = [n for n in names if re.fullmatch(r"Metadata/plate_\d+\.gcode", n)]
    if not gcodes:
        die("no Metadata/plate_N.gcode inside " + src)
    for g in gcodes:
        new = patch_gcode(zin.read(g), version, n_fil, n_ext, log)
        replaced[g] = new
        old_md5 = zin.read(g + ".md5").decode().strip() if g + ".md5" in names else ""
        md5 = hashlib.md5(new).hexdigest()
        md5 = md5.upper() if old_md5.isupper() or not old_md5 else md5
        replaced[g + ".md5"] = md5.encode()
        log.append("%s.md5 %s -> %s" % (g, old_md5, md5))
    if "Metadata/project_settings.config" in names:
        raw = zin.read("Metadata/project_settings.config")
        new = patch_project(raw, n_fil, n_ext, log)
        if new != raw:
            replaced["Metadata/project_settings.config"] = new

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zout:
        for info in zin.infolist():
            data = replaced.get(info.filename, zin.read(info.filename))
            ni = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            ni.compress_type = info.compress_type
            ni.create_system = info.create_system
            ni.external_attr = info.external_attr
            zout.writestr(ni, data)
    zin.close()

    # Check the result before writing it.
    chk = zipfile.ZipFile(io.BytesIO(buf.getvalue()))
    bad = chk.testzip()
    if bad:
        die("zip test failed on " + bad)
    for g in gcodes:
        if hashlib.md5(chk.read(g)).hexdigest().lower() != chk.read(g + ".md5").decode().strip().lower():
            die("md5 entry does not match " + g)
    log.append("zip test clean; md5 entries match")

    tmp = dst + ".part"
    with open(tmp, "wb") as f:
        f.write(buf.getvalue())
    os.replace(tmp, dst)
    log.append("wrote %s (%d bytes)" % (dst, len(buf.getvalue())))
    print("\n".join(log))


if __name__ == "__main__":
    main(sys.argv[1:])
