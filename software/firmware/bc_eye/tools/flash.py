#!/usr/bin/env python3
"""Program BC-EYE over USB, and prove the new firmware is actually running.

This is the thing behind "BC-EYE Flash.app". It builds, uploads over the UF2 bootloader's
serial DFU, waits for the board to come back, and then checks two things that an upload
tool normally leaves you to assume: that the build timestamp in the boot banner actually
changed, and that the saved calibration is still there.

Stdlib only, on purpose. tools/calibrate.py needs numpy and scipy from .venv; this one
must keep working when that environment is the thing that is broken, because the way out
of a bad flash is another flash.

The one thing to understand before using it: BC-EYE HAS NO RESET BUTTON. Uploads work by
touching the running application's USB serial port at 1200 baud, which makes it jump to
the bootloader. An application that does not bring USB up cannot be touched, so there is
nothing to jump from - and getting back into the bootloader then needs a jumper from J18
pin 10 to pin 6, fitted with USB unplugged. `bc_eye_worn` is exactly such an application.
flash.py therefore treats it as a one-way door and says so before doing it, rather than
after. See docs/flashing.md.

    python3 tools/flash.py                 pick an environment, build, upload, verify
    python3 tools/flash.py --env bc_eye    skip the menu
    python3 tools/flash.py --build-only    compile and report size, upload nothing
    python3 tools/flash.py --verify        just report what is on the board now
    python3 tools/flash.py --yes           do not ask (refuses one-way doors anyway)
"""

import glob
import os
import re
import subprocess
import sys
import termios
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)

# Where PlatformIO actually is on this machine. ~/.platformio/penv/bin/pio looks like the
# right path and does not exist here.
PIO_CANDIDATES = [
    os.path.expanduser("~/.local/bin/pio"),
    "/opt/homebrew/bin/pio",
    "/usr/local/bin/pio",
]

# Each environment, with the one thing about it that matters before you flash it.
#
# `usb` is the field that drives everything else: it says whether the application this
# build produces can be reached by the next upload. False means a hardware jumper stands
# between you and the flash after it.
ENVIRONMENTS = [
    {
        "name": "bc_eye",
        "title": "Bench console",
        "usb": True,
        "note": "USB console on, `tune` and `read` work, uploads over USB afterwards.",
    },
    {
        "name": "bc_eye_worn",
        "title": "Worn",
        "usb": False,
        "note": "No console and NO USB - this is what goes on a head.",
        "danger": (
            "This build never brings USB up, and BC-EYE has no reset button. After it,\n"
            "       the next upload needs a jumper from J18 pin 10 to pin 6 fitted with\n"
            "       USB UNPLUGGED, then USB plugged back in, to reach the bootloader."
        ),
    },
    {
        "name": "bc_eye_servo_sweep",
        "title": "Servo sweep",
        "usb": True,
        "note": "Bench rig: drives one servo between two angles for ever, from boot.",
        "danger": (
            "This moves a servo continuously from the moment it powers on, with no\n"
            "       console needed to start it. Never put it on a head, and keep the\n"
            "       mechanism clear before plugging in."
        ),
    },
    {
        "name": "bc_eye_servo_all",
        "title": "Every servo sweep",
        "usb": True,
        "note": "Bench rig: every servo channel end to end for ever, from boot. Servos off the mechanism.",
        "danger": (
            "This moves every servo channel to its limits continuously from the moment\n"
            "       it powers on. Only with servos off the mechanism. `bc_eye` puts the\n"
            "       console build back."
        ),
    },
    {
        "name": "bc_eye_eye_assembly",
        "title": "Eye assembly",
        "usb": True,
        "note": "Bench rig: at boot the eye sweeps once inside its limits, then is held stiff at 90 for fitting.",
        "danger": (
            "This moves the eye servos from the moment it powers on and keeps them\n"
            "       powered. For fitting the eye only; flash `bc_eye` back once it is assembled."
        ),
    },
]


