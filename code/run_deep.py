"""Session 5: DQN, Double DQN and one-step actor-critic, 10 seeds each.

Runs
  continuous env : dqn, ddqn, actor_critic   (Monte Carlo evaluation, common random numbers)
  tabular env    : dqn_tabular                (sanity check: exact value of the greedy policy vs J*)
References on the continuous env (no exact optimum there): never, immediately, best threshold rule
(KL >= 2 and pain band >= 2), and the tabular pi* applied after discretising age and pain.
Outputs
  results/deep/<run>_s<seed>.json, results/deep_references.csv, results/deep_summary.csv
  figures/deep_learning_curves.png
Usage: .venv\\Scripts\\python.exe code\\run_deep.py [configs\\deep.yaml]   (--summary to redo tables)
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
from kneecare.agents_deep import (ACConfig, DQNConfig, mask_continuous, mask_tabular_features,  # noqa: E402
                                  mc_evaluate, train_actor_critic, train_dqn)
from kneecare.env_continuous import KneeContinuousEnv, band  # noqa: E402
from kneecare.env_tabular import KneeTabularEnv  # noqa: E402
from kneecare.mdp import N_STATES, build_mdp, idx_native  # noqa: E402
from kneecare.params import AGE_MIN, ROOT, load_params  # noqa: E402
from kneecare.planning import J, policy_evaluation, value_iteration, agreement, visitation  # noqa: E402

LABEL = {"dqn": "DQN", "ddqn": "Double DQN", "actor_critic": "Actor-critic", "dqn_tabular": "DQN (tabular env)"}


class TabFeatEnv(KneeTabularEnv):
    obs_fn = staticmethod(KneeTabularEnv.features)


def pi_star_continuous(pi_star):
    """Tabular pi* applied to continuous observations (floor age, pain band of raw WOMAC)."""
    def pol(X):
        out = np.zeros(len(X), int)
        for i, x in enumerate(X):
            if x[8] < 0.5:
                continue
            k = int(np.argmax(x[1:6]))
            a = min(int(x[0] * 50 + AGE_MIN + 1e-9), 94)
            out[i] = pi_star[idx_native(a, k, band(x[6] * 20))]
        return out
    return pol


def threshold(k0, b0):
    def pol(X):
        k = np.argmax(X[:, 1:6], 1)
        b = np.array([band(w * 20) for w in X[:, 6]])
        return ((X[:, 8] > 0.5) & (k >= k0) & (b >= b0)).astype(int)
    return pol


def one_run(job):
    name, seed, cfg = job
    import time
    t0 = time.time()
    seed = cfg.get("seed_offset", 0) + seed
    p = load_params()
    mk = lambda: KneeContinuousEnv(p)  # noqa: E731
    if name == "dqn_tabular":
        mdp = build_mdp(p)
        v, q, pi_s, _ = value_iteration(mdp)
        d_s = visitation(mdp, pi_s)
        Xall = np.stack([KneeTabularEnv.features(s) for s in range(N_STATES)])
        Js = J(mdp, v)

        def ev(greedy):
            pi = greedy(Xall)
            pi[~mdp.has_choice] = 0
            Jg = J(mdp, policy_evaluation(mdp, pi))
            return {"J": Jg, "gap": Js - Jg, "agree": agreement(mdp, pi, pi_s, d_s)}
        c = DQNConfig(**cfg["dqn"])
        _, _, log = train_dqn(TabFeatEnv(mdp=mdp), c, seed, mask_tabular_features, ev)
    else:
        def ev(greedy):
            G, op = mc_evaluate(greedy, mk, n=cfg["eval_patients"])
            return {"J": float(G.mean()), "share_operated": op}
        if name in ("dqn", "ddqn"):
            c = DQNConfig(**cfg.get("ddqn" if name == "ddqn" else "dqn", cfg["dqn"]), double=(name == "ddqn"))
            net, greedy, log = train_dqn(mk(), c, seed, mask_continuous, ev)
        else:
            c = ACConfig(**cfg["actor_critic"])
            net, greedy, log = train_actor_critic(mk, c, seed, mask_continuous, ev)
        import torch
        torch.save(net.state_dict(), os.path.join(ROOT, cfg.get("out_dir", "results/deep"), f"{name}_s{seed - cfg.get('seed_offset', 0)}.pt"))
        G, op = mc_evaluate(greedy, mk, n=cfg["final_patients"])
        np.save(os.path.join(ROOT, cfg.get("out_dir", "results/deep"), f"{name}_s{seed - cfg.get('seed_offset', 0)}_G.npy"), G.astype(np.float32))
        log["final"] = {"J": float(G.mean()), "se": float(G.std(ddof=1) / np.sqrt(len(G))), "share_operated": op}
    log["time_s"] = time.time() - t0
    out = os.path.join(ROOT, cfg.get("out_dir", "results/deep"), f"{name}_s{seed - cfg.get('seed_offset', 0)}.json")
    json.dump(log, open(out, "w"), indent=1)
    return name, seed, log["eval"][-1]


def references(cfg):
    p = load_params()
    mdp = build_mdp(p)
    _, _, pi_s, _ = value_iteration(mdp)
    mk = lambda: KneeContinuousEnv(p)  # noqa: E731
    pols = {"never": lambda X: np.zeros(len(X), int), "immediately": threshold(2, 0),
            "threshold_KL>=2_band>=2": threshold(2, 2), "tabular_pi*_discretised": pi_star_continuous(pi_s)}
    rows = []
    for k, f in pols.items():
        G, op = mc_evaluate(f, mk, n=cfg["final_patients"])
        np.save(os.path.join(ROOT, cfg.get("out_dir", "results/deep"), f"ref_{k.replace('>=', 'ge').replace('*', 'star')}_G.npy"), G.astype(np.float32))
        h = 1.96 * G.std(ddof=1) / np.sqrt(len(G))
        rows.append([k, f"{G.mean():.4f}", f"{h:.4f}", f"{op:.4f}"])
        print(rows[-1], flush=True)
    with open(os.path.join(ROOT, "results", cfg.get("tag", "deep") + "_references.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["policy", "J_MC", "ci95_halfwidth", "share_native_visits_operated"])
        w.writerows(rows)


def summarise(cfg):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from kneecare import plotstyle
    from kneecare.agents_tabular import ci95
    plotstyle.apply()
    refs = {r["policy"]: float(r["J_MC"]) for r in csv.DictReader(open(os.path.join(ROOT, "results", cfg.get("tag", "deep") + "_references.csv")))}
    rows = []
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
    for i, name in enumerate(cfg["runs"]):
        logs = [json.load(open(os.path.join(ROOT, cfg.get("out_dir", "results/deep"), f"{name}_s{s}.json"))) for s in cfg["seeds"]]
        steps = np.array(logs[0]["steps"]) / 1000
        if name == "dqn_tabular":
            gap = np.array([[e["gap"] for e in L["eval"]] for L in logs])
            agr = np.array([L["eval"][-1]["agree"] for L in logs])
            m, h = ci95(gap)
            ax[1].plot(steps, m, color=plotstyle.SERIES[3], label=LABEL[name])
            ax[1].fill_between(steps, m - h, m + h, color=plotstyle.SERIES[3], alpha=0.18, lw=0)
            mg, hg = ci95(gap[:, -1])
            ma, ha = ci95(agr)
            rows.append([LABEL[name], "tabular", f"gap {mg:.4f} +- {hg:.4f}", f"agreement {ma:.3f} +- {ha:.3f}", ""])
        else:
            Jc = np.array([[e["J"] for e in L["eval"]] for L in logs])
            m, h = ci95(Jc)
            ax[0].plot(steps, m, color=plotstyle.SERIES[i], label=LABEL[name])
            ax[0].fill_between(steps, m - h, m + h, color=plotstyle.SERIES[i], alpha=0.18, lw=0)
            Jf = np.array([L["final"]["J"] for L in logs])
            opf = np.array([L["final"]["share_operated"] for L in logs])
            mf, hf = ci95(Jf)
            mo, _ = ci95(opf)
            rows.append([LABEL[name], "continuous", f"J {mf:.4f} +- {hf:.4f}",
                         f"vs best rule {mf - refs['threshold_KL>=2_band>=2']:+.4f}", f"operated {mo:.4f}"])
    # reference lines on the SAME checkpoint patients as the curves (not the 20,000 final patients)
    p = load_params()
    _, _, pi_s, _ = value_iteration(build_mdp(p))
    mk = lambda: KneeContinuousEnv(p)  # noqa: E731
    ref_pols = {"never": lambda X: np.zeros(len(X), int), "threshold_KL>=2_band>=2": threshold(2, 2),
                "tabular_pi*_discretised": pi_star_continuous(pi_s)}
    refs_ck = {k: float(mc_evaluate(f, mk, n=cfg["eval_patients"])[0].mean()) for k, f in ref_pols.items()}
    for k, ls in (("never", ":"), ("threshold_KL>=2_band>=2", "--"), ("tabular_pi*_discretised", "-.")):
        ax[0].axhline(refs_ck[k], color=plotstyle.TEXT2, lw=1, ls=ls)
        ax[0].text(steps[0], refs_ck[k], " " + k.replace("_", " "), fontsize=7, color=plotstyle.TEXT2, va="bottom")
    ax[0].set_title("Continuous simulator: MC value of greedy policy", fontsize=10)
    ax[0].set_ylabel(f"mean discounted QALYs ({cfg['eval_patients']:,} patients)")
    ax[1].set_title("Tabular simulator: DQN value gap to J*", fontsize=10)
    ax[1].set_ylabel("J* - J(greedy), QALY")
    for a in ax:
        a.set_xlabel("environment steps (thousands)")
        a.legend(fontsize=8, loc="lower right")
    fig.suptitle("Deep agents (mean of 10 seeds, 95% band)", fontsize=11)
    fig.tight_layout()
    fig.savefig(os.path.join(ROOT, "figures", cfg.get("tag", "deep") + "_learning_curves.png"))
    with open(os.path.join(ROOT, "results", cfg.get("tag", "deep") + "_summary.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["agent", "env", "value", "comparison", "share_operated"])
        w.writerows(rows)
    for r in rows:
        print(r)


def main():
    cfg_path = next((a for a in sys.argv[1:] if a.endswith(".yaml")), os.path.join(ROOT, "configs", "deep.yaml"))
    cfg = yaml.safe_load(open(cfg_path))
    if "--summary" in sys.argv:
        return summarise(cfg)
    os.makedirs(os.path.join(ROOT, cfg.get("out_dir", "results/deep")), exist_ok=True)
    references(cfg)
    jobs = [(n, s, cfg) for n in cfg["runs"] for s in cfg["seeds"]]
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(cfg["workers"]) as ex:
        for name, seed, last in ex.map(one_run, jobs):
            print(f"{name:13s} seed {seed}: last eval {last}", flush=True)
    summarise(cfg)


if __name__ == "__main__":
    main()
