"""Session 7 (1): sample efficiency at fine resolution - episodes until the greedy policy reaches 99%
of J* (value gap <= 0.01 J*), with the selected settings, 10 seeds (60000 + seed), 20k episodes,
exact evaluation every 250 episodes. Output results/early_learning.csv."""
import csv
import os
import sys

for v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(v, "1")
import numpy as np  # noqa: E402
import yaml  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kneecare.agents_tabular import Schedule, ci95, train  # noqa: E402
from kneecare.mdp import build_mdp  # noqa: E402
from kneecare.params import ROOT, load_params  # noqa: E402
from kneecare.planning import J, value_iteration, visitation  # noqa: E402


def one(job):
    algo, seed, sched = job
    mdp = build_mdp(load_params())
    v, q, pi, _ = value_iteration(mdp)
    ref = dict(J_star=J(mdp, v), pi_star=pi, d_star=visitation(mdp, pi))
    _, log, _ = train(mdp, algo, 20_000, 60_000 + seed, Schedule(**sched), ref, eval_every=250)
    g = np.array(log.gap)
    hit = np.nonzero(g <= 0.01 * ref["J_star"])[0]
    return algo, seed, (log.episodes[hit[0]] if len(hit) else np.nan), log.steps[hit[0]] if len(hit) else np.nan


def main():
    cfg = yaml.safe_load(open(os.path.join(ROOT, "configs", "tabular_final.yaml")))
    jobs = [(a, s, dict(cfg["schedule"], **cfg["schedule_by_algo"][a])) for a in cfg["algorithms"] for s in cfg["seeds"]]
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(8) as ex:
        res = list(ex.map(one, jobs))
    rows = []
    for a in cfg["algorithms"]:
        e = np.array([r[2] for r in res if r[0] == a], float)
        st = np.array([r[3] for r in res if r[0] == a], float)
        m, h = ci95(e)
        rows.append([a, f"{m:.0f}", f"{h:.0f}", f"{np.mean(st):.0f}", int(np.sum(~np.isnan(e)))])
        print(rows[-1])
    with open(os.path.join(ROOT, "results", "early_learning.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["algo", "episodes_to_99pct_mean", "ci95", "env_steps_mean", "seeds_reaching"])
        w.writerows(rows)


if __name__ == "__main__":
    main()
