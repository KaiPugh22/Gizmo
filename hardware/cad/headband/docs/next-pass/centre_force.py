"""pod_bias contact force and electrode position, from headband.py (main() not run)."""
import importlib.util, sys
import os; src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "headband.py")
sp = importlib.util.spec_from_file_location("hb", src); hb = importlib.util.module_from_spec(sp); sp.loader.exec_module(hb)
spec = dict(hb.ARMS["pod_bias"]); spec["_name"] = "pod_bias"
for m in ("petg", "pla", "petg_dry"):
    print("%-9s %.3f N at 3 mm (printed in %s)" % (m, hb.spring_force(spec, m, printed_in=hb.PRINTED_IN[m]), hb.PRINTED_IN[m]))
print("petg geometry in PLA: %.3f N" % hb.spring_force(spec, "petg", printed_in="pla"))
print("head_position", tuple(round(v, 3) for v in hb.head_position(spec)))
print("CENTRE_FIXED", getattr(hb, "CENTRE_FIXED", None), "CENTRE_PAD_T", getattr(hb, "CENTRE_PAD_T", None))
