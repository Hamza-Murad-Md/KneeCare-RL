"""Annual revision probability h(age band) calibrated to published lifetime revision risks (Session 2).

Bayliss et al., Lancet 2017 (doi:10.1016/S0140-6736(17)30059-4) report the lifetime risk of revision
(LTRR) after primary TKR by age at surgery, with all-cause mortality as a competing risk:
  ~5% for surgery at 70 or over ("about 5%"), ~15% at 60, and for 50-54 years 35.0% in men and about
  15 percentage points lower in women. Targets used (sex-combined, flagged approximations):
  LTRR(70) = 0.05, LTRR(60) = 0.15, LTRR(52) = 0.275 (midpoint of men 0.35 and women ~0.20).
We find constant annual probabilities h for current age < 60, 60-69 and >= 70 that reproduce these
LTRRs with the US 2021 life table (data_lit/us_lifetable_2021_total_qx.csv), multiple decrements,
yearly steps, follow-up to age 100 (Bayliss followed to 100).

Usage: .venv\\Scripts\\python.exe code\\calibrate_revision.py
"""
import json
import os

import numpy as np
from scipy.optimize import brentq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
q = {}
for line in open(os.path.join(ROOT, "data_lit", "us_lifetable_2021_total_qx.csv")):
    if line[0].isdigit():
        a, v = line.strip().split(",")
        q[int(a)] = float(v)


def ltrr(age0, h_of_age):
    """P(revision before death or age 100) for surgery at age0; revision only once."""
    alive_unrev, total = 1.0, 0.0
    for a in range(age0, 100):
        h = h_of_age(a)
        total += alive_unrev * (1 - q[a]) * h     # survive the year, then revision
        alive_unrev *= (1 - q[a]) * (1 - h)
    return total


def band_fn(h1, h2, h3):
    return lambda a: h1 if a < 60 else (h2 if a < 70 else h3)


targets = {"70": 0.05, "60": 0.15, "52": 0.275}
h3 = brentq(lambda h: ltrr(70, band_fn(0, 0, h)) - targets["70"], 1e-6, 0.2)
h2 = brentq(lambda h: ltrr(60, band_fn(0, h, h3)) - targets["60"], 1e-6, 0.2)
h1 = brentq(lambda h: ltrr(52, band_fn(h, h2, h3)) - targets["52"], 1e-6, 0.2)
f = band_fn(h1, h2, h3)
check = {str(a): round(ltrr(a, f), 4) for a in (52, 55, 60, 65, 70, 75, 80)}
res = {"h_lt60": h1, "h_60_69": h2, "h_ge70": h3, "targets": targets, "ltrr_check": check,
       "ten_year_revision_from_70": round(1 - np.prod([1 - f(a) for a in range(70, 80)]), 4)}
json.dump(res, open(os.path.join(ROOT, "data_lit", "revision_hazard.json"), "w"), indent=2)
print(json.dumps(res, indent=1))
