"""Session 4: train the four tabular agents, 10 seeds each, and summarise against the answer key.

Outputs
  results/tabular/<algo>_s<seed>.npz     learning curve + final Q table + visit counts
  results/tabular_summary.csv            per agent: mean and 95% CI of final gap, agreement, ...
  figures/tabular_learning_curves.png    value gap and agreement vs episodes (mean, 95% band)
  figures/tabular_visits_vs_error.png    wrong-action rate by visit count (why rare states stay unlearned)
Usage: .venv\\Scripts\\python.exe code\\run_tabular.py [configs\\tabular.yaml]
"""
import csv
import os
import sys

for v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(v, "1")                       # one BLAS thread per worker process

import numpy as np  # noqa: E402
import yaml  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kneecare.agents_tabular import Schedule, ci95, greedy_from_table, train  # noqa: E402
from kneecare.mdp import build_mdp  # noqa: E402
from kneecare.params import ROOT, load_params  # noqa: E402
from kneecare.planning import J, value_iteration, visitation  # noqa: E402

LABEL = {"q_learning": "Q-learning", "sarsa": "SARSA", "expected_sarsa": "Expected SARSA",
         "double_q": "Double Q-learning"}


def reference(mdp):
    v, q, pi, _ = value_iteration(mdp)
    return dict(J_star=J(mdp, v), pi_star=pi, d_star=visitation(mdp, pi), q_star=q)


def one_run(job):
    algo, seed, cfg = job
    mdp = build_mdp(load_params())
    ref = reference(mdp)
    sched = dict(cfg["schedule"], **cfg.get("schedule_by_algo", {}).get(algo, {}))
    import time
    t0 = time.time()
    Q, log, N = train(mdp, algo, cfg["n_episodes"], cfg.get("seed_offset", 0) + seed, Schedule(**sched), ref,
                      eval_every=cfg["eval_every"])
    out = os.path.join(ROOT, cfg.get("out_dir", "results/tabular"), f"{algo}_s{seed}.npz")
    np.save(out.replace(".npz", "_time.npy"), np.array([time.time() - t0]))
    np.savez_compressed(out, episodes=log.episodes, gap=log.gap, agree=log.agree, J=log.J_greedy,
                        train_return=log.train_return, steps=log.steps, Q=Q, N=N)
    return algo, seed, log.gap[-1], log.agree[-1]


def main():
    cfg_path = next((a for a in sys.argv[1:] if a.endswith(".yaml")), os.path.join(ROOT, "configs", "tabular.yaml"))
    cfg = yaml.safe_load(open(cfg_path))
    os.makedirs(os.path.join(ROOT, cfg.get("out_dir", "results/tabular")), exist_ok=True)
    jobs = [(a, s, cfg) for a in cfg["algorithms"] for s in cfg["seeds"]]
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(cfg["workers"]) as ex:
        for algo, seed, g, ag in ex.map(one_run, jobs):
            print(f"{algo:15s} seed {seed}: final gap {g:.4f}  agreement {ag:.3f}", flush=True)
    summarise(cfg)


