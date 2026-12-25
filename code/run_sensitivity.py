"""Session 7 (4): one-way sensitivity on every literature parameter and a two-way analysis of surgery
disutility against revision hazard. Everything is exact (value iteration), so no seeds are needed.

For each scenario: J* under that scenario, how much of the time its own pi* operates, how far its pi*
is from the base pi* (agreement weighted by the base visitation d*), the loss from using the base
pi* if the scenario were true, and the lowest operating pain band by KL and age.
Outputs
  results/sensitivity_oneway.csv, results/sensitivity_twoway.csv, results/sensitivity_thresholds.csv
  figures/sensitivity_tornado.png, figures/sensitivity_twoway.png
Usage: .venv\\Scripts\\python.exe code\\run_sensitivity.py
"""
import csv
import os
import sys

import numpy as np
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kneecare.mdp import build_mdp, idx_native  # noqa: E402
from kneecare.params import AGE_MIN, ROOT, load_params, with_overrides  # noqa: E402
from kneecare.planning import J, agreement, policy_evaluation, value_iteration, visitation  # noqa: E402

AGES = (55, 65, 75, 85)


def solve(p):
    mdp = build_mdp(p)
    v, q, pi, _ = value_iteration(mdp)
    d = visitation(mdp, pi)
    nat = mdp.is_native
    share = float((d * nat * pi).sum() / (d * nat).sum())        # as RESULTS S-03
    return mdp, v, pi, d, share


def lowest_band(pi, k, age):
    for b in range(4):
        if pi[idx_native(age, k, b)] == 1:
            return b
    return None


