# DECISIONS.md

Format: date | decision | options considered | course source that settled it | how to reverse.
AI assistance is logged at the end (academic integrity, R29).

## Session 0 (2026-12-11)

**D-001 | 2026-12-11 | Python environment.** Use a project venv `.venv` built on the existing
`anaconda3/envs/oai` (Python 3.11, numpy 1.26, pandas 2.2, torch 2.5 CPU use, matplotlib, scipy,
pytest) with `--system-site-packages`, plus `gymnasium 1.4`, `python-docx`, `python-pptx` installed
into the venv only. Options: bare Python 3.14 (no numpy); install into the shared `oai` env (would
change another project's environment). Settled by: working contract (runs on CPU, reproducible);
lowest risk. Reverse: delete `.venv`.

**D-002 | 2026-12-11 | Git.** Local repository only, identity "KneeCare-RL project" (no personal
data), `safe.directory` passed per command (the D: drive does not record ownership; the global Git
config is left untouched). `.gitignore` excludes parquet/SAS files, trial files, course materials,
the venv and checkpoints. No remote (a public remote would be "published in Hamza's name": stop
condition). Settled by: FP Code (Version Control), data rule P9. Reverse: `rm -rf .git`.

**D-003 | 2026-12-11 | MDP notation and form.** MDP tuple <S, A, p, r, gamma> with expected reward
r(s, a), returns G_t, v_pi, q_pi, v*, q*, as in `lectures/3.pdf` slides 8-9, 16, 20-28.
Options: Sutton-Barto four-argument p(s', r | s, a) (slide 8). Both are equivalent (slide 9); the
r(s, a) form is what DP and the matrix Bellman equation (slides 35-36) use. Reverse: notation only.

**D-004 | 2026-12-11 | Age in the state, terminal at death or 95.** Makes the finite-horizon,
non-stationary problem a stationary episodic MDP and the DP backward sweep exact.
Options: time-to-go only (loses mortality by age); infinite horizon (unrealistic).
Source: `lectures/3.pdf` slide 16 (episodic returns), slide 7 (fully observable MDP). Reverse: change
`AGE_MAX` in config.

**D-005 | 2026-12-11 | KL dropped after TKR; revision is an event, not an action; no re-revision.**
Keeps |S| = 1,401 and A(s) small; revision is not an elective choice in practice once failure occurs.
Options: revision as an action (needs a failure state and its costs: unsourced); re-revision (needs a
second hazard: unsourced). Source: PI ("no other treatment action unless supported by a cited
source"). Reverse: add implant status R2 and a second hazard.

**D-006 | 2026-12-11 | Peri-operative mortality mu_op added to the spec** (gap found while checking
the spec): without it, surgery has no safety risk. Source to be retrieved in Session 2. Reverse: set
mu_op = 0 in configs.

**D-007 | 2026-12-11 | Fixed Discrete(2) action space with TKR as a no-op on non-native knees.**
Options: action masking (more code in every agent, DQN needs masked max). Same optimal policy
either way. Source: simplest correct option (decision guide 4). Reverse: env flag `mask_actions`.

**D-008 | 2026-12-11 | Discount gamma = 0.97.** Options: 1.0 (undiscounted QALYs, allowed because
episodes end by 95), 0.95. 3% is the health-economic convention (citation Session 2); gamma is a
*problem* parameter, so it goes to the sensitivity analysis, not the hyperparameter search.
Source: `lectures/3.pdf` slides 17-18 (why discount: "problem specification"). Reverse: config.

**D-009 | 2026-12-11 | KL deduplication.** Use the commons rule of `P1_KNEECAST/protocol.md` 4.2.1:
READPRJ 42 -> 37 (R1); for a *pair* of visits, the first project in precedence 15 -> 37 -> 43 that
supplies both grades (R4, generalised from the V00-V06 pair to every yearly pair); for a single visit,
per-visit precedence 15 -> 37 -> 43 (R5). Read from `kl_long.parquet` (read-only). Options: the
trial run's "project 15 only" (drops later visits read only by 37/43). Reverse: switch the precedence
list in `configs/calibration.yaml`.

## AI-assistance record (academic integrity)

| Date | What AI (Claude, Anthropic) did | What the author must own |
|---|---|---|
| 2026-12-11 | Drafted COURSE_REQUIREMENTS.md, MDP_SPEC.md, folder layout, Git setup | Approve the MDP design; be able to derive every element |
| 2026-12-11 | Wrote and ran the OAI calibration (train only), literature search and DOI checks, parameter derivations | Check every parameter and its source; supply a source for the two flagged disutilities if one exists |
| 2026-12-11 | Wrote the simulator, DP answer key, all agents, tuning, evaluation and sensitivity scripts; ran all experiments | Re-run the pipeline; understand every algorithm and every diagnostic |
| 2026-12-11 | Drafted the report text, figures and slides | Rewrite in own words where needed; verify the clinical statements; own all conclusions |

## Session 1 (2026-12-11)

**D-010 | 2026-12-11 | Monotone KL matrix as base case.** Yearly KL decreases (0.8-5% per row) are
folded into "stay"; raw K kept as a sensitivity case. Evidence: the observed 4-year V00->V06
matrix has no decreases, and K^4 fits it better with the monotone K (max row TV .068 vs .185).
Options: raw K; re-estimate with a constrained MLE. Source: decision guide 4 (simplest correct);
Lecture 3 slide 8 (p defines the dynamics: it must describe the disease, not the reader).
Reverse: `kl_monotone: false` in configs/params_base.yaml.

**D-011 | 2026-12-11 | Pool Phi row 0 (n = 13) with row 1.** Small-cell rule (n < 20).
Options: Dirichlet smoothing; leave as is. Reverse: `phi_pool_small_rows: false`.

**D-012 | 2026-12-11 | TKR = total knee replacement only (V99E?KTLPR = 1).** Partial and
unclassified replacements (49) censor the knee at surgery. Options: any replacement (trial run).
The action in the MDP is a *total* replacement, so its outcomes must come from total replacements.
Reverse: `tkr_total_only: false` in configs/calibration.yaml.

**D-013 | 2026-12-11 | Yearly pairs from real visit dates 6-18 months apart, WOMAC chain without the
18/30-month half-year visits.** Each calendar year contributes once; pairs that bridge a missed visit
are dropped rather than treated as one year. Reverse: config `womac_chain`, `yearly_gap_years`.

**D-014 | 2026-12-11 | Start distribution stored by 5-year age band**, age uniform within band; MVN
moments without minima/maxima. Reason: data rule (no value that identifies one subject leaves the PC).

## Session 2 (2026-12-11)

**D-015 | 2026-12-11 | Utility u(b) by applying a published WOMAC->EQ-5D map to OAI train baseline knees.**
Base Barton 2008 Model E (UK tariff, uses WOMAC total, age, sex; formula verified in the paper's
Appendix 1); scenario Xie 2010 (coefficients from Kiadaliri 2016). Options: a single published
utility per severity class (none found per WOMAC pain band); Losina 2009 pre/post-TKA utilities
(0.690 / 0.835, by function class not pain band). The map keeps utility on the same pain bands as the
state. Reverse: `utility.values` in configs/params_base.yaml.

**D-016 | 2026-12-11 | mu_op = 0.0063 (Losina 2009, US Medicare overall),** range 0.0020 (Hunt 2014,
NJR 2011) to 0.0114 (Losina high-risk). Options: Hunt's UK value as base (younger, more recent,
but non-US). US source chosen because OAI and the life table are US.

**D-017 | 2026-12-11 | Revision hazard by current-age band calibrated to Bayliss 2017 lifetime risks**
(`code/calibrate_revision.py`). Options: one constant hazard (Bayliss 10-year 3.9% -> 0.004/yr) -
loses the age effect that drives the timing question; Losina failure rates (failure, not revision).
Internal check: implied 10-year revision from age 70 = 3.5% vs reported 3.9%.

**D-018 | 2026-12-11 | delta_TKR = 0.05 and delta_rev = 0.10 QALY are UNSOURCED fallbacks.** Searched
PubMed and the web (Losina 2009 full text, cost-utility reviews); no retrievable source gave a
one-time QALY loss. Project rule: flag, use a documented fallback, test the range (0-0.10, 0-0.20)
in Session 7. Reverse: replace with a sourced value in params_base.yaml.

**D-019 | 2026-12-11 | Mortality = US 2021 total-population life table** (sex-combined; OAI is a US
cohort, 58% female). Values parsed from the NVSR PDF Table 1. Option: SSA period table by sex
(needs a sex mix). 2021 includes COVID-19 excess mortality: multiplier range 0.85-1.15.

**D-020 | 2026-12-11 | Scite verification unavailable (no plan); DOIs checked against Crossref by
`code/check_dois.py`, PubMed metadata and the arXiv API instead.**

## Session 3 (2026-12-11)

**D-021 | 2026-12-11 | TKR only on native knees with KL >= 2 (logged change to the frozen spec).**
First value-iteration run operated on KL 0-1 knees with severe pain. Pre-operative KL of the 459
train TKRs: KL0 6, KL1 15, KL2 98, KL3 161, KL4 168, unknown 11, so the post-operative pain table
Phi is not informed by KL 0-1 surgery. Options: keep the action and report the artefact; add a KL
term to Phi (cells too small); restrict the action (chosen). Course source: Lecture 3 (3.pdf),
A(s) may depend on s; guideline "problem formulation" criterion. Reverse: tkr_min_kl: 0 in
configs/params_base.yaml.

**D-022 | 2026-12-11 | Continuous pain uses a two-part (hurdle) model.** Clipped-normal regressions
gave next-year P(w = 0) = 0.18 against 0.50 in OAI, and start band shares far from OAI. Options:
Tobit model (not available in numpy without writing an optimiser), bootstrap of residuals,
two-part model (logistic IRLS + OLS, chosen: simple, transparent, standard for zero-inflated
outcomes). After the change: start band shares sim .442/.328/.199/.032 vs OAI .446/.350/.151/.053;
pain-free share in the first four simulated years .445 vs .502 observed. Residual gap accepted and
stated as a limit. Course source: none needed (calibration choice); guideline "dynamics".
Reverse: point env_continuous.py back at the plain regressions.

**D-023 | 2026-12-11 | Answer key = value iteration, checked by policy iteration.** Both converge to
the same v* (max difference 9e-15) and identical pi*. Source: Lecture 3 (3.pdf) DP slides.

## Session 4 (2026-12-11)

**D-024 | 2026-12-11 | Tabular agent defaults: epsilon_k = max(0.1, 1/(1 + k/500)), alpha = 1/N(s,a)^0.6,
Q initialised to 0, 1,000,000 episodes (about 22 million steps) per run, 10 seeds, same for all four.**
Probes (one seed, logged in this chat, not reportable): alpha = 1/N left Q biased by about -4 QALY
after 300k episodes (early bootstrapped targets from zero-initialised tables are never forgotten:
the "sample average" step size suits stationary targets only, S&B 2.5); a GLIE schedule with no
floor stopped exploring before late-life native states were learned (agreement about 0.35).
Options considered: alpha = 1/N, harmonic c/(c+N), constant 0.05, 1/N^0.6 (chosen: Robbins-Monro
conditions hold, smallest bias in the probes); exploration floor 0, 0.05, 0.1 (chosen), 0.2.
With a floor the schedule is not GLIE, so SARSA and Expected SARSA learn q of the 10%-exploring
policy, not q*: this is reported as the on-policy effect, not hidden. Course source: 6.pdf slides
12 (GLIE), 25 (Robbins-Monro step sizes). Full grid in Session 6. Reverse: configs/tabular.yaml.

**D-025 | 2026-12-11 | Policy-gradient agent = one-step actor-critic (9.pdf slide 40), 16 synchronous
environment copies per update, entropy bonus 0.01.** Options: REINFORCE with learned baseline
(9.pdf slides 23-26, 38) - Monte Carlo returns over up to 50 yearly steps have high variance and
the action gaps are around 0.04 QALY; actor-critic bootstraps (slide 38: "minimise variance further
by bootstrapping"), and the lecture gives its pseudocode. Baseline on/off is a Session 6 factor.

**D-026 | 2026-12-11 | Deep agents: MLP 2x64 ReLU, Adam, Huber loss, gradient-norm clip 10, legal-action
mask (TKR only on native KL >= 2), 300,000 environment steps per run for every deep agent.**
Evaluation on the continuous simulator by Monte Carlo on fixed simulated patients (common random
numbers, seeds 10^6 + i): 1,000 at checkpoints, 20,000 at the end. Course source: 7.pdf slides
60-62, 10.pdf slides 19-23.

## Session 6 (2026-12-11)

**D-027 | 2026-12-11 | Tuning protocol, fixed before running.** Tabular: full grid alpha {constant 0.05,
1/N^0.6, 1/N^0.8} x exploration floor {0.05, 0.1, 0.2} x agent discount {0.95, 0.97, 0.99} x
initial Q {0, 20 = optimistic} = 54 settings, 5 seeds each, 300k episodes per run (same for all four
agents; evaluation always at the true gamma = 0.97). Deep: random search, 10 settings sampled once
with a fixed seed, 5 seeds each, 150k steps per run; DQN and Double DQN share the same 10 settings;
actor-critic searches learning rates, baseline on/off, entropy bonus and width. Selection: lowest
mean final value gap (tabular; ties within 0.0005 QALY by agreement) or highest mean Monte Carlo value
on 2,000 fixed patients (deep). The selected settings are re-run with 10 fresh seeds at the full
Session 4/5 budget for the headline comparison. Run seeds are disjoint (search 10000+/20000+, final
50000+). Course source: guideline "thorough hyperparameter exploration"; grid for small discrete
spaces and random search for larger continuous ones (Bergstra and Bengio 2012 is not cited: not
retrieved). Reverse: configs/hparam_*.yaml.

## Session 7 (2026-12-11)

**D-028 | 2026-12-11 | gamma = 1 made solvable by removing the dagger self-loop in the linear solves**
(planning.py). Values and visitation are unchanged for gamma < 1 (tests pass). Needed for the gamma
range 0.95-1.00 in the sensitivity analysis.

## D-029 (2026-12-11) Final deep runs, report and slides
- Decision: re-run the deep agents with the settings selected by the random search, 10 fresh seeds (offset 50000),
  300k steps; report them against the rule on the same 20,000 patients (paired differences). Build the report with
  python-docx and the slides with python-pptx (no Node runtime on the PC); render with Word/PowerPoint for checks.
  Keep *.pt checkpoints and per-patient MC returns out of Git (regenerated by run_deep.py).
- Options: report default-setting runs (rejected: tuning protocol requires selected settings); pptxgenjs (not
  installed).
- Source: final_project.pdf (Depth of Exploration: hyperparameter tuning, evaluation metrics; Written Report format).
- Reverse: edit configs/deep_final.yaml and re-run; remove the two .gitignore lines.
