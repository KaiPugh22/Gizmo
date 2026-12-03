"""BC-EYE placement, topology C: USB-C on the top edge beside the MCU, power running down
the middle-right, PWM in the right column, electrodes on the left.
Local coordinates: (0,0) is the outline's top-left corner, y down, 45 x 45.
Run: KiCad python place.py [out.kicad_pcb]     (default out: c/k/board.kicad_pcb)

Floorplan
  left    J6 (GND row on the edge, signals inward, per netlist 13:51), input network, U10
  top     H1, GPIO test pads + power LED D1 by the USB inlet, J1, antenna sliver, U11 in the corner
  middle  DVDD LDO U5 and the ADS pull-downs between U10 and J5; J5 runs down to the bottom edge
  neck    D22 -> F1 -> U21 -> C13/C105/C14 -> J22 (VBUS power path, GND_MAIN under it)
  right   U12 under U11, U22 (rot 90) under U12, J22 under U22, H2
  bottom  J18 + IMU (left), SW1 (slider out of the bottom edge), J5, status LEDs, J24
Ground split (In1): GND_MAIN = J1's rear row + the neck + everything right of x 27.2 below
y 15.3; GND_EEG = the rest, reaching U11 through a corridor under the USB-C body.
NT1 sits where the two meet, beside J1.A1. See prep.py for the polygon.
klib.Layout is lib.Layout with a numpy snap (same cost and legality rules)."""
import sys
BC = '/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/dd442bbe-c033-4546-9ae5-6013be786a78/scratchpad/bc'
sys.path.insert(0, BC)
sys.path.insert(0, BC + "/c2"); from klib import Layout
BASE = BC + '/c2/base.kicad_pcb'            # private copy of c/base.kicad_pcb (13:52 refresh)
OUT = sys.argv[1] if len(sys.argv) > 1 else BC + '/c2/c2.kicad_pcb'
L = Layout(BASE)
def S(r, pins, avoid=(), **k):
    """snap, with extra no-go rectangles for this part only (keeps ground domains apart)"""
    n = len(L.zones); L.zones.extend(avoid)
    try: print('%-5s %5.2f' % (r, L.snap(r, pins, **k)))
    except Exception as e: print('FAIL', r, e)
    del L.zones[n:]
# ground domains for snapping: GND_MAIN parts stay out of these, GND_EEG parts out of MAIN
EEG_ZONES = [(0, 27.1, 0, 45), (27.1, 45, 0, 15.46), (0, 31.2, 0, 9.0)]   # (x0, x1, y0, y1)
MAIN_ZONES = [(27.1, 45, 15.46, 45), (27.1, 31.2, 9.7, 45)]

# ---- frame: big parts ---------------------------------------------------------------------
XC, YC = 16.8, 16.5                       # U10, ADS1299
UX, UY = 40.0, 5.3                        # U11: pad 68 must stay 0.5 mm inside the R3 corner arc
JX = 25.0                                 # J1 USB-C, rot 180 opens up, shell flush with the top edge
L.put('U11', UX, UY, 180)
L.keepout(UX - 9, 0, UX - 4.2, UY)        # the part of the antenna keep-out still on the board
L.put('J1', JX, 3.65, 180)
L.put('U10', XC, YC, 0)
L.put('J6', 4.53, 7.28, 0)                # GND row (even) on the edge, signals inward, pin 1 BIAS at top
L.put('U12', 39.9, 12.525, 0)      # DNP flash right under the module's QSPI pads
L.edge('U22', 90, right=0.25, top=15.46)  # PCA9685: I2C/OE/VDD face U11, servo pins face J22
L.put('J22', 40.46, 25.01, 0)              # wing plugs on pins 1-6, eye group on pins 7-12; even pins on the outer row at the right edge
L.put('J5', 25.31, 25.22, 0)                # e-ink header, pin 1 (3V3) at the top
L.put('SW1', 30.9, 42.7, 0)               # 3-pin, slider out of the bottom edge, beside the power parts
L.put('J18', 12.16, 40.46, 270)            # SWD / I2C / GPIO header, bottom-left
L.put('NT1', 32.9, 8.3, 180)              # pad 2 GND_MAIN by J1.A1, pad 1 GND_EEG by the module
L.keepout(29.9, 7.3, 35.9, 9.3)           # NT1 pads (no courtyard of its own)

