"""Session 6a: grid search for the tabular agents (5 seeds per setting, same budget per agent).

Resumable: a run whose result file exists is skipped. Every run is one line in
results/hparam_tabular/runs.csv. Selection rule (fixed before the search): lowest mean final value gap;
ties within 0.0005 QALY broken by higher mean agreement.
Usage: .venv\\Scripts\\python.exe code\\run_hparam_tabular.py [configs\\hparam_tabular.yaml]
"""
import csv
import itertools
import json
import os
import sys

for v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(v, "1")

import numpy as np  # noqa: E402
import yaml  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kneecare.agents_tabular import Schedule, train  # noqa: E402
from kneecare.mdp import build_mdp  # noqa: E402
from kneecare.params import ROOT, load_params  # noqa: E402
from kneecare.planning import J, value_iteration, visitation  # noqa: E402

OUT = os.path.join(ROOT, "results", "hparam_tabular")
_CACHE = {}


def setting_id(s):
    return "_".join(f"{k}={v}" for k, v in sorted(s.items()))


def one(job):
    algo, setting, seed, n_ep = job
    f = os.path.join(OUT, f"{algo}__{setting_id(setting)}__s{seed}.json")
    if os.path.exists(f):
        return json.load(open(f))
    if "mdp" not in _CACHE:
        mdp = build_mdp(load_params())
        v, q, pi, _ = value_iteration(mdp)
        _CACHE["mdp"], _CACHE["ref"] = mdp, dict(J_star=J(mdp, v), pi_star=pi, d_star=visitation(mdp, pi))
    mdp, ref = _CACHE["mdp"], _CACHE["ref"]
    a = setting["alpha"]
    kw = dict(eps_min=setting["eps_min"], q_init=setting["q_init"], gamma=setting["gamma"])
    if a.startswith("const"):
        kw.update(alpha_mode="constant", alpha_const=float(a[5:]))
    else:
        kw.update(alpha_mode="count", alpha_omega=float(a[3:]))
    _, log, _ = train(mdp, algo, n_ep, 10_000 + seed, Schedule(**kw), ref, eval_every=n_ep)
    res = dict(algo=algo, **setting, seed=seed, gap=log.gap[-1], agree=log.agree[-1])
    json.dump(res, open(f, "w"))
    return res


def main():
    cfg = yaml.safe_load(open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "configs", "hparam_tabular.yaml")))
    os.makedirs(OUT, exist_ok=True)
    grid = [dict(zip(cfg["grid"], vals)) for vals in itertools.product(*cfg["grid"].values())]
    jobs = [(a, s, seed, cfg["n_episodes"]) for a in cfg["algorithms"] for s in grid for seed in cfg["seeds"]]
    print(f"{len(grid)} settings x {len(cfg['algorithms'])} agents x {len(cfg['seeds'])} seeds = {len(jobs)} runs", flush=True)
    from concurrent.futures import ProcessPoolExecutor
    rows = []
    with ProcessPoolExecutor(cfg["workers"]) as ex:
        for i, r in enumerate(ex.map(one, jobs, chunksize=4)):
            rows.append(r)
            if (i + 1) % 100 == 0:
                print(f"{i + 1}/{len(jobs)} done", flush=True)
    keys = ["algo"] + list(cfg["grid"]) + ["seed", "gap", "agree"]
    with open(os.path.join(OUT, "runs.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, keys)
        w.writeheader()
        w.writerows(rows)
    select(cfg, rows)


def select(cfg, rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from kneecare import plotstyle
    plotstyle.apply()
    best = {}
    agg = {}
    for r in rows:
        key = (r["algo"],) + tuple(r[k] for k in cfg["grid"])
        agg.setdefault(key, []).append((r["gap"], r["agree"]))
    table = []
    for key, v in agg.items():
        v = np.array(v)
        table.append((key, v[:, 0].mean(), v[:, 0].std(ddof=1), v[:, 1].mean()))
    for algo in cfg["algorithms"]:
        t = sorted([x for x in table if x[0][0] == algo], key=lambda x: x[1])
        g0 = t[0][1]
        near = [x for x in t if x[1] <= g0 + 0.0005]
        best[algo] = max(near, key=lambda x: x[3])
    with open(os.path.join(ROOT, "results", "hparam_tabular_settings.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["algo"] + list(cfg["grid"]) + ["mean_gap", "sd_gap", "mean_agreement"])
        for key, m, s, a in sorted(table):
            w.writerow(list(key) + [f"{m:.4f}", f"{s:.4f}", f"{a:.3f}"])
    with open(os.path.join(ROOT, "results", "hparam_tabular_selected.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["algo"] + list(cfg["grid"]) + ["mean_gap", "mean_agreement"])
        for algo, (key, m, s, a) in best.items():
            w.writerow(list(key) + [f"{m:.4f}", f"{a:.3f}"])
            print("selected", key, f"gap {m:.4f} agreement {a:.3f}", flush=True)
    # sensitivity figure: one panel per agent, mean gap for each value of each factor (marginal means)
    factors = list(cfg["grid"])
    fig, axes = plt.subplots(1, len(cfg["algorithms"]), figsize=(12, 3.6), sharey=True)
    for ax, algo in zip(axes, cfg["algorithms"]):
        pos, labels = 0, []
        for fi, f in enumerate(factors):
            vals = cfg["grid"][f]
            for vi, val in enumerate(vals):
                gaps = [x[1] for x in table if x[0][0] == algo and x[0][1 + fi] == val]
                ax.bar(pos, np.mean(gaps), 0.8, color=plotstyle.SERIES[fi])
                labels.append(f"{val}")
                pos += 1
            pos += 0.6
        ax.set_title(algo.replace("_", " "), fontsize=10)
        ax.set_xticks([])
        ax.set_ylim(0.015, None)
    axes[0].set_ylabel("mean final value gap (QALY)")
    handles = [plt.Rectangle((0, 0), 1, 1, color=plotstyle.SERIES[i]) for i in range(len(factors))]
    fig.legend(handles, [f"{f}: {cfg['grid'][f]}" for f in factors], loc="lower center", ncol=len(factors), fontsize=8)
    fig.suptitle("Tabular grid: marginal mean value gap per factor level (5 seeds per setting)", fontsize=11)
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    fig.savefig(os.path.join(ROOT, "figures", "hparam_tabular_sensitivity.png"))


if __name__ == "__main__":
    main()