def find_pio():
    for path in PIO_CANDIDATES:
        if os.path.isfile(path) and os.access(path, os.X_OK):
            return path
    found = subprocess.run(["which", "pio"], capture_output=True, text=True)
    if found.returncode == 0 and found.stdout.strip():
        return found.stdout.strip()
    return None


def ports():
    return sorted(glob.glob("/dev/cu.usbmodem*"))


# ------------------------------------------------------------------ talking to the board

def open_console():
    """Open the board's USB serial port in raw mode, or None if there is no port."""
    import fcntl
    import struct
    found = ports()
    if not found:
        return None
    try:
        fd = os.open(found[0], os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    except OSError:
        return None
    try:
        a = termios.tcgetattr(fd)
        a[0] = a[1] = a[3] = 0
        a[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
        a[4] = a[5] = termios.B115200
        a[6] = list(a[6])
        a[6][termios.VMIN] = 0
        a[6][termios.VTIME] = 0
        termios.tcsetattr(fd, termios.TCSANOW, a)
        fcntl.ioctl(fd, 0x8004746D, struct.pack("I", 0x002 | 0x004))
    except (OSError, termios.error):
        # termios.error is NOT a subclass of OSError, so catching OSError alone leaked the
        # descriptor and came out as a traceback instead of "no port".
        os.close(fd)
        return None
    time.sleep(0.4)
    return fd


def in_bootloader():
    """True if the UF2 bootloader is the thing on USB, not an application.

    It mounts a drive with INFO_UF2.TXT on it. This matters because the bootloader also
    presents a serial port, so "a port exists" does not mean "an application is running"
    - and answering `ver` into the bootloader gets silence that looks identical to a
    board that is merely still booting.
    """
    return bool(glob.glob("/Volumes/*/INFO_UF2.TXT"))


def drain(fd, secs):
    out = b""
    end = time.time() + secs
    while time.time() < end:
        try:
            chunk = os.read(fd, 4096)
        except OSError:
            chunk = b""
        if chunk:
            out += chunk
        else:
            time.sleep(0.01)
    return out.decode("utf-8", "replace")


def read_board(settle=0.0, wait_s=0.0, port_wait_s=None):
    """Ask the board what it is running and what calibration it holds.

    Asks rather than listens. The boot banner carries the same build string, but it goes
    out before the host has the port open and is lost - which is exactly why `ver` exists.
    Nothing here resets the board.

    Returns None when there is no port, which is a normal answer and not an error: a worn
    build has none by design, and during an upload the port legitimately disappears.
    """
    if settle:
        time.sleep(settle)
    # Two different waits, which used to be one. How long a PORT may take to appear is
    # about the USB bus - it only matters after an upload, when it legitimately vanishes
    # and comes back. How long the BOARD may take to answer is about its boot, which
    # blocks for seconds on VCAP1 and the actuator hold-off. Conflating them meant a
    # plain status read with nothing plugged in sat for the full 15 s waiting for a port
    # that was never coming, freezing every button in the GUI behind it.
    deadline = time.time() + wait_s
    port_deadline = time.time() + (wait_s if port_wait_s is None else port_wait_s)
    while True:
        if ports():
            break
        if time.time() >= port_deadline:
            return None
        time.sleep(0.5)
    if in_bootloader():
        return {"built": None, "cal": {}, "cal_from_flash": False, "raw": "",
                "bootloader": True}
    fd = open_console()
    if fd is None:
        return None
    try:
        text = drain(fd, 0.3)
        # Ask repeatedly rather than once. A full boot takes several seconds - ads_begin
        # alone blocks for over three waiting on VCAP1, then there is the actuator
        # hold-off and the wing homing - and console_tick() does not read a byte until
        # all of it is done. A single probe lands inside that window and gets silence,
        # which used to come out as a blank result that every branch then skipped.
        while True:
            os.write(fd, b"ver\n")
            text += drain(fd, 1.2)
            if re.search(r"ver: built ", text) or time.time() >= deadline:
                break
        os.write(fd, b"tune\n")
        text += drain(fd, 1.5)
    except (OSError, termios.error):
        return None
    finally:
        try:
            os.close(fd)
        except OSError:
            pass
    return parse_board(text)


def parse_board(text):
    if text is None:
        return None
    built = None
    match = re.search(r"ver: built (.+?)(?: \| pins |$)", text, re.M)
    if not match:
        match = re.search(r"BC-EYE, built (.+)", text)
    if match:
        built = match.group(1).strip()
    cal = {}
    for row in text.splitlines():
        parts = row.strip().split()
        if len(parts) == 2:
            try:
                cal[parts[0]] = float(parts[1])
            except ValueError:
                pass
    return {
        "built": built,
        "cal": cal,
        "cal_from_flash": "cal: loaded from flash" in text or "cal: from flash" in text,
        "raw": text,
    }


# ------------------------------------------------------------------ build and upload

def run(cmd, cwd=PROJECT):
    """Run a command with its output going straight to the terminal."""
    return subprocess.call(cmd, cwd=cwd)


def build(pio, env):
    print(f"\n  building {env}...\n")
    return run([pio, "run", "-e", env])


def built_in_artifact(env):
    """The build string embedded in the firmware that was just compiled.

    This, not the board's previous reading, is the right thing to compare against.
    __DATE__/__TIME__ only change when console.cpp is itself recompiled, so a change
    confined to lib/ relinks a new image carrying the OLD stamp - and comparing the board
    against its own past reading then warns that an upload failed when it succeeded.
    Comparing against the artifact asks the question that actually matters: is the board
    running the image I just built?

    What it does not prove: when the stamp did not change, a completely failed upload
    also matches. It is positive evidence, not a cryptographic check. docs/flashing.md.
    """
    elf = os.path.expanduser(
        f"~/.cache/crown-firmware-pio/bc_eye/build/{env}/firmware.elf")
    try:
        with open(elf, "rb") as handle:
            blob = handle.read()
    except OSError:
        return None
    match = re.search(rb"ver: built ([ -~]+?) \| pins ", blob)
    return match.group(1).decode("ascii", "replace") if match else None


UF2_FAMILY = "0xADA52840"  # nRF52840, as the Adafruit UF2 bootloader expects
UF2CONV = os.path.expanduser(
    "~/.platformio/packages/framework-arduinoadafruitnrf52/tools/uf2conv/uf2conv.py")
BUILD_ROOT = os.path.expanduser("~/.cache/crown-firmware-pio/bc_eye/build")


def uf2_drive():
    found = glob.glob("/Volumes/*/INFO_UF2.TXT")
    return os.path.dirname(found[0]) if found else None


def ask_for_bootloader(wait_s=15.0):
    """Send `dfu` to the running console and wait for the UF2 drive. None if it never appears."""
    fd = open_console()
    if fd is not None:
        try:
            drain(fd, 0.2)
            os.write(fd, b"\ndfu\n")
            drain(fd, 0.5)
        except OSError:
            pass  # the board resetting under us is the point
        finally:
            try:
                os.close(fd)
            except OSError:
                pass
    deadline = time.time() + wait_s
    while time.time() < deadline:
        drive = uf2_drive()
        if drive:
            time.sleep(1.0)  # let it finish mounting
            return drive
        time.sleep(0.2)
    return None


def upload_uf2(env, drive):
    """Copy the build onto the bootloader's drive. No serial link involved, so nrfutil's timeouts cannot bite."""
    hexfile = os.path.join(BUILD_ROOT, env, "firmware.hex")
    uf2 = os.path.join(BUILD_ROOT, env, "firmware.uf2")
    if run([sys.executable, UF2CONV, "-f", UF2_FAMILY, "-c", "-o", uf2, hexfile]) != 0:
        return 1
    print(f"  copying {os.path.basename(uf2)} to {drive}...")
    try:
        # copyfile, not copy: the drive drops away the moment the last block lands (the bootloader resets into
        # the new build), and copying metadata after that fails with "Device not configured" though the
        # firmware is already written.
        import shutil
        shutil.copyfile(uf2, os.path.join(drive, "firmware.uf2"))
    except OSError as e:
        if os.path.exists(os.path.join(drive, "INFO_UF2.TXT")):
            print(f"  copy failed: {e}")
            return 1
    deadline = time.time() + 15
    while uf2_drive() and time.time() < deadline:
        time.sleep(0.2)
    return 0


def upload(pio, env, port):
    # 2026-12-14: the 1200-baud touch PlatformIO uses reset BC-EYE straight back into the application, so the
    # serial upload timed out and still printed SUCCESS. The route that works: ask the running console for the
    # bootloader (`dfu`), or find it already up (a double tap of J18 pin 5 to pin 6), then copy a UF2 onto its
    # drive. The touch upload stays as the last resort. docs/flashing.md.
    drive = uf2_drive()
    if drive is None:
        print("\n  asking the board for its bootloader (`dfu`)...")
        drive = ask_for_bootloader()
    if drive is not None:
        print(f"  bootloader drive: {drive}")
        return upload_uf2(env, drive)
    print("\n  no bootloader drive appeared - falling back to PlatformIO's serial upload.")
    print("  If that times out too: tap J18 pin 5 to pin 6 twice quickly, then run this again.")
    print(f"\n  uploading {env} to {port}...\n")
    return run([pio, "run", "-e", env, "-t", "upload", "--upload-port", port])


# ------------------------------------------------------------------ reporting

def show_board(label, info):
    if info is None:
        print(f"  {label}: no USB console (a worn build, or nothing plugged in)")
        return
    print(f"  {label}: built {info['built'] or 'unknown'}")
    if info["cal"]:
        src = "saved set from flash" if info["cal_from_flash"] else "compiled defaults"
        keys = ("blink_k", "eyes_quiet_uv", "frontal_primary")
        bits = ", ".join(f"{k}={info['cal'][k]:g}" for k in keys if k in info["cal"])
        print(f"           calibration: {src}" + (f" ({bits})" if bits else ""))


def pick_environment():
    print("\n  what to program\n")
    for i, env in enumerate(ENVIRONMENTS, 1):
        print(f"    {i}. {env['title']:14s} ({env['name']})")
        print(f"       {env['note']}")
        if env.get("danger"):
            print(f"       ONE WAY: {env['danger']}" if not env["usb"]
                  else f"       CARE:    {env['danger']}")
        print()
    print("    q. cancel\n")
    while True:
        try:
            answer = input("  choose [1]: ").strip().lower()
        except EOFError:
            return None
        if answer in ("q", "quit", "n", "no"):
            return None
        if not answer:
            return ENVIRONMENTS[0]
        if answer.isdigit() and 1 <= int(answer) <= len(ENVIRONMENTS):
            return ENVIRONMENTS[int(answer) - 1]
        for env in ENVIRONMENTS:
            if answer == env["name"]:
                return env
        print("  not one of the options.")


def confirm_one_way(env, assume_yes):
    """A one-way door needs a typed confirmation, --yes or not.

    --yes exists so a rebuild of the bench build can be one click. It deliberately does
    NOT cover a build that locks the board out of USB: the cost of that being wrong is a
    jumper and a disassembly, and nobody passing a convenience flag is asking for it.
    """
    print(f"\n  {'=' * 66}")
    print(f"  {env['title']} ({env['name']})")
    print(f"\n  {env['danger']}")
    print(f"  {'=' * 66}")
    if not env["usb"]:
        print("\n  Type the environment name to confirm, anything else to cancel.")
        try:
            return input(f"  > ").strip() == env["name"]
        except EOFError:
            return False
    if assume_yes:
        return True
    try:
        return input("\n  Go ahead? [y/N] ").strip().lower().startswith("y")
    except EOFError:
        return False


# ------------------------------------------------------------------ main

def main():
    # Unknown options are a hard error. Ignoring them meant `--verfiy` or `--buildonly`
    # silently became the default run, which is an upload - a typo turning a read into a
    # write is not a tolerable failure mode for a tool that programs hardware.
    KNOWN = {"--yes", "--verify", "--build-only", "--env", "--json"}
    argv = sys.argv[1:]
    for arg in argv:
        if arg.startswith("--") and arg.split("=", 1)[0] not in KNOWN:
            sys.exit(f"\n  Unknown option '{arg}'.\n  Known: "
                     + ", ".join(sorted(KNOWN)) + "\n")
    flags = {a for a in argv if a.startswith("--") and "=" not in a}
    assume_yes = "--yes" in flags
    env_name = None
    for index, arg in enumerate(argv):
        if arg.startswith("--env="):
            env_name = arg.split("=", 1)[1]
        elif arg == "--env":
            if index + 1 >= len(argv) or argv[index + 1].startswith("--"):
                sys.exit("\n  --env needs an environment name. Known: "
                         + ", ".join(e["name"] for e in ENVIRONMENTS) + "\n")
            env_name = argv[index + 1]

    if "--json" in flags and "--verify" not in flags:
        sys.exit("\n  --json only applies to --verify.\n")

    # In --json mode stdout carries ONE object and nothing else, so the caller can parse
    # it without stripping a banner off the front.
    if "--json" not in flags:
        print("\n  BC-EYE flash")
        print("  " + "-" * 66)

    if "--verify" in flags:
        info = read_board(wait_s=10.0, port_wait_s=0.0)
        if "--json" in flags:
            # One machine-readable surface, for the GUI. Deliberately the same read the
            # human path uses, so the window cannot show something the terminal would
            # disagree with.
            import json
            print(json.dumps({
                "connected": info is not None,
                "bootloader": bool(info and info.get("bootloader")),
                "built": info["built"] if info else None,
                "cal_from_flash": bool(info and info["cal_from_flash"]),
                "cal": info["cal"] if info else {},
                "ports": ports(),
                "environments": [
                    {"name": e["name"], "title": e["title"], "usb": e["usb"],
                     "note": e["note"], "danger": e.get("danger")}
                    for e in ENVIRONMENTS
                ],
            }))
            return
        if info is None:
            print("\n  No USB console. Either nothing is plugged in, or the board is")
            print("  running a build with USB off (bc_eye_worn).\n")
            sys.exit(1)
        show_board("on the board", info)
        if not info["built"]:
            # A port with nothing behind it is not a pass. Saying nothing here was the
            # worst of the bugs this tool had: the one command whose entire job is to
            # give a verdict gave none, and exited 0.
            if info.get("bootloader"):
                print("\n  That is the UF2 BOOTLOADER, not an application. No firmware is")
                print("  running. Flash it, or remove the J18 recovery jumper and replug.\n")
            else:
                print("\n  A port is there but nothing answered `ver`. Either it is still")
                print("  booting, or it is running a build without the console compiled in.\n")
            sys.exit(1)
        print()
        return

    pio = find_pio()
    if pio is None:
        sys.exit("\n  PlatformIO not found. Looked in:\n    "
                 + "\n    ".join(PIO_CANDIDATES) + "\n")

    env = None
    if env_name:
        for candidate in ENVIRONMENTS:
            if candidate["name"] == env_name:
                env = candidate
        if env is None:
            sys.exit(f"\n  Unknown environment '{env_name}'. Known: "
                     + ", ".join(e["name"] for e in ENVIRONMENTS) + "\n")
    elif "--build-only" in flags:
        env = ENVIRONMENTS[0]
    else:
        env = pick_environment()
        if env is None:
            print("\n  Cancelled. Nothing was built and nothing was flashed.\n")
            return

    if "--build-only" in flags:
        code = build(pio, env["name"])
        sys.exit(code)

    # What is on there now, read BEFORE the build so the build's own timestamp cannot be
    # confused with the running one.
    print("\n  1/4  what is on the board now")
    before = read_board()
    show_board("now", before)
    if before is None and not ports() and uf2_drive() is None:
        print("\n  Nothing on USB. Plug BC-EYE in with the data cable.")
        print("  If it is plugged in and running a worn build, it has no port: fit the")
        print("  jumper from J18 pin 10 to pin 6 with USB OUT, then plug USB in.\n")
        sys.exit(1)

    if env.get("danger") and not confirm_one_way(env, assume_yes):
        print("\n  Cancelled. Nothing was built and nothing was flashed.\n")
        # Exit 2, not 0. A flash was asked for and did not happen, so a caller that only
        # looks at the exit code must not read this as success - BC-EYE.app did exactly
        # that and reported "finished" in green. The explicit menu quit above stays 0,
        # because there nothing was ever requested.
        sys.exit(2)

    print(f"\n  2/4  build")
    if build(pio, env["name"]) != 0:
        sys.exit("\n  Build failed. Nothing was uploaded; the board is untouched.\n")

    print(f"\n  3/4  upload")
    found = ports()
    if not found and uf2_drive() is None:
        sys.exit("\n  The port went away before the upload. Replug and try again.\n")
    if upload(pio, env["name"], found[0] if found else None) != 0:
        print("\n  Upload failed. The board is most likely still running what it had,")
        print("  but if it is sitting in the bootloader its port will be back in a")
        print("  moment - run this again rather than power-cycling mid-write.\n")
        sys.exit(1)

    print(f"\n  4/4  verify")
    if not env["usb"]:
        print("  This build has USB off, so there is nothing to read back.")
        print("  The upload itself reported success, which is all the evidence there is.")
        print("\n  To flash it again: jumper J18 pin 10 to pin 6 with USB OUT, plug USB")
        print("  in, then run this.\n")
        return

    after = read_board(settle=3.0, wait_s=25.0)
    if after is None:
        print("  The board did not come back on USB within the timeout.")
        print("  Unplug and replug it, then run with --verify.\n")
        sys.exit(1)
    show_board("now", after)

    if not after["built"]:
        if after.get("bootloader"):
            print("\n  FAILED: the board came back as the UF2 BOOTLOADER, not as the")
            print("  firmware. Nothing is running. If the J18 recovery jumper is still")
            print("  fitted, take it off and replug, then run with --verify.")
        else:
            print("\n  COULD NOT CONFIRM: a port is there but nothing answered `ver`")
            print("  within the timeout. The upload reported success, so the firmware is")
            print("  probably fine - run with --verify once it has settled.")
        sys.exit(1)

    # Against the image just built, not against the board's own previous reading. See
    # built_in_artifact() for why that distinction matters.
    expected = built_in_artifact(env["name"])
    if expected and after["built"] == expected:
        print(f"\n  The board is running the image just built ({after['built']}).")
    elif expected:
        print(f"\n  WARNING: the board says it was built {after['built']}, but the image")
        print(f"  just compiled says {expected}. The upload did not take.")
    else:
        # No `ver` string in the artifact: an older firmware, or a build without the
        # console. Fall back to the weaker before/after test and say that it is weaker.
        if before and before["built"] and after["built"] == before["built"]:
            print("\n  The build string did not change, and the compiled image could not")
            print("  be read to compare against - so this run proves nothing either way.")
        else:
            print(f"\n  Firmware is running (built {after['built']}), but the compiled")
            print("  image could not be read to check it is the right one.")

    if after["cal_from_flash"]:
        print("  The saved calibration survived, as it should - the blob lives above the")
        print("  application and an upload does not touch it.")
    elif before and before["cal_from_flash"]:
        # The case that actually matters: it HAD a saved set and now does not. A bumped
        # CAL_VERSION or a changed struct layout does exactly this, by design.
        print("\n  WARNING: this board had a saved calibration before the flash and is")
        print("  now on compiled defaults. The blob was rejected - a changed Calibration")
        print("  layout or a bumped CAL_VERSION does precisely that. Re-run the")
        print("  calibration app.")
    elif after["cal"]:
        print("  Calibration: compiled defaults, same as before the flash.")
    print()


if __name__ == "__main__":
    main()