# ---- ADS1299 input network: one row per channel, IN7 top to IN1 bottom ---------------------
RX, CX = 7.5, 8.6
for i, (n, p, c) in enumerate((('R23', 'R22', 'C95'), ('R46', 'R21', 'C94'), ('R45', 'R20', 'C93'),
                               ('R44', 'R19', 'C92'), ('R43', 'R18', 'C91'), ('R42', 'R17', 'C90'),
                               ('R41', 'R16', 'C89'))):
    y = YC - 4.0 + 1.5 * i
    L.put(n, RX, y - 0.375, 0); L.put(p, RX, y + 0.375, 0); L.put(c, CX, y, 90)

# ---- ADS1299 top: one cap per three pins on the pin pitch (review AFE-2 / AFE-5) -----------
Y1, Y2 = YC - 7.15, YC - 8.30
for r, dx, a in (('C42', -3.0, 0), ('C28', -1.5, 0), ('C29', 0, 180), ('C30', 1.5, 0), ('C112', 3.0, 180), ('R75', 4.5, 180)):
    L.put(r, XC + dx, Y1, a)
L.put('C22', XC - 2.13, Y2, 0); L.put('C23', XC - 0.22, Y2, 180); L.put('C24', XC + 1.70, Y2, 0)
L.put('C113', XC + 1.07, YC - 9.21, 0); L.put('C18', XC + 1.23, YC - 10.20, 0)
L.put('R25', XC - 3.85, YC - 7.94, 0)
for r, x in (('R69', 8.2), ('R68', 9.75), ('R26', 11.3)):      # bias chain toward J6.1
    L.put(r, x, 9.0, 180)

# ---- ADS1299 bottom ------------------------------------------------------------------------
YB = YC + 7.12
L.put('C31', XC - 2.95, YB, 0)            # pins 19/20
L.put('C32', XC - 1.45, YB, 0)            # pins 22/23
L.put('C20', XC + 0.0, YB, 0)             # VREFP/VREFN 24/25, straight below
L.put('C19', XC + 1.105, YB + 0.35, 270)  # VCAP4 26
L.put('C17', XC + 2.75, YB + 0.35, 270)   # VCAP2 30; VCAP1 28 escapes between C19 and C17
L.put('C33', XC + 4.10, YB, 180)          # pin 32
YR2 = YB + 0.865
L.put('C25', XC - 4.12, YR2, 0); L.put('C26', XC - 2.22, YR2, 0)
L.put('C21', XC - 0.28, YB + 2.105, 270)  # 22 uF VREF, pad 1 2.6 mm from pin 24
L.put('C27', XC + 4.50, YR2, 180)
L.put('C16', XC + 3.24, YC + 10.15, 0)    # VCAP1 tantalum, + pad under pin 28

# ---- J1 strip, NE slot and the neck ---------------------------------------------------------
L.put('R56', 22.78, 9.32, 180)            # CC2 pad straight above pad 1
L.keepout(23.55, 8.95, 26.55, 9.7)        # room for two USB D+/D- ESD or series parts at J1
L.put('R53', 27.3, 9.32, 0)               # CC1
L.put('U5', 25.58, 11.43, 180)            # DVDD LDO: OUT 2 mm from pin 48
L.put('D22', 29.43, 13.5, 90)             # TVS: A north by J1.A1/NT1.2, K south by F1.1
L.put('F1', 29.075, 20.45, 270)

# ---- column between U10 and J5: x 23.5-25 left open for the ADS digital fan-out vias ------
L.put('C6', 25.985, 13.655, 0)            # DVDD 10 uF between U5.OUT and pin 48
for i, r in enumerate(('R73', 'R72', 'R71', 'R70')):
    L.put(r, 25.75, 14.52 + 0.75 * i, 0)
