"""Utility u(b) of a year in WOMAC pain band b (Session 2).

Two published WOMAC -> EQ-5D-3L mapping functions are applied to the OAI TRAIN baseline (V00) knees
and averaged within each pain band. Only the band means, SDs and counts are written.

  Base:        Barton et al. 2008, Model E (UK tariff), doi:10.1186/1477-7525-6-51, Appendix 1:
               EQ5D = -0.3474012785 - 0.0005977709*T - 0.0001081560*T^2 + 0.0326027536*age
                      - 0.0002352456*age^2 + 0.0475889687*female,   T = WOMAC total 0-96
  Sensitivity: Xie et al. 2010 OLS (Japanese tariff), doi:10.1111/j.1524-4733.2010.00770.x, as
               reported by Kiadaliri & Englund 2016, doi:10.1186/s12955-016-0547-y:
               EQ5D = 0.83414 - 0.00166*pain - 0.00092*stiffness - 0.00330*function

Usage: .venv\\Scripts\\python.exe code\\utility_by_band.py
Output: data_agg/utility_by_band.csv
"""
import csv
import os

import numpy as np
import pandas as pd
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cfg = yaml.safe_load(open(os.path.join(ROOT, "configs", "calibration.yaml")))


def num(s):
    s = (s or "").strip()
    if not s or s.startswith("."):
        return None
    try:
        return float(s.split(":")[0])
    except ValueError:
        return None


def band(w):
    return 0 if w <= 0 else (1 if w < 5 else (2 if w < 10 else 3))


split = pd.read_csv(os.path.join(cfg["commons"], "splits", "participant_split.csv"), dtype=str)
train = set(split.loc[split.partition == cfg["partition"], "participant_id"])
part = pd.read_parquet(os.path.join(cfg["commons"], "labels", "participants.parquet"),
                       columns=["participant_id", "sex_female", "age_v00"])
part = part[part.participant_id.isin(train)]
female = dict(zip(part.participant_id, part.sex_female))
age = dict(zip(part.participant_id, part.age_v00))
kn = pd.read_parquet(os.path.join(cfg["commons"], "labels", "knee_labels.parquet"),
                     columns=["participant_id", "side", "tkr_prebaseline"])
pre = set(zip(kn.participant_id[kn.tkr_prebaseline == 1], kn.side[kn.tkr_prebaseline == 1]))

rows = {b: {"barton": [], "xie": []} for b in range(4)}
with open(os.path.join(cfg["ascii_dir"], "AllClinical00.txt"), encoding="latin-1") as f:
    rd = csv.reader(f, delimiter="|")
    h = [x.upper() for x in next(rd)]
    ix = {c: h.index(c) for c in ["ID"] + [f"V00WOM{p}{s}" for p in ("KP", "STF", "ADL", "TS")
                                           for s in "RL"]}
    for r in rd:
        pid = r[ix["ID"]].strip()
        if pid not in train or pd.isna(female.get(pid)):
            continue
        for s in "RL":
            if (pid, s) in pre:
                continue
            p, st, fn, t = (num(r[ix[f"V00WOM{k}{s}"]]) for k in ("KP", "STF", "ADL", "TS"))
            if None in (p, st, fn, t):
                continue
            a, fe = float(age[pid]), float(female[pid])
            rows[band(p)]["barton"].append(-0.3474012785 - 0.0005977709 * t - 0.0001081560 * t * t
                                           + 0.0326027536 * a - 0.0002352456 * a * a
                                           + 0.0475889687 * fe)
            rows[band(p)]["xie"].append(0.83414 - 0.00166 * p - 0.00092 * st - 0.00330 * fn)

with open(os.path.join(ROOT, "data_agg", "utility_by_band.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["band", "n", "barton_mean", "barton_sd", "xie_mean", "xie_sd"])
    for b in range(4):
        x, y = np.array(rows[b]["barton"]), np.array(rows[b]["xie"])
        w.writerow([b, len(x), f"{x.mean():.4f}", f"{x.std(ddof=1):.4f}",
                    f"{y.mean():.4f}", f"{y.std(ddof=1):.4f}"])
        print(b, len(x), round(x.mean(), 4), round(y.mean(), 4))
