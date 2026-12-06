Contact quality budget - code, numpy only (no scipy). Run with
  software/firmware/bc_eye/.venv/bin/python   (NOT with -I: numpy lives in user site-packages)
from inside this directory, in this order:

  baseline.py    reproduce the two definitive effects on the clean recordings
  noisecheck.py  characterise the degraded donor channels
  sweep.py       coarse degradation sweep          -> sweep.json
  refine2.py     fine sweep + mains + abs-rejection-> refine.json
  supp.py        per-measurement band-floor axis   -> supp.json
  subsets.py     per-donor-subset limits           -> subsets.json
  alpha.py       independent alpha re-test (null)
  final_plots.py figures   -> ../contact_budget_*.png
  final_report.py table    -> ../contact_budget_table.csv, ../contact_quality_budget.txt

cblib.py holds the FFT zero-phase filters, the floor metric and the permutation
rank-sum; core.py holds the donor pool, the noise assembler, the two detectors
and the logistic threshold fitter. Nothing here reads or writes any pre-existing
file in capture/ except to READ the raw .csv recordings.