for i, r in enumerate(('R12', 'R13', 'R14')):
    L.put(r, 25.75, 19.68 + 0.75 * i, 0)
L.put('C114', 26.0, 22.9, 0)              # J5 bulk, 2.4 mm from J5.1
# GPIO test pads in the free band above the ADS, clear of the analog area

# ---- MCU pocket ------------------------------------------------------------------------------
L.put('C50', 35.35, 6.3, 270); L.put('C52', 34.485, 6.27, 270); L.put('C51', 33.62, 6.3, 270)
L.put('U4', 32.98, 11.38, 270)            # OUT bottom-right, toward C5 and the module
L.put('C5', 33.65, 13.83, 0); L.put('R7', 32.15, 13.83, 180); L.put('R10', 32.15, 14.59, 0); L.put('C10', 33.65, 14.59, 0)

# ---- U21, bulk, 3V3_MAIN ----------------------------------------------------------------------
L.put('U21', 33.53, 24.95, 0)             # VIN and VOUT on the top row, flow west to east
L.put('C13', 36.63, 24.95, 270); L.put('C105', 36.63, 28.41, 270); L.put('C14', 33.5, 28.45, 180)
L.put('C97', 34.12, 16.31, 90)            # on U22.28
L.put('U23', 32.775, 19.125, 90)
S('C110', ['U23.5'], avoid=EEG_ZONES); S('C109', ['U21.1', 'U21.2'], avoid=EEG_ZONES); S('C107', ['F1.2'], avoid=EEG_ZONES)
L.put('C108', 34.35, 27.05, 0); L.put('R11', 32.6, 27.05, 180)

# ---- stones header, level shifter, status LEDs -----------------------------------------------
L.put('J24', 36.85, 32.6, 0)
S('R15', ['J24.1'], avoid=EEG_ZONES); S('U13', ['R15.1'], radius=8, avoid=EEG_ZONES)
for r in ('C63', 'C64', 'C65'):
    S(r, ['J24.2', 'J24.3'], avoid=EEG_ZONES)
S('C66', ['U13.1'], radius=5, avoid=EEG_ZONES)
for i, d in enumerate(('D18', 'D19', 'D20')):
    L.put(d, 28.6 + 1.8 * i, 38.4, 90)
S('R48', ['D18.2'], avoid=EEG_ZONES); S('R49', ['D19.2'], avoid=EEG_ZONES); S('R50', ['D20.2'], avoid=EEG_ZONES)
S('R40', ['U22.23'], radius=10, avoid=EEG_ZONES)
S('R59', ['U23.1'], radius=10, avoid=EEG_ZONES)

# ---- LM27762, above SW1 ----------------------------------------------------------------------
L.put('U6', 19.2, 31.4, 90)
for r, p in (('C9', ['U6.9', 'U6.10']), ('C111', ['U6.3', 'U6.4']), ('C8', ['U6.6']), ('C15', ['U6.5']),
             ('C7', ['U6.11']), ('R61', ['U6.2']), ('R65', ['U6.7']),
             ('R74', ['U6.1']), ('R62', ['R61.2']), ('R63', ['R62.2']), ('R60', ['R61.1']),
             ('R66', ['U6.7']), ('R64', ['R65.1'])):
    S(r, p)

# ---- IMU by the expansion header -------------------------------------------------------------
L.put('U16', 10.0, 35.5, 0)
for r, p in (('C87', ['U16.5']), ('C88', ['U16.8']), ('R37', ['J18.7']), ('R38', ['J18.8'])):
    S(r, p)

# ---- power LED on the top edge, beside the USB inlet -----------------------------------------
L.put('D1', 17.0, 1.3, 0)
S('R6', ['D1.2'])

# ---- parts added after this floorplan: USB, ESD clamps, audited passives ---------------------
from additions import place_additions
L.zones = [z for z in L.zones if tuple(z) != (23.55, 26.55, 8.95, 9.7)]    # the USB slot, now filled
L.keepout(UX - 9, 0, 45, UY)               # the whole antenna zone on the board, not just the sliver
done, missed = place_additions(L)
ov, left = L.report(); print('left', left)
L.save(OUT)
