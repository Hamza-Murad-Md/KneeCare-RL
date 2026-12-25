"""Session 3: answer key (value iteration) and exact evaluation of the baselines.

Outputs
  results/optimal_policy.npz        v*, q*, pi*, d_pi* (arrays over the 1,401 states)
  results/planning_summary.json     J(pi*), VI/PI iterations, checks
  results/baselines.csv             J, gap to optimum, agreement for every baseline
  figures/policy_map.png            pi* by age x pain band, one panel per KL grade
  figures/q_gain_map.png            q*(s, TKR) - q*(s, wait) in QALYs
Usage: .venv\\Scripts\\python.exe code\\run_planning.py
"""
import csv
import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kneecare.mdp import N_STATES, build_mdp, decode, idx_native  # noqa: E402
from kneecare.params import AGE_MIN, N_AGE, ROOT, load_params  # noqa: E402
from kneecare.planning import (J, agreement, policy_evaluation, policy_iteration,  # noqa: E402
                               value_iteration, visitation)


def baseline_policies(p):
    pols = {}
    never = np.zeros(N_STATES, int)
    pols["never"] = never
    imm = never.copy()
    imm[: N_AGE * 20] = 1                      # a no-op where KL < 2 (D-021)
    pols["immediately"] = imm
    for k0 in (2, 3, 4):
        for b0 in (1, 2, 3):
            pi = never.copy()
            for s in range(N_AGE * 20):
                _, a, k, b = decode(s)
                pi[s] = int(k >= k0 and b >= b0)
            pols[f"threshold_KL>={k0}_band>={b0}"] = pi
    obs = np.zeros((N_STATES, 2))
    obs[:, 0] = 1
    for s in range(N_AGE * 20):
        _, a, k, b = decode(s)
        obs[s] = [1 - p["p_tkr_obs"][k, b], p["p_tkr_obs"][k, b]]
    pols["observed_OAI"] = obs
    return pols


def main():
    p = load_params()
    mdp = build_mdp(p)
    v, q, pi, it_vi = value_iteration(mdp)
    v_pi, pi_pi, it_pi = policy_iteration(mdp)
    d_star = visitation(mdp, pi)
    J_star = J(mdp, v)
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    os.makedirs(os.path.join(ROOT, "figures"), exist_ok=True)
    np.savez(os.path.join(ROOT, "results", "optimal_policy.npz"), v=v, q=q, pi=pi, d_star=d_star)

    rows = [("optimal_VI", J_star, 0.0, 1.0, float((d_star * mdp.has_choice * pi).sum()
                                                   / (d_star * mdp.is_native).sum()))]
    for name, pol in baseline_policies(p).items():
        vb = policy_evaluation(mdp, pol)
        polS = pol if pol.ndim == 2 else np.eye(2)[pol]
        d_b = visitation(mdp, pol)
        tkr_rate = float((d_b * mdp.has_choice * polS[:, 1]).sum() / (d_b * mdp.is_native).sum())
        rows.append((name, J(mdp, vb), J_star - J(mdp, vb), agreement(mdp, pol, pi, d_star), tkr_rate))
    with open(os.path.join(ROOT, "results", "baselines.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["policy", "J_discounted_QALY", "gap_to_optimum", "agreement_visit_weighted",
                    "share_native_visits_operated"])
        for r in rows:
            w.writerow([r[0]] + [f"{x:.5f}" for x in r[1:]])

    # where does pi* operate? first operating band by age and KL
    thresholds = {}
    for k in range(5):
        thresholds[k] = []
        for ai in range(N_AGE):
            ops = [b for b in range(4) if pi[idx_native(AGE_MIN + ai, k, b)] == 1]
            thresholds[k].append(min(ops) if ops else None)
    summary = {"J_star": J_star, "vi_iterations": it_vi, "pi_iterations": it_pi,
               "vi_pi_max_abs_diff": float(np.abs(v - v_pi).max()),
               "policies_identical": bool(np.array_equal(pi, pi_pi)),
               "n_native_states_operate": int(pi[: N_AGE * 20].sum()),
               "share_visits_operated_pi_star": rows[0][4],
               "lowest_operating_band_by_kl_age": {str(k): thresholds[k] for k in thresholds}}
    json.dump(summary, open(os.path.join(ROOT, "results", "planning_summary.json"), "w"), indent=1)

    # figures
    ages = np.arange(AGE_MIN, AGE_MIN + N_AGE)
    fig, axes = plt.subplots(1, 5, figsize=(15, 3.4), sharey=True)
    gain = np.zeros((5, N_AGE, 4))
    for k in range(5):
        M = np.array([[pi[idx_native(a, k, b)] for b in range(4)] for a in ages])
        gain[k] = np.array([[q[idx_native(a, k, b), 1] - q[idx_native(a, k, b), 0] for b in range(4)]
                            for a in ages])
        axes[k].imshow(M.T, aspect="auto", origin="lower", cmap="Greys", vmin=0, vmax=1.6,
                       extent=[ages[0] - .5, ages[-1] + .5, -.5, 3.5])
        axes[k].set_title(f"KL {k}")
        axes[k].set_xlabel("age")
    axes[0].set_yticks(range(4), ["0", "1-4", "5-9", "10-20"])
    axes[0].set_ylabel("WOMAC pain band")
    fig.suptitle("Optimal policy pi* (dark = TKR, light = wait), base case")
    fig.tight_layout()
    fig.savefig(os.path.join(ROOT, "figures", "policy_map.png"), dpi=150)
    plt.close(fig)

    fig, axes = plt.subplots(1, 5, figsize=(15, 3.4), sharey=True)
    lim = np.abs(gain).max()
    for k in range(5):
        im = axes[k].imshow(gain[k].T, aspect="auto", origin="lower", cmap="RdBu", vmin=-lim, vmax=lim,
                            extent=[ages[0] - .5, ages[-1] + .5, -.5, 3.5])
        axes[k].set_title(f"KL {k}")
        axes[k].set_xlabel("age")
    axes[0].set_yticks(range(4), ["0", "1-4", "5-9", "10-20"])
    axes[0].set_ylabel("WOMAC pain band")
    fig.colorbar(im, ax=axes, shrink=0.8, label="q*(TKR) - q*(wait), QALYs")
    fig.suptitle("Value of operating now versus waiting (blue = operate now is better)")
    fig.savefig(os.path.join(ROOT, "figures", "q_gain_map.png"), dpi=150)
    plt.close(fig)
    print(json.dumps({k: summary[k] for k in list(summary)[:7]}, indent=1))
    for r in rows:
        print(f"{r[0]:32s} J={r[1]:.4f} gap={r[2]:.4f} agree={r[3]:.3f} op_share={r[4]:.3f}")
    for k in range(5):
        print("KL", k, "lowest operating band by age 45..94:", thresholds[k][::5])
    print("max gain of operating now by KL/band:", np.round(gain.max(axis=1), 3).tolist())


if __name__ == "__main__":
    main()
