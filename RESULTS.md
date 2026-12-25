# RESULTS.md

Every reportable number, with the script, config and log that produced it. The report cites only
numbers listed here. A number without a run log does not exist.

| ID | Date | Quantity | Value | Script | Config | Log |
|---|---|---|---|---|---|---|
| C-01 | 2026-12-11 | Train participants / eligible knees / pre-baseline TKR excluded | 2,656 / 5,283 / 29 | code/calibrate_oai.py | configs/calibration.yaml | logs/calibrate_oai_2026-12-11.log |
| C-02 | 2026-12-11 | Post-baseline total TKR knees / partial or unclassified | 459 / 49 | same | same | same |
| C-03 | 2026-12-11 | Yearly KL pairs (project 15 / 37 / 43) | 16,150 (16,071 / 70 / 9) | same | same | same |
| C-04 | 2026-12-11 | Yearly KL 3->4 probability (raw) | 163/2,242 = 0.073 | same | same | data_agg/kl_yearly_counts.csv |
| C-05 | 2026-12-11 | K^4 vs observed 4-yr, TV distance by row, raw K | .023 .075 .062 .087 .185 | same | same | data_agg/calibration_summary.json |
| C-06 | 2026-12-11 | K^4 vs observed 4-yr, TV distance by row, monotone K | .024 .053 .037 .068 .000 | inline check, reproduced in Session 3 tests | - | this file, Session 3 re-run |
| C-07 | 2026-12-11 | Yearly native pain pairs by KL 0-4 | 13,493 / 6,307 / 8,949 / 4,409 / 1,223 | code/calibrate_oai.py | configs/calibration.yaml | data_agg/pain_yearly_by_kl_counts.csv |
| C-08 | 2026-12-11 | Pre-op -> first post-op pairs (row n by pre-op band) | 288 (13 / 75 / 137 / 63) | same | same | data_agg/pain_postop_first_counts.csv |
| C-09 | 2026-12-11 | Post-op yearly pairs | 747 | same | same | data_agg/pain_postop_yearly_counts.csv |
| C-10 | 2026-12-11 | Observed yearly TKR events / at-risk intervals | 188 / 34,569 | same | same | data_agg/tkr_observed_by_kl_band.csv |
| C-11 | 2026-12-11 | Observed yearly TKR prob., KL 4 band 3 / KL 4 band 2 / KL 3 band 3 | .203 / .095 / .036 | same | same | same |
| C-12 | 2026-12-11 | Native yearly pain regression: coef on w, residual SD, R^2, n | .628, 2.27, .45, 34,335 | same | same | data_agg/regression_continuous.json |
| C-13 | 2026-12-11 | Start distribution knees (ages 45-79) | 4,947 | same | same | data_agg/start_dist_tabular.csv |
| L-01 | 2026-12-11 | u(b) Barton map on OAI train V00, b = 0..3 (n) | .768 (2,321) / .746 (1,825) / .649 (811) / .439 (297) | code/utility_by_band.py | configs/calibration.yaml | logs/utility_by_band_2026-12-11.log |
| L-02 | 2026-12-11 | u(b) Xie map (scenario) | .830 / .803 / .755 / .695 | same | same | same |
| L-03 | 2026-12-11 | Revision hazard per year, age <60 / 60-69 / >=70 | .0219 / .0128 / .0036 | code/calibrate_revision.py | data_lit/us_lifetable_2021_total_qx.csv | logs/calibrate_revision_2026-12-11.log |
| L-04 | 2026-12-11 | Implied 10-yr revision from age 70 (check vs Bayliss 3.9%) | 3.5% | same | same | same |
| S-01 | 2026-12-11 | Optimal discounted QALYs from d0, J* | 11.1770 | code/run_planning.py | configs/params_base.yaml | logs/run_planning_2026-12-11.log |
| S-02 | 2026-12-11 | VI sweeps / PI iterations / max abs difference of v | 51 / 5 / 9e-15 | same | same | same |
| S-03 | 2026-12-11 | pi*: native states operated / share of native visits operated | 360 / 4.7% | same | same | results/planning_summary.json |
| S-04 | 2026-12-11 | Gap to optimum: never / immediately / observed OAI pattern | 0.170 / 0.022 / 0.114 | same | same | results/baselines.csv |
| S-05 | 2026-12-11 | Best threshold rule KL>=2 & band>=2: gap / visit-weighted agreement | 0.0069 / 0.874 | same | same | results/baselines.csv |
| S-06 | 2026-12-11 | Share of native visits operated by observed OAI pattern | 0.9% | same | same | results/baselines.csv |
| S-07 | 2026-12-11 | Continuous sim start band shares (OAI .446/.350/.151/.053) | .442 / .328 / .199 / .032 | inline check | configs/params_base.yaml | logs/continuous_check_2026-12-11.log |
| S-08 | 2026-12-11 | Continuous sim pain-free share, first 4 years (OAI .502) | .445 | inline check | same | same |
| S-09 | 2026-12-11 | Continuous never-policy MC return (4,000 episodes, 95% CI) | 11.10 +- 0.14 | inline check | same | same |
| S-10 | 2026-12-11 | Largest q(s,TKR)-q(s,wait) over ages, KL4 band 3 / KL3 band 3 / KL2 band 3 | 0.152 / 0.139 / 0.112 QALY | code/run_planning.py | configs/params_base.yaml | logs/run_planning_2026-12-11.log |
| T-01 | 2026-12-11 | Final value gap J* - J(greedy), QL / SARSA / ESARSA / DoubleQ (mean +- 95% CI, 10 seeds, 1M episodes) | .0189+-.0014 / .0198+-.0012 / .0193+-.0014 / .0220+-.0004 | code/run_tabular.py | configs/tabular.yaml | logs/run_tabular_2026-12-11.log, results/tabular_summary.csv |
| T-02 | 2026-12-11 | Final d*-weighted agreement with pi*, same order | .768+-.026 / .648+-.037 / .683+-.029 / .309+-.022 | same | same | same |
| T-03 | 2026-12-11 | Agreement on decisive states (abs q* action gap >= 0.05), same order | .902 / .758 / .798 / .312 | same | same | same |
| T-04 | 2026-12-11 | Median episodes to value gap <= 0.02 (seeds reaching) | 310k (10/10) / 480k (9/10) / 560k (10/10) / 760k (1/10) | same | same | same |
| T-05 | 2026-12-11 | Cumulative regret of the behaviour policy over 1M episodes (QALY, all agents) | about 24,000 (0.024 per episode) | same | same | same |
| T-06 | 2026-12-11 | d*-weighted bias of final Q (wait / TKR), QL / SARSA / ESARSA / DoubleQ | -.037/-.079, -.099/-.088, -.083/-.089, -.223/-.046 | code/tabular_bias.py | configs/tabular.yaml | logs/tabular_bias_diagnosis_2026-12-11.log |
| T-07 | 2026-12-11 | d*-weighted quantiles (10/50/90%) of abs q*(TKR) - q*(wait) on decision states | .009 / .037 / .091 QALY | code/action_gaps.py | configs/params_base.yaml | logs/action_gaps_2026-12-11.log |
| D-01 | 2026-12-11 | Continuous sim, MC value on 20,000 patients (95% CI): never / immediately / rule KL>=2&band>=2 / tabular pi* discretised | 11.089+-.062 / 11.220+-.063 / 11.256+-.063 / 11.220+-.063 | code/run_deep.py | configs/deep.yaml | logs/run_deep_2026-12-11.log, results/deep_references.csv |
| D-02 | 2026-12-11 | Continuous sim, final value of greedy policy over 10 seeds (mean +- 95% CI across seeds): DQN / Double DQN / actor-critic | 11.162+-.043 / 11.206+-.032 / 11.142+-.048 | same | same | results/deep_summary.csv |
| D-03 | 2026-12-11 | Same, difference from the best rule (same 20,000 patients) | -.094 / -.051 / -.115 | same | same | same |
| D-04 | 2026-12-11 | Actor-critic final greedy policies: seeds collapsing to "never" / to "operate whenever allowed" | 6 / 4 (of 10) | same | same | logs/run_deep_2026-12-11.log, logs/ac_collapse_check_2026-12-11.log |
| D-05 | 2026-12-11 | DQN on the tabular simulator (300k steps): value gap, agreement (mean +- 95% CI); seeds with gap < 0.01 | .032+-.032, .763+-.162; 5/10 | same | same | same |
| V-01 | 2026-12-11 | One-way sensitivity: share of native-knee years pi* operates, base / range over all scenarios | .047 / .033 (utility gaps x0.5) to .056 (d_TKR 0) | code/run_sensitivity.py | configs/params_ranges.yaml | logs/run_sensitivity_2026-12-11.log, results/sensitivity_oneway.csv |
| V-02 | 2026-12-11 | Agreement of scenario pi* with base pi* (d*-weighted), lowest three | .917 (d_TKR 0) / .917 (utility gaps x0.5) / .933 (utility gaps x1.5, d_rev 0, mu_op .002) | same | same | same |
| V-03 | 2026-12-11 | Largest loss from using the base pi* when a scenario is true | .0032 QALY (utility gaps x0.5); all others <= .0028 | same | same | same |
| V-04 | 2026-12-11 | Two-way d_TKR 0-0.20 x revision x0.5-2: share operated range; KL3 lowest operated band at age 75 | .032-.057; band 1-4 up to d_TKR .125, band 5-9 from .15 | same | same | results/sensitivity_twoway.csv |
| V-05 | 2026-12-11 | KL 2 operating threshold (lowest band, ages 55/65/75/85), base vs d_TKR 0 vs d_TKR .10 | 10-20,10-20,5-9,5-9 / 5-9,5-9,5-9,1-4 / 10-20 at all four ages | same | same | results/sensitivity_thresholds.csv |
| H-01 | 2026-12-11 | Tabular grid selection (alpha, eps floor, agent gamma, Q0): QL / SARSA / ESARSA / DoubleQ | 1/N^0.8, .2, .95, 0 / same / same / 1/N^0.6, .2, .95, 0 | code/run_hparam_tabular.py | configs/hparam_tabular.yaml | logs/run_hparam_tabular_2026-12-11.log, results/hparam_tabular_selected.csv |
| H-02 | 2026-12-11 | Grid marginal effect of optimistic Q0 = 20 vs 0 on mean gap (all agents) | Q0=0 / Q0=20: QL .023/.067, SARSA .023/.056, ESARSA .023/.057, DoubleQ .024/.044 | same | same | logs/hparam_qinit_marginal_2026-12-11.log |
| F-01 | 2026-12-11 | FINAL tabular (selected settings, 10 fresh seeds, 1M episodes): value gap QL / SARSA / ESARSA / DoubleQ | .0100+-.0006 / .0132+-.0013 / .0133+-.0008 / .0194+-.0005 | code/run_tabular.py configs/tabular_final.yaml | configs/tabular_final.yaml | logs/run_tabular_final_2026-12-11.log, results/tabular_final_summary.csv |
| F-02 | 2026-12-11 | FINAL tabular agreement with pi* (d*-weighted), same order | .853+-.018 / .688+-.020 / .691+-.017 / .452+-.025 | same | same | same |
| F-03 | 2026-12-11 | FINAL agreement on decisive states, same order | .966 / .882 / .895 / .566 | same | same | same |
| F-04 | 2026-12-11 | FINAL median episodes to gap <= 0.02 QALY, same order | 180k / 290k / 240k / 470k (all 10/10) | same | same | same |
| F-05 | 2026-12-11 | Episodes until greedy policy reaches 99% of J* (all four agents, 10/10 seeds) | <= 250 (first checkpoint; never-operate is already 98.5%) | code/run_early.py | configs/tabular_final.yaml | logs/run_early_2026-12-11.log, results/early_learning.csv |
| P-01 | 2026-12-11 | pi* operates (d*-weighted share of years) vs OAI yearly TKR prob., KL4 band 3 / KL3 band 3 / KL2 band 3 / KL3 band 1 | .999 vs .203 / .999 vs .036 / .999 vs .009 / .993 vs .011 | code/run_policy_maps.py | configs/params_base.yaml | logs/run_policy_maps_2026-12-11.log, results/oai_vs_optimal.csv |
| P-02 | 2026-12-11 | Final Q-learning disagreement with pi* by KL (d*-weighted, operate-where-pi*-waits / wait-where-pi*-operates), KL 3 age 60-69 | .113 / .197 | same | configs/tabular_final.yaml | results/policy_disagreement.csv |
| B-01 | 2026-12-11 | Parametric bootstrap of OAI tables, 20 replicates: J* mean [2.5%, 97.5%] | 11.172 [11.145, 11.214] | code/run_bootstrap.py | configs/params_base.yaml, configs/tabular_final.yaml | logs/run_bootstrap_2026-12-11.log, results/bootstrap.csv |
| B-02 | 2026-12-11 | Agreement of replicate pi* with base pi* (base d*-weighted) | .932 [.771, .988] | same | same | same |
| B-03 | 2026-12-11 | Share of native-knee years operated by replicate pi* | .046 [.033, .063] | same | same | same |
| B-04 | 2026-12-11 | Tuned Q-learning retrained on each replicate: value gap / agreement with replicate pi* | .0096 [.0065, .0154] / .856 [.721, .907] | same | same | same |
| F-06 | 2026-12-11 | Seeds reaching value gap <= 0.01 QALY within 1M episodes (median episodes): QL / SARSA / ESARSA / DoubleQ | 6/10 (700k) / 0/10 / 0/10 / 0/10 | code/gap_thresholds.py | configs/tabular_final.yaml | logs/gap_thresholds_2026-12-11.log |
| H-03 | 2026-12-11 | Deep random search, selected setting mean MC value (SD over 5 seeds), 150k steps: DQN / Double DQN / actor-critic | 11.174 (.085) / 11.159 (.036) / 11.128 (.049); actor-critic selected baseline OFF, entropy .05 | code/run_hparam_deep.py | configs/hparam_deep.yaml | logs/run_hparam_deep_2026-12-11.log, results/hparam_deep_settings.csv |
| H-04 | 2026-12-11 | Actor-critic search settings whose 5 seeds all collapsed to "never operate" (MC value 11.054, SD 0) | 4 of 10 | same | same | same |
| F-07 | 2026-12-11 | FINAL cumulative regret of the behaviour policy over 1M episodes (thousand QALY, mean +- 95% CI): QL / SARSA / ESARSA / DoubleQ | 18.5+-3.4 / 18.5+-3.2 / 18.9+-3.7 / 23.0+-2.7 | code/run_tabular.py configs/tabular_final.yaml | configs/tabular_final.yaml | results/tabular_final_summary.csv, figures/tabular_final_regret.png |
| S-11 | 2026-12-11 | pi* lowest operated pain band by age: KL2 band 3 (45-67), band >=2 (68-90), band 3 (91-93); KL3 band >=1 (45-90); KL4 band >=1 (45-91); none at 94 | see value | code/run_planning.py | configs/params_base.yaml | results/planning_summary.json |
| D-06 | 2026-12-11 | FINAL continuous MC value, 20,000 patients, 10 fresh seeds, mean +- 95% CI: DQN / Double DQN / actor-critic | 11.182+-.032 / 11.195+-.032 / 11.173+-.042 | code/run_deep.py configs/deep_final.yaml | configs/deep_final.yaml | logs/run_deep_final_2026-12-11.log, results/headline.csv |
| D-07 | 2026-12-11 | FINAL paired difference vs rule KL>=2 & band>=2 (11.256) on the same patients: DQN / Double DQN / actor-critic / tabular pi* binned / never / as soon as allowed | -.074 / -.061 / -.083 / -.036 / -.167 / -.036 | code/run_headline.py | configs/deep_final.yaml | logs/run_headline_2026-12-11.log, results/headline.csv |
| D-08 | 2026-12-11 | FINAL actor-critic seeds collapsed to a degenerate policy (always operate as soon as allowed: 4; never: 2) | 6 of 10 | same | same | logs/run_deep_final_2026-12-11.log |
| D-09 | 2026-12-11 | FINAL DQN on the tabular simulator (13 features): gap / agreement, mean +- 95% CI | .063+-.032 / .822+-.124 (best seed gap .004) | code/run_deep.py configs/deep_final.yaml | configs/deep_final.yaml | logs/run_deep_final_2026-12-11.log |
| D-10 | 2026-12-11 | FINAL training time per seed (s): DQN / Double DQN / actor-critic / tabular Q-learning (1M episodes) | 96 / 105 / 40 / 25 | code/run_headline.py | - | results/headline.csv |
| F-08 | 2026-12-11 | FINAL share of decision states with the wrong greedy action, states visited 1-9 times vs >=10,000 times: QL / SARSA / ESARSA / DoubleQ | .57 vs .05 / .60 vs .18 / .63 vs .19 / .56 vs .38 | code/run_tabular.py --summary configs/tabular_final.yaml | configs/tabular_final.yaml | results/tabular_final_visits_vs_error.csv |