def main():
    base = load_params()
    rng_cfg = yaml.safe_load(open(os.path.join(ROOT, "configs", "params_ranges.yaml")))
    mdp0, v0, pi0, d0, share0 = solve(base)
    J0 = J(mdp0, v0)
    scen = [("base", {})]
    scen += [("gamma 0.95", {"gamma": 0.95}), ("gamma 1.00", {"gamma": 1.0})]
    scen += [("utility map Xie", {"u": rng_cfg["utility_map"]["values"]})]
    scen += [("utility gaps x0.5", {"u_gap_scale": 0.5}), ("utility gaps x1.5", {"u_gap_scale": 1.5})]
    scen += [("d_TKR 0.00", {"d_tkr": 0.0}), ("d_TKR 0.10", {"d_tkr": 0.10})]
    scen += [("d_rev 0.00", {"d_rev": 0.0}), ("d_rev 0.20", {"d_rev": 0.20})]
    scen += [("mu_op 0.0020", {"mu_op": 0.0020}), ("mu_op 0.0114", {"mu_op": 0.0114})]
    scen += [("revision x0.5", {"h_mult": 0.5}), ("revision x2.0", {"h_mult": 2.0})]
    scen += [("mortality x0.85", {"q_mult": 0.85}), ("mortality x1.15", {"q_mult": 1.15})]
    scen += [("KL matrix raw", {"K_raw": True})]
    rows, thr = [], []
    for name, ov in scen:
        p = with_overrides(base, ov)
        mdp, v, pi, d, share = solve(p)
        Js = J(mdp, v)
        J_base_pi = J(mdp, policy_evaluation(mdp, pi0))      # base policy used when the scenario is true
        rows.append([name, f"{Js:.4f}", f"{share:.4f}", int((pi * mdp.has_choice).sum()),
                     f"{agreement(mdp0, pi, pi0, d0):.4f}", f"{Js - J_base_pi:.5f}"])
        for k in (2, 3, 4):
            thr.append([name, k] + [lowest_band(pi, k, a) for a in AGES])
        print(rows[-1], flush=True)
    with open(os.path.join(ROOT, "results", "sensitivity_oneway.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["scenario", "J_star", "share_native_visits_operated", "n_states_operated",
                    "agreement_with_base_pi_star", "loss_if_base_pi_used"])
        w.writerows(rows)
    with open(os.path.join(ROOT, "results", "sensitivity_thresholds.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["scenario", "kl"] + [f"lowest_operating_band_age{a}" for a in AGES])
        w.writerows(thr)

    # two-way: surgery disutility x revision hazard multiplier
    dts = np.round(np.linspace(0, 0.20, 9), 3)
    hms = (0.5, 1.0, 1.5, 2.0)
    two, grid_share = [], np.zeros((len(hms), len(dts)))
    band_age = {}
    for i, hm in enumerate(hms):
        for j, dt in enumerate(dts):
            p = with_overrides(base, {"d_tkr": float(dt), "h_mult": hm})
            mdp, v, pi, d, share = solve(p)
            grid_share[i, j] = share
            two.append([hm, dt, f"{J(mdp, v):.4f}", f"{share:.4f}",
                        lowest_band(pi, 3, 60), lowest_band(pi, 3, 75), lowest_band(pi, 2, 60), lowest_band(pi, 2, 75)])
            if hm in (1.0, 2.0):
                band_age[(hm, dt)] = [lowest_band(pi, 3, a) for a in range(AGE_MIN, 95)]
    with open(os.path.join(ROOT, "results", "sensitivity_twoway.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["revision_multiplier", "d_tkr", "J_star", "share_native_visits_operated",
                    "KL3_lowest_band_age60", "KL3_lowest_band_age75", "KL2_lowest_band_age60", "KL2_lowest_band_age75"])
        w.writerows(two)
    figures(rows, J0, dts, hms, grid_share, band_age)


def figures(rows, J0, dts, hms, grid_share, band_age):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from kneecare import plotstyle
    plotstyle.apply()
    # tornado on the share of native visits operated, pairs low/high per parameter
    base_share = float(rows[0][2])
    pairs = [(rows[i][0], rows[i + 1][0], float(rows[i][2]), float(rows[i + 1][2])) for i in (1, 4, 6, 8, 10, 12, 14)]
    singles = [(rows[3][0], float(rows[3][2])), (rows[16][0], float(rows[16][2]))]
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    y = 0
    labels = []
    for lo_n, hi_n, lo, hi in sorted(pairs, key=lambda t: abs(t[3] - t[2])):
        ax.barh(y, lo - base_share, left=base_share, color=plotstyle.SERIES[0], height=0.6)
        ax.barh(y, hi - base_share, left=base_share, color=plotstyle.SERIES[1], height=0.6)
        labels.append(f"{lo_n.rsplit(' ', 1)[0]}  ({lo_n.rsplit(' ', 1)[1]} / {hi_n.rsplit(' ', 1)[1]})")
        y += 1
    for n, s in singles:
        ax.barh(y, s - base_share, left=base_share, color=plotstyle.SERIES[2], height=0.6)
        labels.append(n)
        y += 1
    ax.axvline(base_share, color=plotstyle.TEXT, lw=1)
    ax.set_yticks(range(len(labels)), labels, fontsize=8)
    ax.set_xlabel("share of native-knee years in which pi* operates")
    handles = [plt.Rectangle((0, 0), 1, 1, color=plotstyle.SERIES[i]) for i in range(3)]
    ax.legend(handles, ["low value", "high value", "alternative scenario"], fontsize=8, loc="lower right")
    ax.set_title(f"One-way sensitivity of the optimal policy (base {base_share:.3f})", fontsize=10)
    fig.tight_layout()
    fig.savefig(os.path.join(ROOT, "figures", "sensitivity_tornado.png"))
    # two-way
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
    for i, hm in enumerate(hms):
        ax[0].plot(dts, grid_share[i], marker="o", ms=4, color=plotstyle.SERIES[i], label=f"revision hazard x{hm}")
    ax[0].set_xlabel("one-time surgery disutility d_TKR (QALY)")
    ax[0].set_ylabel("share of native-knee years operated")
    ax[0].legend(fontsize=8)
    ax[0].set_title("Surgery disutility vs revision hazard", fontsize=10)
    ages = np.arange(AGE_MIN, 95)
    for j, dt in enumerate((0.0, 0.05, 0.10, 0.20)):
        for hm, ls in ((1.0, "-"), (2.0, "--")):
            yb = [np.nan if b is None else b for b in band_age[(hm, dt)]]
            ax[1].step(ages, yb, where="mid", color=plotstyle.SERIES[j], ls=ls,
                       label=f"d_TKR {dt}" + (" (revision x2 dashed)" if hm == 1.0 and j == 0 else "") if hm == 1.0 else None)
    ax[1].set_yticks(range(4), ["0", "1-4", "5-9", "10-20"])
    ax[1].set_xlabel("age (years)")
    ax[1].set_ylabel("lowest WOMAC pain band operated, KL 3")
    ax[1].set_title("Operating threshold by age, KL 3 (gap = never operate)", fontsize=10)
    ax[1].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(os.path.join(ROOT, "figures", "sensitivity_twoway.png"))


if __name__ == "__main__":
    main()
