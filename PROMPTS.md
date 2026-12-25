# KneeCare-RL session prompts

Autopilot runs these in order, Session 0 through Session 9, until the presentation is ready.
Follow the AUTOPILOT rules in the project instructions. The course material in
`course_materials\` is the main guide, weighed with judgement; only the grading guideline's hard
requirements are fixed. Every session ends with: STATE.md / DECISIONS.md / RESULTS.md updated,
a compliance check against COURSE_REQUIREMENTS.md, and three examiner questions with answers.

## Session 0: setup and frozen specification
Read course_materials\final_project.pdf, course_structure.pdf and README.txt, and the lecture
decks for lessons 1 and 3. Write COURSE_REQUIREMENTS.md: every requirement and graded criterion
as a numbered checklist, each with its source section.
Create the folder layout from the project instructions inside D:\OAI\RL_COURSE_KNEECARE\ (the
course_materials folder, this file and two trial_* files from 11 Dec 2026 are already there; keep
them), initialise a local Git repository with a .gitignore that excludes every OAI-derived
subject-level file, and write README.md, STATE.md, DECISIONS.md, RESULTS.md and GLOSSARY.md.
Then write MDP_SPEC.md: the full formal specification (state space, action space, reward,
transition structure, terminal states, discount, start-state distribution, the tabular and the
continuous version) in the notation of the course lectures, with a table of every parameter:
symbol, meaning, source (OAI or literature) and status.
Check the specification against COURSE_REQUIREMENTS.md, fix any gap, mark it FROZEN with the
date, and explain each element in plain words.

## Session 1: calibrate the dynamics on OAI
Estimate the OAI-derived parameters of MDP_SPEC.md, on the TRAIN partition only.
Write code\calibrate_oai.py (plain csv + numpy is fine) that produces aggregate tables in data_agg\:
(a) yearly KL transition matrix, native knees, using the commons KL labels and their documented
    deduplication rule (check kl_long.parquet and VARIABLES.md; do not re-invent the rule);
(b) yearly WOMAC pain-band transition matrices by KL grade, native knees;
(c) pain band at the first visit at least 6 months after TKR, by last pre-operative band;
(d) yearly pain-band transitions after TKR;
(e) observed yearly TKR probability by KL and pain band;
(f) for the continuous version: a regression of next-year WOMAC pain on current pain, KL, age
    and BMI with residual spread.
Use real visit dates, not nominal months. Exclude knees replaced before baseline. Report the
count behind every cell and flag cells under 20. Compare with the trial run of 11 Dec 2026
(trial_oai_transitions_train_2026-12-11.json: 2,656 participants, 5,312 knees, 508 post-baseline
TKR knees, yearly KL 3->4 about 7%; that trial used reading project 15 only and nominal visit
months); explain any difference instead of accepting either number.
Validate: the yearly KL matrix raised to the 4th power against the observed 4-year transitions.
Save tables as CSV plus a short CALIBRATION.md. No subject-level rows in outputs or chat.

## Session 2: literature parameters
Fill the non-OAI parameters of MDP_SPEC.md from published sources: health utility for each WOMAC
pain band, one-time disutility of TKR surgery and recovery, annual revision hazard by age at
surgery, disutility of revision, and age-specific annual mortality (a national life table).
For each parameter give a base value, a plausible low-high range for sensitivity analysis, and a
reference that you retrieved and DOI-checked. Also collect 6-10 references for the report:
Markov models of TKR timing, RL in healthcare decision problems, the Oulu active-sensing RL paper
on OAI (arXiv 2408.02349), Sutton and Barto, DQN, Double Q-learning, policy gradients.
Write configs\params_base.yaml, configs\params_ranges.yaml and report\references.bib.
Mark any value you could not source as UNSOURCED, use the documented fallback, and flag it.
Do not guess silently.

## Session 3: the simulator and the answer key
Build the simulator from data_agg\ and configs\params_base.yaml.
- code\kneecare\env_tabular.py: Gymnasium environment for the tabular MDP, plus a function that
  returns the full transition and reward arrays.
- code\kneecare\env_continuous.py: Gymnasium environment for the continuous version.
- code\kneecare\planning.py: value iteration and policy iteration on the tabular arrays, exact
  policy evaluation for any deterministic or stochastic policy.
- tests\: probabilities sum to one, no action possible after death, TKR only on native knees,
  simulator rollouts match the exact policy evaluation within Monte Carlo error.
Run value iteration, save the optimal policy and values, and produce figures: policy maps (age by
pain band for each KL grade) and the QALY gain of operating now versus waiting.
Evaluate the baselines exactly: never, immediately, threshold rules, observed OAI practice.
Explain what the optimal policy says clinically and whether it is plausible.

## Session 4: tabular agents
Read the lecture decks for lessons 4 and 5 first. Implement from scratch, in
code\kneecare\agents_tabular.py, with one shared training loop: Q-learning, SARSA, Expected SARSA
and Double Q-learning, with epsilon-greedy exploration and configurable schedules for epsilon and
the learning rate. Run each with 10 seeds at a sensible default. For every run log, at fixed
intervals: exact value of the greedy policy, gap to the optimum, and agreement with the optimal
action weighted by how often the optimal policy visits each state.
Produce learning curves with 95% bands and one table. Explain why the algorithms differ here
(on-policy versus off-policy, maximisation bias, constant versus decaying step size) and why
rarely visited states stay unlearned.

## Session 5: deep and policy-gradient agents
Read the lecture decks on function approximation, deep RL and policy gradients first.
Implement in code\kneecare\agents_deep.py (PyTorch, CPU): a DQN with replay buffer and target
network, a Double-DQN switch, and one policy-gradient agent (REINFORCE with a learned baseline,
or a one-step actor-critic; choose by what the course lectures emphasise and log why).
Train all on the continuous environment, and the DQN also on the tabular one as a sanity check
against the answer key. 10 seeds each. For the continuous version, where no exact optimum
exists, use as references: the tabular optimal policy applied after discretisation, the best
threshold rule, and Monte Carlo evaluation with 95% intervals over many simulated patients.
Show learning curves and say plainly whether the deep agents beat, match or lose to the tabular
ones and why (the deadly triad, sample efficiency, variance of policy gradients).

## Session 6: hyperparameter study
Run the hyperparameter exploration the guideline asks for, with the same budget per agent.
Tabular: learning rate (constant values and decaying), epsilon schedule, discount factor,
optimistic initialisation. DQN: learning rate, batch size, target-update period, buffer size,
network width. Policy gradient: learning rates, baseline on or off, entropy bonus.
Use a grid for the tabular agents and a random search for the deep ones, 5 seeds per setting,
resumable, with every run logged. Produce one sensitivity figure per agent and one table of the
selected settings. Re-run the final settings with 10 fresh seeds for the headline comparison.

## Session 7: evaluation and sensitivity analysis
(1) Headline table: every agent and every baseline, with mean discounted QALYs and 95%
    interval, gap to optimum, episodes needed to reach 99% of optimum, training time.
(2) Policy maps of the optimal policy and of the best learned agent side by side, and where
    they disagree, weighted by state visitation.
(3) Comparison with observed OAI practice: where the learned policy operates earlier or later.
(4) One-way sensitivity on every literature parameter over its range, and a two-way analysis of
    surgery disutility against revision hazard: how the operating threshold moves with age.
(5) Robustness: retrain the best tabular agent on a simulator whose OAI transition tables are
    resampled from their counts (parametric bootstrap) and report how stable the policy is.
Write a one-page RESULTS_SUMMARY.md in plain language with the limits stated honestly.

## Session 8: the report
Write the report as a Word file in report\, following the guideline exactly: 8-20 pages
excluding references (aim for 13-15), Arial 12, 1.5 line spacing, one-inch margins.
Sections: Project overview; Problem formulation (states, actions, rewards, dynamics, objective,
with the MDP diagram and parameter table); Data and environment (OAI calibration, literature
parameters); Methodology (algorithms and why each was chosen, implementation, tuning protocol);
Results; Discussion (comparison with existing work, limitations, practical impact); Conclusion;
References; a short reproducibility appendix and the OAI acknowledgement.
Use only numbers from RESULTS.md and only references from references.bib. Use the course's
terminology. Then review the report as a strict grader against COURSE_REQUIREMENTS.md, list
every weakness, fix them, and list the five sentences Hamza should double-check clinically.

## Session 9: presentation and defence
Build the 15-minute presentation in slides\ (about 12 slides): the clinical question, the MDP
in one picture, how OAI calibrates it, the agents, the headline result, the policy map,
sensitivity, limits, and one take-home line. One idea per slide, large figures.
Write speaker notes as full sentences to rehearse, timed to 13 minutes.
Write DEFENCE.md: the 25 most likely questions from an RL lecturer, each with a 3-sentence
answer and the lecture it relates to, including "why RL when value iteration solves it",
"why not learn directly from the OAI records", "on-policy versus off-policy here" and "what
would change the policy". Finish with the final README (how to reproduce every figure with one
command), a clean Git history, and a last compliance check table.
Autopilot ends here: report, code and presentation ready for Hamza to review and submit.
