"""Session 6b: random search for DQN, Double DQN and the one-step actor-critic (continuous simulator).

Settings are sampled once from configs/hparam_deep.yaml with a fixed seed and written to
results/hparam_deep/settings.json. Each (agent, setting, seed) run writes one JSON file (resumable).
Selection rule (fixed before the search): highest mean Monte Carlo value over the 5 seeds.
Usage: .venv\\Scripts\\python.exe code\\run_hparam_deep.py
"""
import csv
import json
import os
import sys

for v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(v, "1")

import numpy as np  # noqa: E402
import yaml  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kneecare.agents_deep import (ACConfig, DQNConfig, mask_continuous, mc_evaluate,  # noqa: E402
                                  train_actor_critic, train_dqn)
from kneecare.env_continuous import KneeContinuousEnv  # noqa: E402
from kneecare.params import ROOT, load_params  # noqa: E402

OUT = os.path.join(ROOT, "results", "hparam_deep")


def sample(space, rng):
    out = {}
    for k, spec in space.items():
        if spec[0] == "loguniform":
            out[k] = float(np.exp(rng.uniform(np.log(spec[1]), np.log(spec[2]))))
        else:
            out[k] = spec[1:][int(rng.integers(len(spec) - 1))]
    return out


def one(job):
    agent, i, setting, seed, cfg = job
    f = os.path.join(OUT, f"{agent}__{i}__s{seed}.json")
    if os.path.exists(f):
        return json.load(open(f))
    p = load_params()
    mk = lambda: KneeContinuousEnv(p)  # noqa: E731
    if agent in ("dqn", "ddqn"):
        c = DQNConfig(total_steps=cfg["total_steps"], eval_every=10**9, double=(agent == "ddqn"),
                      eps_decay_steps=cfg["total_steps"] // 3, **setting)
        _, greedy, _ = train_dqn(mk(), c, 20_000 + seed, mask_continuous)
    else:
        c = ACConfig(total_steps=cfg["total_steps"], eval_every=10**9, **setting)
        _, greedy, _ = train_actor_critic(mk, c, 20_000 + seed, mask_continuous)
    G, op = mc_evaluate(greedy, mk, n=cfg["eval_patients"])
    res = dict(agent=agent, setting=i, seed=seed, J=float(G.mean()), share_operated=op)
    json.dump(res, open(f, "w"))
    return res


def main():
    cfg = yaml.safe_load(open(os.path.join(ROOT, "configs", "hparam_deep.yaml")))
    os.makedirs(OUT, exist_ok=True)
    rng = np.random.default_rng(cfg["search_seed"])
    settings = {"dqn": [sample(cfg["dqn_space"], rng) for _ in range(cfg["n_settings"])],
                "actor_critic": [sample(cfg["actor_critic_space"], rng) for _ in range(cfg["n_settings"])]}
    settings["ddqn"] = settings["dqn"]
    json.dump(settings, open(os.path.join(OUT, "settings.json"), "w"), indent=1)
    jobs = [(a, i, s, seed, cfg) for a in ("dqn", "ddqn", "actor_critic") for i, s in enumerate(settings[a])
            for seed in cfg["seeds"]]
    print(f"{len(jobs)} runs", flush=True)
    from concurrent.futures import ProcessPoolExecutor
    rows = []
    with ProcessPoolExecutor(cfg["workers"]) as ex:
        for k, r in enumerate(ex.map(one, jobs)):
            rows.append(r)
            if (k + 1) % 25 == 0:
                print(f"{k + 1}/{len(jobs)} done", flush=True)
    with open(os.path.join(OUT, "runs.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, ["agent", "setting", "seed", "J", "share_operated"])
        w.writeheader()
        w.writerows(rows)
    select(cfg, settings, rows)


def select(cfg, settings, rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from kneecare import plotstyle
    plotstyle.apply()
    sel = []
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.6), sharey=True)
    for ax, agent in zip(axes, ("dqn", "ddqn", "actor_critic")):
        means = []
        for i in range(cfg["n_settings"]):
            js = [r["J"] for r in rows if r["agent"] == agent and r["setting"] == i]
            means.append((np.mean(js), np.std(js, ddof=1), i))
            ax.scatter([i] * len(js), js, s=10, color=plotstyle.SERIES[0], alpha=0.5)
        m = np.array(means)
        ax.plot(m[:, 2], m[:, 0], "o", color=plotstyle.TEXT, ms=6)
        b = max(means)
        ax.plot([b[2]], [b[0]], "o", ms=12, mfc="none", mec=plotstyle.SERIES[1], mew=2)
        ax.set_title(agent.replace("_", " "), fontsize=10)
        ax.set_xlabel("sampled setting")
        sel.append([agent, b[2], f"{b[0]:.4f}", f"{b[1]:.4f}", json.dumps(settings[agent][b[2]])])
    axes[0].set_ylabel("MC value, 2,000 patients (QALY)")
    fig.suptitle("Deep random search: value per setting (dots = seeds, black = mean, ring = selected)", fontsize=11)
    fig.tight_layout()
    fig.savefig(os.path.join(ROOT, "figures", "hparam_deep_search.png"))
    with open(os.path.join(ROOT, "results", "hparam_deep_selected.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["agent", "setting", "mean_J", "sd_J", "hyperparameters"])
        w.writerows(sel)
    with open(os.path.join(ROOT, "results", "hparam_deep_settings.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["agent", "setting", "mean_J", "sd_J", "mean_share_operated", "hyperparameters"])
        for agent in ("dqn", "ddqn", "actor_critic"):
            for i in range(cfg["n_settings"]):
                rr = [r for r in rows if r["agent"] == agent and r["setting"] == i]
                w.writerow([agent, i, f"{np.mean([r['J'] for r in rr]):.4f}", f"{np.std([r['J'] for r in rr], ddof=1):.4f}",
                            f"{np.mean([r['share_operated'] for r in rr]):.4f}", json.dumps(settings[agent][i])])
    for s in sel:
        print("selected", s, flush=True)


if __name__ == "__main__":
    main()
