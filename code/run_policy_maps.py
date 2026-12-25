"""Session 7 (2)-(3): optimal policy vs the best learned tabular agent, and vs observed OAI practice.

Figure: rows = KL 2, 3, 4; columns = pi* (value iteration), share of the 10 final Q-learning seeds
that operate, and the observed yearly TKR probability in OAI train (by KL and pain band, all ages).
Table: disagreement between the learned agents and pi*, split into "operates where pi* waits" and
"waits where pi* operates", weighted by the optimal visitation d*, by KL grade and age band. OAI
practice is stochastic (no yearly probability reaches 0.5), so it is compared through its yearly
operation probability per (KL, pain band) next to the d*-weighted share of years in which pi* operates.
Outputs figures/policy_maps_compare.png, results/policy_disagreement.csv, results/oai_vs_optimal.csv
"""
import csv
import os
import sys

import numpy as np
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kneecare.agents_tabular import greedy_from_table  # noqa: E402
from kneecare.mdp import build_mdp, idx_native  # noqa: E402
from kneecare.params import AGE_MIN, N_AGE, ROOT, load_params  # noqa: E402
from kneecare.planning import value_iteration, visitation  # noqa: E402


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    from kneecare import plotstyle
    plotstyle.apply()
    p = load_params()
    mdp = build_mdp(p)
    _, _, pi, _ = value_iteration(mdp)
    d = visitation(mdp, pi)
    cfg = yaml.safe_load(open(os.path.join(ROOT, "configs", "tabular_final.yaml")))
    agents = {}
    for algo in cfg["algorithms"]:
        agents[algo] = np.array([greedy_from_table(np.load(os.path.join(ROOT, cfg["out_dir"], f"{algo}_s{s}.npz"))["Q"],
                                                   mdp.has_choice) for s in cfg["seeds"]])
    ql = agents["q_learning"].mean(0)                     # share of seeds operating, per state
    cmap = LinearSegmentedColormap.from_list("seq", ["#f2f2f2", "#84b9f3", "#257de0", "#0e3d7e"])
    fig, ax = plt.subplots(3, 3, figsize=(11, 6.4), sharex=True, sharey=True)
    for r, k in enumerate((2, 3, 4)):
        grids = [np.zeros((4, N_AGE)), np.zeros((4, N_AGE)), np.zeros((4, N_AGE))]
        for ai in range(N_AGE):
            for b in range(4):
                s = idx_native(AGE_MIN + ai, k, b)
                grids[0][b, ai] = pi[s]
                grids[1][b, ai] = ql[s]
                grids[2][b, ai] = p["p_tkr_obs"][k, b]
        for c, (g, vmax) in enumerate(zip(grids, (1, 1, 0.25))):
            im = ax[r, c].imshow(g, origin="lower", aspect="auto", cmap=cmap, vmin=0, vmax=vmax,
                                 extent=(AGE_MIN - 0.5, AGE_MIN + N_AGE - 0.5, -0.5, 3.5))
            if r == 2:
                fig.colorbar(im, ax=ax[:, c], shrink=0.6, location="bottom", pad=0.12)
        for c in range(3):
            ax[r, c].grid(False)
        ax[r, 0].set_ylabel(f"KL {k}\npain band")
        ax[r, 0].set_yticks(range(4), ["0", "1-4", "5-9", "10-20"])
    ax[0, 0].set_title("pi* (value iteration): operate = dark", fontsize=10)
    ax[0, 1].set_title("Q-learning, share of 10 seeds operating", fontsize=10)
    ax[0, 2].set_title("OAI train: observed yearly TKR probability", fontsize=10)
    for c in range(3):
        ax[2, c].set_xlabel("age (years)")
    fig.savefig(os.path.join(ROOT, "figures", "policy_maps_compare.png"), bbox_inches="tight")

    # disagreement weighted by d*, by KL and age band
    ch = mdp.has_choice
    rows = []
    for algo, P in agents.items():
        for k in (2, 3, 4):
            for lo, hi in ((45, 59), (60, 69), (70, 79), (80, 94)):
                idx = [idx_native(a, k, b) for a in range(lo, hi + 1) for b in range(4)]
                w = d[idx]
                if w.sum() == 0:
                    continue
                over = np.mean([(w * ((P[s_][idx] == 1) & (pi[idx] == 0))).sum() / w.sum() for s_ in range(len(P))])
                under = np.mean([(w * ((P[s_][idx] == 0) & (pi[idx] == 1))).sum() / w.sum() for s_ in range(len(P))])
                rows.append([algo, k, f"{lo}-{hi}", f"{w.sum() / (d * ch).sum():.4f}", f"{over:.3f}", f"{under:.3f}"])
    with open(os.path.join(ROOT, "results", "policy_disagreement.csv"), "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["agent", "kl", "age_band", "share_of_dstar_decision_mass", "operates_where_pi_star_waits",
                     "waits_where_pi_star_operates"])
        wr.writerows(rows)
    # OAI practice vs pi*: in the d*-weighted states where pi* operates, the yearly OAI probability
    out = []
    for k in (2, 3, 4):
        for b in range(4):
            idx = [idx_native(a, k, b) for a in range(AGE_MIN, AGE_MIN + N_AGE)]
            w = d[idx]
            op = (w * pi[idx]).sum() / w.sum() if w.sum() else 0
            out.append([k, b, f"{op:.3f}", f"{p['p_tkr_obs'][k, b]:.3f}"])
    with open(os.path.join(ROOT, "results", "oai_vs_optimal.csv"), "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["kl", "band", "pi_star_operates_share_of_dstar_years", "oai_observed_yearly_tkr_prob"])
        wr.writerows(out)
    for r in out:
        print(r)


if __name__ == "__main__":
    main()
