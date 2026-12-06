"""A whole synthetic reading, on a fake clock: it must pass the baseline and seal by double blink.

`crown session --source synthetic` is the no-hardware quick start. With SEAL_EVENTS =
{"double_blink"} it could only time out until the synthetic source made double blinks, and
when it made them from the start, half the seeds failed the baseline instead.

Run: PYTHONPATH=. python software/tests/test_synthetic_session.py
"""

from __future__ import annotations

import contextlib
import io
import time

from crown.config import load_config
from crown.runner import build_runner
from crown.session import Session
from crown.sources.synthetic import SyntheticSource


def run_session(seed: int) -> str:
    """'sealed by <how>' or 'stopped: <why>', with time.time/time.sleep on a fake clock."""
    clock = [1.8e9 + 1000.0 * seed]
    real_time, real_sleep = time.time, time.sleep
    time.time = lambda: clock[0]
    time.sleep = lambda s: clock.__setitem__(0, clock[0] + max(s, 0.0) + 0.004)
    try:
        cfg = load_config(None)  # config.yaml, as the CLI uses
        cfg.source.synthetic.seed = seed
        runner = build_runner(cfg, SyntheticSource(cfg.source.synthetic), osc=False)
        with runner, contextlib.redirect_stdout(io.StringIO()):
            return f"sealed by {Session(runner, cfg).run().sealed_by}"
    except Exception as err:  # the session raises when the baseline cannot be captured
        return f"stopped: {str(err).splitlines()[0]}"
    finally:
        time.time, time.sleep = real_time, real_sleep


def test_synthetic_sessions_pass_the_baseline_and_seal_by_double_blink():
    # Deterministic on the fake clock. With the doubles starting at 10-16 s, 4 of these 12
    # stopped at the baseline; with none, most timed out.
    outcomes = [run_session(seed) for seed in range(12)]
    sealed = sum(o == "sealed by double_blink" for o in outcomes)
    stopped = sum(o.startswith("stopped") for o in outcomes)
    assert stopped == 0 and sealed >= 11, outcomes


if __name__ == "__main__":
    tests = [(k, v) for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print(f"  ok    {name}")
        except AssertionError as err:
            failed += 1
            print(f"  FAIL  {name}: {err}")
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    raise SystemExit(1 if failed else 0)
