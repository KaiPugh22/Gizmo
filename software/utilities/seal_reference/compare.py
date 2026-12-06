"""Reproduce the 2026-10-24 seal comparison table in MUSE_TEST.md.

    PYTHONPATH=. <python> software/utilities/seal_reference/compare.py

Runs software/utilities/eval_seal.py --offsets for the blink stream as of 2026-10-23 (the copy here,
blinks_2026_10_23.py, loaded in place of crown.processing.blinks) and the current one, each
with the double-blink gap at 0.25-0.9 s and at 0.25-0.6 s.
"""
import dataclasses, importlib.util, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..')
RUN = """
import dataclasses, importlib.util, runpy, sys
if {old!r}:
    spec = importlib.util.spec_from_file_location('crown.processing.blinks', {path!r})
    mod = importlib.util.module_from_spec(spec); sys.modules['crown.processing.blinks'] = mod
    spec.loader.exec_module(mod)
from crown.processing import blinks
cfg = dataclasses.replace(blinks.BlinkConfig(), double_min_gap_s=0.25, double_max_gap_s={gap})
open({cand!r}, 'w').write('import dataclasses\\nfrom crown.processing.blinks import BlinkConfig\\n'
                          'def blink_config():\\n    return dataclasses.replace(BlinkConfig(), '
                          'double_min_gap_s=0.25, double_max_gap_s={gap})\\n')
sys.argv = ['eval_seal.py', {cand!r}, '--offsets']
runpy.run_path({tool!r}, run_name='__main__')
"""
for old in (True, False):
    for gap in (0.9, 0.6):
        print(f"=== {'2026-10-23' if old else 'current'} blink stream, gap 0.25-{gap} s", flush=True)
        cand = os.path.join(HERE, f'_candidate_gap_{gap}.py')
        code = RUN.format(old=old, path=os.path.join(HERE, 'blinks_2026_10_23.py'), gap=gap, cand=cand,
                          tool=os.path.join(ROOT, 'tools', 'eval_seal.py'))
        out = subprocess.run([sys.executable, '-c', code], cwd=ROOT, capture_output=True, text=True,
                             env={**os.environ, 'PYTHONPATH': ROOT})
        print('\n'.join(out.stdout.splitlines()[:7]) or out.stderr[-2000:])
        os.remove(cand) if os.path.exists(cand) else None
