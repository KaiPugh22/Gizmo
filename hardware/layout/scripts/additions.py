"""The 13 parts added after the floorplans started (USB programming, electrode ESD
clamps, the passives audit). Call place_additions(L) at the end of a floorplan's
place.py, after every other part is placed, so each one snaps to the nearest free spot
beside the pins it serves. C12 is re-snapped too: its net moved from V5 to the VBUS
damping leg, so it now belongs beside R79.

    from additions import place_additions
    place_additions(L)
"""


def _pad_on(L, ref, net):
    for n, pnet, x, y in L.pads(ref):
        if pnet == net:
            return f'{ref}.{n}'
    raise KeyError(f'{ref} has no pad on {net}')


def place_additions(L, report=True):
    done = {}
    missed = []
    def snap(ref, pins, radius=6, **kw):
        if ref not in L.f:
            return
        for r in (radius, radius * 2):
            try:
                done[ref] = L.snap(ref, pins, radius=r, **kw)
                return
            except RuntimeError:
                pass
        missed.append(ref)

    # electrode ESD arrays: right behind the socket's signal row, each beside its four pins
    snap('U25', ['J6.1', 'J6.3', 'J6.5', 'J6.7'], radius=8)
    snap('U26', ['J6.9', 'J6.11', 'J6.13', 'J6.15'], radius=8)
    # USB: ESD array at the connector's data pads, VBUS feed parts at module pad 12
    snap('U24', ['J1.A6', 'J1.A7'], radius=8)
    snap('C115', ['U11.12'], radius=10)
    snap('R76', ['C115.1'] if 'C115' in L.pos else ['U11.12'], radius=6)
    snap('R77', ['C115.1'] if 'C115' in L.pos else ['U11.12'], radius=6)
    # LDO input caps across IN and GND
    snap('C118', ['U4.1', 'U4.2'], radius=5)
    snap('C117', ['U23.1', 'U23.2'], radius=5)
    # dampers: R78 at the switch's output, R79 on VBUS by U21 with C12 beside it
    snap('R78', [_pad_on(L, 'SW1', 'SW1_ON')], radius=8)
    snap('R79', ['U21.1'], radius=8)
    if 'R79' in L.pos:
        snap('C12', ['R79.2'], radius=6)
    # pull resistors
    snap('R80', ['U10.37'], radius=6)
    snap('R81', ['U12.1'], radius=6)
    # DNP bias bypass across the first two limiter resistors
    snap('C116', ['R26.1', 'R68.2'], radius=6)
    if report:
        for r, cost in done.items():
            print(f'  {r:5s} snapped, pin distance sum {cost:.2f} mm at {L.pos[r]}')
        print('  NO ROOM:', missed or 'none')
    return done, missed
