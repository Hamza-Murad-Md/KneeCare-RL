"""Session 7 (1): the headline table - every agent and every baseline on one page.

Tabular simulator: exact values (value iteration answer key, exact policy evaluation of baselines and
of each agent's final greedy policy; 10 seeds per agent, mean and 95% interval over seeds).
Continuous simulator: Monte Carlo on 20,000 fixed simulated patients (common random numbers); for the
deep agents the difference from the best threshold rule is computed patient by patient per seed, then
averaged over the 10 seeds (95% interval over seeds).
Output results/headline.csv (read by the report builder), logs/run_headline_<date>.log
"""
import csv
import json
import os
import sys

import numpy as np
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kneecare.agents_tabular import ci95  # noqa: E402
from kneecare.params import ROOT  # noqa: E402

R = os.path.join(ROOT, "results")
LABEL = {"q_learning": "Q-learning", "sarsa": "SARSA", "expected_sarsa": "Expected SARSA", "double_q": "Double Q-learning",
         "dqn": "DQN", "ddqn": "Double DQN", "actor_critic": "Actor-critic (one-step)", "dqn_tabular": "DQN"}


def main():
    rows = []
    plan = json.load(open(os.path.join(R, "planning_summary.json")))
    Js = plan["J_star"]
    rows.append(["tabular", "Value iteration (answer key)", "exact", Js, 0, 0, 0, 1.0, "", "", ""])
    names = {"never": "Never operate", "immediately": "Operate as soon as allowed (KL >= 2)",
             "threshold_KL>=2_band>=2": "Rule: KL >= 2 and pain band >= 2", "observed_OAI": "Observed OAI practice"}
    for r in csv.DictReader(open(os.path.join(R, "baselines.csv"))):
        if r["policy"] in names:
            rows.append(["tabular", names[r["policy"]], "baseline", float(r["J_discounted_QALY"]), 0,
                         float(r["gap_to_optimum"]), 0, float(r["agreement_visit_weighted"]), "", "", ""])
    tcfg = yaml.safe_load(open(os.path.join(ROOT, "configs", "tabular_final.yaml")))
    summ = {r["agent"]: r for r in csv.DictReader(open(os.path.join(R, "tabular_final_summary.csv")))}
    for a in tcfg["algorithms"]:
        gaps = [np.load(os.path.join(ROOT, tcfg["out_dir"], f"{a}_s{s}.npz"))["gap"][-1] for s in tcfg["seeds"]]
        agr = [np.load(os.path.join(ROOT, tcfg["out_dir"], f"{a}_s{s}.npz"))["agree"][-1] for s in tcfg["seeds"]]
        t = [float(np.load(os.path.join(ROOT, tcfg["out_dir"], f"{a}_s{s}_time.npy"))[0]) for s in tcfg["seeds"]]
        mg, hg = ci95(gaps)
        ma, ha = ci95(agr)
        e = summ[LABEL[a]]["median_episodes_to_gap<=0.02"]
        rows.append(["tabular", LABEL[a], "tabular agent, 1M episodes", Js - mg, hg, mg, hg, ma, ha, e, f"{np.mean(t):.0f}"])
    dcfg = yaml.safe_load(open(os.path.join(ROOT, "configs", "deep_final.yaml")))
    D = os.path.join(ROOT, dcfg["out_dir"])
    logs = [json.load(open(os.path.join(D, f"dqn_tabular_s{s}.json"))) for s in dcfg["seeds"]]
    gaps = [L["eval"][-1]["gap"] for L in logs]
    agr = [L["eval"][-1]["agree"] for L in logs]
    mg, hg = ci95(gaps)
    ma, ha = ci95(agr)
    hit = []
    for L in logs:
        h = [st for st, e in zip(L["steps"], L["eval"]) if e["gap"] <= 0.02]
        hit.append(h[0] if h else np.nan)
    e = f"{np.nanmedian(hit):.0f} steps ({int(np.sum(~np.isnan(hit)))}/10)" if np.any(~np.isnan(hit)) else "not reached"
    rows.append(["tabular", "DQN (13 features)", f"deep agent, {dcfg['dqn']['total_steps'] // 1000}k steps", Js - mg, hg, mg, hg, ma, ha,
                 e, f"{np.mean([L['time_s'] for L in logs]):.0f}"])
    # continuous
    ref_files = {"never": "Never operate", "immediately": "Operate as soon as allowed (KL >= 2)",
                 "threshold_KLge2_bandge2": "Rule: KL >= 2 and pain band >= 2",
                 "tabular_pistar_discretised": "Tabular pi* applied to binned pain"}
    Grule = np.load(os.path.join(D, "ref_threshold_KLge2_bandge2_G.npy")).astype(float)
    for f, n in ref_files.items():
        G = np.load(os.path.join(D, f"ref_{f}_G.npy")).astype(float)
        dlt = G - Grule
        h = 1.96 * dlt.std(ddof=1) / np.sqrt(len(dlt)) if f != "threshold_KLge2_bandge2" else 0.0
        rows.append(["continuous", n, "reference", G.mean(), 1.96 * G.std(ddof=1) / np.sqrt(len(G)), dlt.mean(), h, "", "", "", ""])
    for a in ("dqn", "ddqn", "actor_critic"):
        Js_, ds, ts = [], [], []
        for s in dcfg["seeds"]:
            G = np.load(os.path.join(D, f"{a}_s{s}_G.npy")).astype(float)
            Js_.append(G.mean())
            ds.append((G - Grule).mean())
            ts.append(json.load(open(os.path.join(D, f"{a}_s{s}.json")))["time_s"])
        mj, hj = ci95(Js_)
        md, hd = ci95(ds)
        rows.append(["continuous", LABEL[a], f"deep agent, {dcfg['dqn']['total_steps'] // 1000}k steps, 10 seeds", mj, hj, md, hd,
                     "", "", "", f"{np.mean(ts):.0f}"])
    hdr = ["simulator", "policy", "kind", "J_mean", "J_ci95", "gap_or_diff_vs_rule", "gap_ci95", "agreement", "agreement_ci95",
           "median_to_gap_0.02", "train_time_s"]
    with open(os.path.join(R, "headline.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(hdr)
        for r in rows:
            w.writerow([f"{x:.4f}" if isinstance(x, float) else x for x in r])
    for r in rows:
        print(" | ".join(f"{x:.4f}" if isinstance(x, float) else str(x) for x in r))


if __name__ == "__main__":
    main()
