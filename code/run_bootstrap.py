"""Session 7 (5): robustness to sampling error in the OAI transition tables (parametric bootstrap).

For each replicate b, every row of the OAI count tables (KL, pain by KL, first post-operative pain,
later post-operative pain) is redrawn as Multinomial(n_row, p_row_hat); the simulator is rebuilt;
value iteration gives pi*_b, and the best tabular agent (Session 6 selection) is retrained on it.
Reported: agreement of pi*_b with the base pi* (weighted by base d*), share of native visits operated,
and the learned agent's value gap on its own replicate. Only aggregate counts are used.
Outputs results/bootstrap.csv, logs/run_bootstrap_<date>.log
Usage: .venv\\Scripts\\python.exe code\\run_bootstrap.py [n_replicates]
"""
import csv
import os
import sys

for v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(v, "1")

import numpy as np  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kneecare.agents_tabular import Schedule, greedy_from_table, train  # noqa: E402
from kneecare.mdp import build_mdp  # noqa: E402
from kneecare.params import ROOT, _counts, _rownorm, load_params  # noqa: E402
from kneecare.planning import J, agreement, value_iteration, visitation  # noqa: E402

AGG = os.path.join(ROOT, "data_agg")
N_EPISODES = 1_000_000


def resample(c, rng):
    out = np.zeros_like(c)
    for i, row in enumerate(c):
        n = int(round(row.sum()))
        if n > 0:
            out[i] = rng.multinomial(n, row / row.sum())
    return out


def replicate_params(base, rng, cfg):
    p = dict(base)
    Kc = resample(_counts(os.path.join(AGG, "kl_yearly_counts.csv"), 5), rng)
    if cfg.get("kl_monotone", True):
        Kc = np.triu(Kc) + np.diag(np.tril(Kc, -1).sum(1))
    p["K"] = _rownorm(Kc)
    p["PI"] = np.stack([_rownorm(resample(_counts(os.path.join(AGG, f"pain_yearly_kl{k}_counts.csv"), 4), rng))
                        for k in range(5)])
    Phic = resample(_counts(os.path.join(AGG, "pain_postop_first_counts.csv"), 4), rng)
    if cfg.get("phi_pool_small_rows", True):
        Phic[0] = Phic[1] = Phic[0] + Phic[1]
    p["PHI"] = _rownorm(Phic)
    p["PSI"] = _rownorm(resample(_counts(os.path.join(AGG, "pain_postop_yearly_counts.csv"), 4), rng))
    return p


def selected_schedule(algo="q_learning"):
    for r in csv.DictReader(open(os.path.join(ROOT, "results", "hparam_tabular_selected.csv"))):
        if r["algo"] == algo:
            a = r["alpha"]
            kw = dict(eps_min=float(r["eps_min"]), q_init=float(r["q_init"]), gamma=float(r["gamma"]))
            if a.startswith("const"):
                kw.update(alpha_mode="constant", alpha_const=float(a[5:]))
            else:
                kw.update(alpha_mode="count", alpha_omega=float(a[3:]))
            return Schedule(**kw)
    raise KeyError(algo)


def one(b):
    base = load_params()
    rng = np.random.default_rng(30_000 + b)
    p = replicate_params(base, rng, base["cfg"])
    mdp0 = build_mdp(base)
    _, _, pi0, _ = value_iteration(mdp0)
    d0 = visitation(mdp0, pi0)
    mdp = build_mdp(p)
    v, q, pi, _ = value_iteration(mdp)
    d = visitation(mdp, pi)
    nat = mdp.is_native
    share = float((d * nat * pi).sum() / (d * nat).sum())
    ref = dict(J_star=J(mdp, v), pi_star=pi, d_star=d)
    Q, log, _ = train(mdp, "q_learning", N_EPISODES, 40_000 + b, selected_schedule(), ref, eval_every=N_EPISODES)
    pl = greedy_from_table(Q, mdp.has_choice)
    return [b, f"{ref['J_star']:.4f}", f"{agreement(mdp0, pi, pi0, d0):.4f}", f"{share:.4f}",
            f"{log.gap[-1]:.4f}", f"{log.agree[-1]:.4f}", f"{agreement(mdp0, pl, pi0, d0):.4f}"]


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(10) as ex:
        rows = list(ex.map(one, range(n)))
    hdr = ["replicate", "J_star_b", "agreement_pi_star_b_vs_base", "share_native_visits_operated",
           "qlearning_gap_on_b", "qlearning_agreement_on_b", "qlearning_agreement_vs_base_pi_star"]
    with open(os.path.join(ROOT, "results", "bootstrap.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(hdr)
        w.writerows(rows)
    a = np.array([[float(x) for x in r[1:]] for r in rows])
    for j, h in enumerate(hdr[1:]):
        print(f"{h}: mean {a[:, j].mean():.4f}  2.5-97.5% [{np.percentile(a[:, j], 2.5):.4f}, {np.percentile(a[:, j], 97.5):.4f}]")


if __name__ == "__main__":
    main()
