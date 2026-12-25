"""Calibrate the OAI-derived parameters of MDP_SPEC.md (Session 1).

Runs only on the PC that holds the OAI release. Reads the TRAIN partition only and writes
AGGREGATE tables (counts and probabilities) to data_agg/. No subject-level row is written.

Tables (MDP_SPEC.md section 6):
  (a) kl_yearly_counts.csv / kl_yearly_P.csv          K, native knees, pairs 6-18 months apart
      kl_4yr_counts.csv                               validation: V00 -> V06 pairs
  (b) pain_yearly_by_kl_counts.csv / _P.csv           Pi_k, native knees
  (c) pain_postop_first_counts.csv / _P.csv           Phi, first visit >= 6 months after total TKR
  (d) pain_postop_yearly_counts.csv / _P.csv          Psi, yearly transitions after TKR
  (e) tkr_observed_by_kl_band.csv                     observed yearly TKR probability
  (f) regression_continuous.json                      pain regressions + residual SD
      start_dist_tabular.csv, start_mvn_by_kl.json    d0 (5-year age bands) and MVN moments
  calibration_summary.json                            counts, validation, small-cell flags

Usage:  .venv\\Scripts\\python.exe code\\calibrate_oai.py --config configs\\calibration.yaml
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from collections import defaultdict
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# ----------------------------------------------------------------------------- helpers
def num(s: str):
    """OAI numeric cell -> float or None. Missing values are SAS codes starting with '.'."""
    s = (s or "").strip()
    if not s or s.startswith("."):
        return None
    try:
        return float(s.split(":")[0])
    except ValueError:
        return None


def band(w: float, cuts) -> int:
    """WOMAC pain 0-20 -> band 0..3. Band 0 only for w == 0 (no pain); cuts = [0, 1, 5, 10]."""
    if w <= 0:
        return 0
    return 1 if w < cuts[2] else (2 if w < cuts[3] else 3)


def rownorm(c: np.ndarray) -> np.ndarray:
    c = np.asarray(c, float)
    s = c.sum(axis=-1, keepdims=True)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(s > 0, c / s, np.nan)


def write_matrix(path, counts, row_labels, col_labels, small):
    """Write counts and row-normalised probabilities, with row n and a small-row flag."""
    P = rownorm(counts)
    with open(path + "_counts.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["from"] + [f"to_{c}" for c in col_labels] + ["n_row", "flag_n_lt_%d" % small])
        for r, lab in enumerate(row_labels):
            n = int(counts[r].sum())
            w.writerow([lab] + [int(x) for x in counts[r]] + [n, int(n < small)])
    with open(path + "_P.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["from"] + [f"to_{c}" for c in col_labels] + ["n_row"])
        for r, lab in enumerate(row_labels):
            w.writerow([lab] + [f"{x:.6f}" for x in P[r]] + [int(counts[r].sum())])
    return P


def ols(X: np.ndarray, y: np.ndarray, names):
    """Ordinary least squares with classical standard errors (aggregate output only)."""
    X = np.column_stack([np.ones(len(y)), X])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    res = y - X @ beta
    dof = len(y) - X.shape[1]
    s2 = float(res @ res / dof)
    se = np.sqrt(np.diag(s2 * np.linalg.inv(X.T @ X)))
    r2 = 1 - float(res @ res) / float(((y - y.mean()) ** 2).sum())
    return {
        "terms": ["intercept"] + list(names),
        "coef": [float(b) for b in beta],
        "se": [float(s) for s in se],
        "resid_sd": float(np.sqrt(s2)),
        "r2": r2,
        "n": int(len(y)),
        "y_frac_zero": float(np.mean(y == 0)),
    }


def logit_fit(X: np.ndarray, y: np.ndarray, names, iters=50):
    """Logistic regression by IRLS (aggregate coefficients only)."""
    X = np.column_stack([np.ones(len(y)), X])
    b = np.zeros(X.shape[1])
    for _ in range(iters):
        eta = np.clip(X @ b, -30, 30)
        mu = 1 / (1 + np.exp(-eta))
        W = mu * (1 - mu) + 1e-9
        step = np.linalg.solve(X.T @ (W[:, None] * X), X.T @ (y - mu))
        b += step
        if np.abs(step).max() < 1e-10:
            break
    return {"terms": ["intercept"] + list(names), "coef": [float(v) for v in b], "n": int(len(y)),
            "mean_y": float(y.mean())}


def hurdle(X: np.ndarray, y: np.ndarray, names):
    """Two-part model: P(y = 0) by logistic regression, y | y > 0 by OLS (D-022)."""
    pos = y > 0
    return {"p_zero": logit_fit(X, (~pos).astype(float), names), "positive": ols(X[pos], y[pos], names)}


# ----------------------------------------------------------------------------- loading
def load(cfg):
    commons = cfg["commons"]
    split = pd.read_csv(os.path.join(commons, "splits", "participant_split.csv"), dtype=str)
    train = set(split.loc[split.partition == cfg["partition"], "participant_id"])
    if not train:
        sys.exit("no train participants found")

    part = pd.read_parquet(os.path.join(commons, "labels", "participants.parquet"))
    part = part[part.participant_id.isin(train)].copy()
    dates = {}
    for _, r in part.iterrows():
        d = {"V00": r.v00_visit_date}
        for i in range(1, 15):
            d[f"V{i:02d}"] = r[f"date_v{i:02d}"]
        dates[r.participant_id] = d
    age0 = dict(zip(part.participant_id, part.age_v00))
    bmi0 = dict(zip(part.participant_id, part.bmi_v00))

    kn = pd.read_parquet(os.path.join(commons, "labels", "knee_labels.parquet"))
    kn = kn[kn.participant_id.isin(train)].copy()

    kl = pd.read_parquet(os.path.join(commons, "labels", "kl_long.parquet"),
                         columns=["participant_id", "side", "knee_id", "visit", "readprj", "kl"])
    kl = kl[kl.participant_id.isin(train) & kl.kl.notna()]

    # WOMAC knee pain per (participant, side, visit) from the raw AllClinical files
    womac = {}
    for v in sorted(set(cfg["womac_chain"])):
        i = int(v[1:])
        fn = f"AllClinical{i:02d}.txt" if i <= 12 else f"ALLCLINICAL{i}.txt"
        with open(os.path.join(cfg["ascii_dir"], fn), encoding="latin-1") as f:
            rd = csv.reader(f, delimiter="|")
            head = [h.upper() for h in next(rd)]
            ci = head.index("ID")
            cr, cl = head.index(f"{v}WOMKPR"), head.index(f"{v}WOMKPL")
            for row in rd:
                pid = row[ci].strip()
                if pid not in train:
                    continue
                for side, c in (("R", cr), ("L", cl)):
                    w = num(row[c])
                    if w is not None and 0 <= w <= 20:
                        womac[(pid, side, v)] = w
    return train, part, dates, age0, bmi0, kn, kl, womac


# ----------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=os.path.join(ROOT, "configs", "calibration.yaml"))
    ap.add_argument("--out", default=os.path.join(ROOT, "data_agg"))
    args = ap.parse_args()
    cfg = yaml.safe_load(open(args.config))
    os.makedirs(args.out, exist_ok=True)
    small, cuts = cfg["small_cell"], cfg["pain_bands"]
    g_lo, g_hi = cfg["yearly_gap_years"]
    log = {"run_utc": datetime.now(timezone.utc).isoformat(), "config": cfg}

    train, part, dates, age0, bmi0, kn, kl, womac = load(cfg)
    log["side_values_kl_long"] = sorted(kl.side.unique().tolist())
    log["visit_values_kl_long"] = sorted(kl.visit.unique().tolist())

    # --- knee eligibility and TKR dates
    knees = {}
    n_pre = n_partial = n_total = 0
    for _, r in kn.iterrows():
        if r.tkr_prebaseline == 1:                      # X2: replaced before baseline -> excluded
            n_pre += 1
            continue
        tdate = r.tkr_date if pd.notna(r.tkr_date) else None
        if tdate is None and pd.notna(r.tkr_days):
            tdate = dates[r.participant_id]["V00"] + pd.Timedelta(days=float(r.tkr_days))
        total = bool(tdate is not None and (r.tkr_total_code == 1 or not cfg["tkr_total_only"]))
        if tdate is not None:
            n_total += int(total)
            n_partial += int(not total)
        knees[(r.participant_id, r.side)] = {"tkr": tdate, "total": total,
                                             "kl": {v: r[f"kl_{v.lower()}"] for v in cfg["kl_visits"]}}
    log["knees"] = {"train_participants": len(train), "eligible_knees": len(knees),
                    "excluded_prebaseline_tkr": n_pre, "postbaseline_total_tkr": n_total,
                    "postbaseline_partial_or_unclassified": n_partial}

    def d_of(pid, v):
        d = dates[pid].get(v)
        return d if pd.notna(d) else None

    def native(k, d):
        t = knees[k]["tkr"]
        return t is None or d < t

    def yrs(d1, d2):
        return (d2 - d1).days / 365.25

    def age_at(pid, d):
        return age0[pid] + yrs(dates[pid]["V00"], d)

    def kl_at(k, d):
        """KL of the latest X-ray visit at or before d (per-visit precedence R5), within the carry window."""
        best = None
        for v in cfg["kl_visits"]:
            dv = d_of(k[0], v)
            g = knees[k]["kl"][v]
            if dv is None or pd.isna(g) or dv > d or yrs(dv, d) > cfg["kl_carry_years"]:
                continue
            if best is None or dv > best[0]:
                best = (dv, int(g))
        return None if best is None else best[1]

    # --- (a) KL transitions with pair precedence R4
    klw = defaultdict(dict)  # (pid, side) -> {(visit, prj): kl}
    for pid, side, v, prj, g in kl[["participant_id", "side", "visit", "readprj", "kl"]].itertuples(index=False):
        if 0 <= g <= 4:
            klw[(pid, side)][(v, int(prj))] = int(g)
    prec = cfg["kl_pair_precedence"]

    def kl_pair(k, v1, v2):
        for p in prec:
            a, b = klw[k].get((v1, p)), klw[k].get((v2, p))
            if a is not None and b is not None:
                return a, b, p
        return None

    K = np.zeros((5, 5), int)
    K4 = np.zeros((5, 5), int)
    prj_used = defaultdict(int)
    kv = cfg["kl_visits"]
    for k in knees:
        if k not in klw:
            continue
        for v1, v2 in zip(kv[:-1], kv[1:]):
            d1, d2 = d_of(k[0], v1), d_of(k[0], v2)
            if d1 is None or d2 is None or not (g_lo <= yrs(d1, d2) <= g_hi) or not native(k, d2):
                continue
            pr = kl_pair(k, v1, v2)
            if pr:
                K[pr[0], pr[1]] += 1
                prj_used[pr[2]] += 1
        d1, d2 = d_of(k[0], "V00"), d_of(k[0], "V06")
        lo4, hi4 = cfg["four_year_gap_years"]
        if d1 is not None and d2 is not None and lo4 <= yrs(d1, d2) <= hi4 and native(k, d2):
            pr = kl_pair(k, "V00", "V06")
            if pr:
                K4[pr[0], pr[1]] += 1
    PK = write_matrix(os.path.join(args.out, "kl_yearly"), K, range(5), range(5), small)
    PK4 = write_matrix(os.path.join(args.out, "kl_4yr"), K4, range(5), range(5), small)
    log["kl_pairs_by_project"] = {str(p): n for p, n in prj_used.items()}

    # --- (b), (d), (e), (f) along the yearly WOMAC chain
    chain = cfg["womac_chain"]
    PI = np.zeros((5, 4, 4), int)
    PSI = np.zeros((4, 4), int)
    ev = np.zeros((5, 4), int)
    risk = np.zeros((5, 4), int)
    reg_nat, reg_post = [], []
    for k in knees:
        pid, side = k
        t = knees[k]["tkr"]
        obs = [(v, d_of(pid, v), womac.get((pid, side, v))) for v in chain]
        obs = [(v, d, w) for v, d, w in obs if d is not None and w is not None]
        for (v1, d1, w1), (v2, d2, w2) in zip(obs[:-1], obs[1:]):
            gap = yrs(d1, d2)
            ok_gap = g_lo <= gap <= g_hi
            # native transitions
            if native(k, d2) and ok_gap:
                g = kl_at(k, d1)
                if g is not None:
                    PI[g, band(w1, cuts), band(w2, cuts)] += 1
                    if pd.notna(bmi0[pid]):
                        reg_nat.append((w2, w1, g, age_at(pid, d1), bmi0[pid]))
            # post-operative yearly transitions (total TKR, both visits >= 6 months after surgery)
            if (t is not None and knees[k]["total"] and ok_gap
                    and (d1 - t).days >= cfg["postop_min_days"]):
                PSI[band(w1, cuts), band(w2, cuts)] += 1
                if pd.notna(bmi0[pid]):
                    reg_post.append((w2, w1, age_at(pid, d1), bmi0[pid]))
        # (e) observed yearly TKR: interval from each native visit to the next chain visit
        for i, (v1, d1, w1) in enumerate(obs):
            if not native(k, d1):
                break
            g = kl_at(k, d1)
            if g is None:
                continue
            nxt = obs[i + 1] if i + 1 < len(obs) else None
            end = nxt[1] if (nxt and g_lo <= yrs(d1, nxt[1]) <= g_hi) else None
            if t is not None and d1 < t and (t - d1).days <= 365.25 * (yrs(d1, end) if end else 1.0):
                if knees[k]["total"]:
                    ev[g, band(w1, cuts)] += 1
                    risk[g, band(w1, cuts)] += 1
                break                                   # interval with partial TKR: dropped; knee stops
            if end is not None:
                risk[g, band(w1, cuts)] += 1

    for g in range(5):
        write_matrix(os.path.join(args.out, f"pain_yearly_kl{g}"), PI[g], range(4), range(4), small)
    with open(os.path.join(args.out, "pain_yearly_by_kl_counts.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["kl", "from_band"] + [f"to_{c}" for c in range(4)] + ["n_row", f"flag_n_lt_{small}"])
        for g in range(5):
            for b in range(4):
                n = int(PI[g, b].sum())
                w.writerow([g, b] + [int(x) for x in PI[g, b]] + [n, int(n < small)])
    PPSI = write_matrix(os.path.join(args.out, "pain_postop_yearly"), PSI, range(4), range(4), small)
    with open(os.path.join(args.out, "tkr_observed_by_kl_band.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["kl", "band", "events", "at_risk_intervals", "p_tkr_per_year", f"flag_n_lt_{small}"])
        for g in range(5):
            for b in range(4):
                p = ev[g, b] / risk[g, b] if risk[g, b] else float("nan")
                w.writerow([g, b, int(ev[g, b]), int(risk[g, b]), f"{p:.6f}", int(risk[g, b] < small)])

    # --- (c) first post-operative band by last pre-operative band
    PHI = np.zeros((4, 4), int)
    reg_first = []
    gaps_pre, gaps_post = [], []
    for k, info in knees.items():
        t = info["tkr"]
        if t is None or not info["total"]:
            continue
        pid, side = k
        obs = [(v, d_of(pid, v), womac.get((pid, side, v))) for v in chain]
        obs = [(v, d, w) for v, d, w in obs if d is not None and w is not None]
        pre = [o for o in obs if o[1] < t and yrs(o[1], t) <= cfg["preop_max_years"]]
        post = [o for o in obs if (o[1] - t).days >= cfg["postop_min_days"]
                and yrs(t, o[1]) <= cfg.get("postop_max_years", 2.0)]
        if pre and post:
            wpre, wpost = pre[-1][2], post[0][2]
            PHI[band(wpre, cuts), band(wpost, cuts)] += 1
            gaps_pre.append(yrs(pre[-1][1], t))
            gaps_post.append(yrs(t, post[0][1]))
            if pd.notna(bmi0[pid]):
                reg_first.append((wpost, wpre, age_at(pid, t), bmi0[pid]))
    PPHI = write_matrix(os.path.join(args.out, "pain_postop_first"), PHI, range(4), range(4), small)

    # --- (f) regressions for the continuous version
    reg = {}
    a = np.array(reg_nat, float)
    Xk = np.column_stack([(a[:, 2] == g).astype(float) for g in (1, 2, 3, 4)])
    reg["native_yearly"] = ols(np.column_stack([a[:, 1], Xk, a[:, 3], a[:, 4]]), a[:, 0],
                               ["w", "kl1", "kl2", "kl3", "kl4", "age", "bmi"])
    a = np.array(reg_first, float)
    reg["postop_first"] = ols(a[:, 1:], a[:, 0], ["w_preop", "age", "bmi"])
    a = np.array(reg_post, float)
    reg["postop_yearly"] = ols(a[:, 1:], a[:, 0], ["w", "age", "bmi"])
    # two-part (hurdle) versions used by the continuous simulator (D-022)
    a = np.array(reg_nat, float)
    Xn = np.column_stack([a[:, 1], np.column_stack([(a[:, 2] == g).astype(float) for g in (1, 2, 3, 4)]),
                          a[:, 3], a[:, 4]])
    reg["native_yearly_hurdle"] = hurdle(Xn, a[:, 0], ["w", "kl1", "kl2", "kl3", "kl4", "age", "bmi"])
    a = np.array(reg_first, float)
    reg["postop_first_hurdle"] = hurdle(a[:, 1:], a[:, 0], ["w_preop", "age", "bmi"])
    a = np.array(reg_post, float)
    reg["postop_yearly_hurdle"] = hurdle(a[:, 1:], a[:, 0], ["w", "age", "bmi"])
    json.dump(reg, open(os.path.join(args.out, "regression_continuous.json"), "w"), indent=2)

    # --- d0: baseline native knees, ages 45-79, KL at V00 (R5), V00 pain band
    D0 = np.zeros((7, 5, 4), int)          # 5-year age bands 45-49 ... 75-79
    mvn_rows = defaultdict(list)
    for k, info in knees.items():
        pid, side = k
        g, w0, ag = info["kl"]["V00"], womac.get((pid, side, "V00")), age0[pid]
        if pd.isna(g) or w0 is None or not (cfg["age_min"] <= ag < 80):
            continue
        D0[(int(ag) - 45) // 5, int(g), band(w0, cuts)] += 1
        if pd.notna(bmi0[pid]):
            mvn_rows[int(g)].append((ag, w0, bmi0[pid]))
    with open(os.path.join(args.out, "start_dist_tabular.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["age_band_lo", "age_band_hi", "kl", "band", "count"])
        for i in range(7):
            for g in range(5):
                for b in range(4):
                    w.writerow([45 + 5 * i, 49 + 5 * i, g, b, int(D0[i, g, b])])
    mvn = {}
    for g, rows in sorted(mvn_rows.items()):
        x = np.array(rows, float)
        zero = x[:, 1] == 0
        xp = x[~zero]
        mvn[str(g)] = {"vars": ["age", "womac_pain", "bmi"], "n": int(len(x)),
                       "p_zero_pain": float(zero.mean()),
                       "positive_mean": xp.mean(0).round(4).tolist(),
                       "positive_cov": np.cov(xp.T).round(4).tolist(),
                       "zero_mean_age_bmi": x[zero][:, [0, 2]].mean(0).round(4).tolist(),
                       "zero_cov_age_bmi": np.cov(x[zero][:, [0, 2]].T).round(4).tolist(),
                       "mean": x.mean(0).round(4).tolist(),
                       "cov": np.cov(x.T).round(4).tolist(),
                       # 5th/95th percentiles only: extremes would be single subjects' values
                       "p05": np.percentile(x, 5, axis=0).round(2).tolist(),
                       "p95": np.percentile(x, 95, axis=0).round(2).tolist()}
    json.dump(mvn, open(os.path.join(args.out, "start_mvn_by_kl.json"), "w"), indent=2)

    # --- validation: K^4 against observed 4-year transitions
    PK0 = np.nan_to_num(PK)
    K4pred = np.linalg.matrix_power(PK0, 4)
    tv = {str(r): float(0.5 * np.abs(K4pred[r] - np.nan_to_num(PK4[r])).sum()) for r in range(5)}
    log["validation_K4"] = {"predicted_K4": K4pred.round(4).tolist(),
                            "observed_4yr_P": np.nan_to_num(PK4).round(4).tolist(),
                            "observed_4yr_row_n": K4.sum(1).tolist(),
                            "total_variation_by_row": tv}
    log["counts"] = {
        "kl_yearly_pairs": int(K.sum()), "kl_4yr_pairs": int(K4.sum()),
        "pain_yearly_pairs_by_kl": PI.sum((1, 2)).tolist(),
        "postop_first_pairs": int(PHI.sum()), "postop_yearly_pairs": int(PSI.sum()),
        "tkr_events": int(ev.sum()), "tkr_at_risk_intervals": int(risk.sum()),
        "d0_knees": int(D0.sum()),
        "reg_native_n": len(reg_nat), "reg_first_n": len(reg_first), "reg_post_n": len(reg_post),
        "preop_gap_years_median": float(np.median(gaps_pre)) if gaps_pre else None,
        "postop_gap_years_median": float(np.median(gaps_post)) if gaps_post else None,
    }
    log["yearly_P"] = {"K": np.round(PK, 4).tolist(), "Phi": np.round(PPHI, 4).tolist(),
                       "Psi": np.round(PPSI, 4).tolist()}
    json.dump(log, open(os.path.join(args.out, "calibration_summary.json"), "w"), indent=2, default=str)
    print(json.dumps({k: log[k] for k in ("knees", "counts", "kl_pairs_by_project", "validation_K4")},
                     indent=1, default=str))


if __name__ == "__main__":
    main()
