"""Load the MDP parameters (MDP_SPEC.md section 6) from data_agg/, data_lit/ and configs/.

Everything the simulator needs is returned in one plain dict of numpy arrays, so that a sensitivity
run only has to change entries of this dict (see `with_overrides`).
"""
from __future__ import annotations

import copy
import csv
import json
import os

import numpy as np
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
AGE_MIN, AGE_MAX = 45, 95          # ages 45..94 are live states; reaching 95 ends the episode
N_AGE = AGE_MAX - AGE_MIN          # 50


def _counts(path, ncol):
    rows = list(csv.DictReader(open(path)))
    return np.array([[float(r[f"to_{j}"]) for j in range(ncol)] for r in rows])


def _rownorm(c):
    return c / c.sum(axis=-1, keepdims=True)


def load_params(base=os.path.join(ROOT, "configs", "params_base.yaml"), overrides=None):
    cfg = yaml.safe_load(open(base))
    agg = os.path.join(ROOT, "data_agg")
    p = {"cfg": cfg, "gamma": float(cfg["gamma"]), "tkr_min_kl": int(cfg.get("tkr_min_kl", 2))}

    # (a) KL transitions, monotone version by default (D-010)
    Kc = _counts(os.path.join(agg, "kl_yearly_counts.csv"), 5)
    if cfg.get("kl_monotone", True):
        Kc = np.triu(Kc) + np.diag(np.tril(Kc, -1).sum(1))
    p["K"] = _rownorm(Kc)
    # (b) pain transitions by KL
    p["PI"] = np.stack([_rownorm(_counts(os.path.join(agg, f"pain_yearly_kl{k}_counts.csv"), 4))
                        for k in range(5)])
    # (c) first post-operative band; row 0 (n = 13) pooled with row 1 (D-011)
    Phic = _counts(os.path.join(agg, "pain_postop_first_counts.csv"), 4)
    if cfg.get("phi_pool_small_rows", True):
        Phic[0] = Phic[1] = Phic[0] + Phic[1]
    p["PHI"] = _rownorm(Phic)
    # (d) post-operative yearly transitions
    p["PSI"] = _rownorm(_counts(os.path.join(agg, "pain_postop_yearly_counts.csv"), 4))
    # (e) observed yearly TKR probability (baseline policy only)
    obs = np.zeros((5, 4))
    for r in csv.DictReader(open(os.path.join(agg, "tkr_observed_by_kl_band.csv"))):
        obs[int(r["kl"]), int(r["band"])] = float(r["p_tkr_per_year"])
    p["p_tkr_obs"] = obs

    # literature parameters
    p["u"] = np.array(cfg["utility"]["values"], float)
    p["d_tkr"] = float(cfg["delta_tkr"]["value"])
    p["d_rev"] = float(cfg["delta_rev"]["value"])
    p["mu_op"] = float(cfg["mu_op"]["value"])
    rv = cfg["revision_annual"]
    ages = np.arange(AGE_MIN, AGE_MAX)
    p["h"] = np.where(ages < 60, rv["lt60"], np.where(ages < 70, rv["a60_69"], rv["ge70"])).astype(float)
    q = {}
    for line in open(os.path.join(ROOT, cfg["mortality"]["file"])):
        if line[0].isdigit():
            a, v = line.strip().split(",")
            q[int(a)] = float(v)
    p["q"] = np.minimum(1.0, np.array([q[a] for a in ages]) * float(cfg["mortality"]["multiplier"]))

    # start distribution d0 over (age, KL, band): 5-year bands, age uniform within band
    d0 = np.zeros((N_AGE, 5, 4))
    for r in csv.DictReader(open(os.path.join(agg, "start_dist_tabular.csv"))):
        lo, hi = int(r["age_band_lo"]), int(r["age_band_hi"])
        for a in range(lo, hi + 1):
            d0[a - AGE_MIN, int(r["kl"]), int(r["band"])] += float(r["count"]) / (hi - lo + 1)
    p["d0_native"] = d0 / d0.sum()

    # continuous version
    p["reg"] = json.load(open(os.path.join(agg, "regression_continuous.json")))
    p["mvn"] = json.load(open(os.path.join(agg, "start_mvn_by_kl.json")))
    p["kl0_freq"] = d0.sum(axis=(0, 2)) / d0.sum()

    if overrides:
        p = with_overrides(p, overrides)
    return p


def with_overrides(p, ov):
    """Return a copy with entries replaced; supports multipliers 'h_mult', 'q_mult', 'u_gap_scale'."""
    p = copy.deepcopy(p)
    for k, v in ov.items():
        if k == "h_mult":
            p["h"] = np.minimum(1.0, p["h"] * v)
        elif k == "q_mult":
            p["q"] = np.minimum(1.0, p["q"] * v)
        elif k == "u_gap_scale":
            p["u"] = p["u"][0] - v * (p["u"][0] - p["u"])
        elif k == "K_raw":
            Kc = _counts(os.path.join(ROOT, "data_agg", "kl_yearly_counts.csv"), 5)
            p["K"] = _rownorm(Kc)
        else:
            p[k] = np.array(v, float) if isinstance(v, (list, tuple)) else v
    return p