def summarise(cfg):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from kneecare import plotstyle
    plotstyle.apply()
    mdp = build_mdp(load_params())
    ref = reference(mdp)
    qs, ds, ch = ref["q_star"], ref["d_star"], mdp.has_choice
    decisive = ch & (np.abs(qs[:, 1] - qs[:, 0]) >= cfg["decisive_gap"])
    rows, curves = [], {}
    bins = [0, 1, 10, 100, 1000, 10000, np.inf]
    wrong_by_bin = {}
    for algo in cfg["algorithms"]:
        runs = [np.load(os.path.join(ROOT, cfg.get("out_dir", "results/tabular"), f"{algo}_s{s}.npz")) for s in cfg["seeds"]]
        ep = runs[0]["episodes"]
        gap = np.array([r["gap"] for r in runs])
        agr = np.array([r["agree"] for r in runs])
        curves[algo] = (ep, gap, agr)
        # cumulative regret of the behaviour policy (exploration included), per checkpoint block
        reg = np.array([np.cumsum(ref["J_star"] - r["train_return"][1:]) * cfg["eval_every"] for r in runs])
        first = []
        for g in gap:
            hit = np.nonzero(g <= cfg["target_gap"])[0]
            first.append(ep[hit[0]] if len(hit) else np.nan)
        dec_agree, wrong = [], []
        for r in runs:
            pi = greedy_from_table(r["Q"], ch)
            w = ds * decisive
            dec_agree.append(float((w * (pi == ref["pi_star"])).sum() / w.sum()))
            n = r["N"].sum(1)
            wrong.append([np.mean(pi[ch & (n >= lo) & (n < hi)] != ref["pi_star"][ch & (n >= lo) & (n < hi)])
                          if (ch & (n >= lo) & (n < hi)).any() else np.nan for lo, hi in zip(bins[:-1], bins[1:])])
        wrong_by_bin[algo] = np.nanmean(np.array(wrong), 0)
        m_g, h_g = ci95(gap[:, -1])
        m_a, h_a = ci95(agr[:, -1])
        m_d, h_d = ci95(dec_agree)
        m_r, h_r = ci95(reg[:, -1])
        n_hit = int(np.sum(~np.isnan(first)))
        rows.append([LABEL[algo], f"{m_g:.4f}", f"{h_g:.4f}", f"{m_a:.3f}", f"{h_a:.3f}", f"{m_d:.3f}",
                     f"{h_d:.3f}", f"{m_r:.0f}", f"{h_r:.0f}",
                     f"{np.nanmedian(first):.0f}" if n_hit else "not reached", f"{n_hit}/{len(runs)}"])
    tag = cfg.get("tag", "tabular")
    out = os.path.join(ROOT, "results", f"{tag}_summary.csv")
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["agent", "final_gap_mean", "final_gap_ci95", "agreement_mean", "agreement_ci95",
                    "agreement_decisive_mean", "agreement_decisive_ci95", "cum_regret_QALY_mean",
                    "cum_regret_ci95", f"median_episodes_to_gap<={cfg['target_gap']}", "seeds_reaching"])
        w.writerows(rows)
    for r in rows:
        print(r)
    # learning curves
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
    for i, algo in enumerate(cfg["algorithms"]):
        ep, gap, agr = curves[algo]
        for j, y in enumerate((gap, agr)):
            m, h = ci95(y)
            ax[j].plot(ep / 1000, m, color=plotstyle.SERIES[i], label=LABEL[algo])
            ax[j].fill_between(ep / 1000, m - h, m + h, color=plotstyle.SERIES[i], alpha=0.18, lw=0)
    ax[0].set_ylim(0, 0.06)
    ax[0].set_ylabel("value gap J* - J(greedy), QALY")
    ax[1].set_ylabel("agreement with pi* (weighted by d*)")
    for a in ax:
        a.set_xlabel("training episodes (thousands)")
    ax[0].axhline(0.0069, color=plotstyle.TEXT2, lw=1, ls="--")
    ax[0].text(ep[-1] / 1000, 0.0075, "best threshold rule", ha="right", va="bottom", fontsize=8, color=plotstyle.TEXT2)
    ax[1].legend(loc="lower right", fontsize=8)
    fig.suptitle("Tabular agents vs value-iteration optimum (mean of 10 seeds, 95% band)", fontsize=11)
    fig.tight_layout()
    fig.savefig(os.path.join(ROOT, "figures", f"{tag}_learning_curves.png"))
    # regret curves: behaviour policy (exploration included) and greedy policy, cumulative over episodes
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
    for i, algo in enumerate(cfg["algorithms"]):
        runs = [np.load(os.path.join(ROOT, cfg.get("out_dir", "results/tabular"), f"{algo}_s{s}.npz")) for s in cfg["seeds"]]
        ep = runs[0]["episodes"][1:] / 1000
        beh = np.array([np.cumsum(ref["J_star"] - r["train_return"][1:]) * cfg["eval_every"] for r in runs]) / 1000
        gre = np.array([np.cumsum(r["gap"][1:]) * cfg["eval_every"] for r in runs]) / 1000
        for j, y in enumerate((beh, gre)):
            m, h = ci95(y)
            ax[j].plot(ep, m, color=plotstyle.SERIES[i], label=LABEL[algo])
            ax[j].fill_between(ep, m - h, m + h, color=plotstyle.SERIES[i], alpha=0.18, lw=0)
    ax[0].set_ylabel("cumulative regret, thousand QALY")
    ax[0].set_title("Behaviour policy (exploration included)", fontsize=10)
    ax[1].set_title("Greedy policy (sum of value gaps)", fontsize=10)
    for a in ax:
        a.set_xlabel("training episodes (thousands)")
    ax[1].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(ROOT, "figures", f"{tag}_regret.png"))
    # visits vs error
    fig, ax = plt.subplots(figsize=(5.5, 3.6))
    labels = ["0", "1-9", "10-99", "100-999", "1k-9.9k", ">=10k"]
    with open(os.path.join(ROOT, "results", f"{tag}_visits_vs_error.csv"), "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["agent"] + labels)
        for algo in cfg["algorithms"]:
            wr.writerow([LABEL[algo]] + [f"{v:.3f}" for v in wrong_by_bin[algo]])
    x = np.arange(len(labels))
    wd = 0.2
    for i, algo in enumerate(cfg["algorithms"]):
        ax.bar(x + (i - 1.5) * wd, wrong_by_bin[algo], wd * 0.9, color=plotstyle.SERIES[i], label=LABEL[algo])
    ax.set_xticks(x, labels)
    ax.set_xlabel("visits to the state during training")
    ax.set_ylabel("share of states with the wrong action")
    ax.legend(fontsize=8)
    ax.set_title("Wrong greedy action by visit count (decision states, 10 seeds)", fontsize=10)
    fig.tight_layout()
    fig.savefig(os.path.join(ROOT, "figures", f"{tag}_visits_vs_error.png"))


if __name__ == "__main__":
    if "--summary" in sys.argv:
        path = next((a for a in sys.argv[1:] if a.endswith(".yaml")), os.path.join(ROOT, "configs", "tabular.yaml"))
        summarise(yaml.safe_load(open(path)))
    else:
        main()
