# MDP_SPEC.md - KneeCare-RL formal specification

**Status: FROZEN 2026-12-11 (Session 0); parameter status column updated Session 2.** Any later change is a logged decision in DECISIONS.md
(rule 1 of the scientific rules). Parameter *values* are filled in Sessions 1-2; the *structure*
below is frozen.

Notation follows the course decks (Lecture 3 = `lectures/3.pdf`, MDP and DP, slides 8-9, 16, 20-28;
Lecture 1 = `lectures/1.pdf`, slides 21-25, 46-47), which follow Sutton and Barto (2018), ch. 3-4.

## 1. The decision problem in one paragraph

One knee of one patient with or without knee osteoarthritis (OA) is followed once a year from a start
age until death or age 95. Each year the decision maker either waits or performs a total knee
replacement (TKR) on a native knee. Osteoarthritis worsens on X-ray (Kellgren-Lawrence grade, KL),
pain moves up and down, the patient may die, and a replaced knee may need revision. The goal is the
largest expected discounted number of quality-adjusted life years (QALYs) for that knee.

## 2. The MDP tuple M = <S, A, p, r, gamma> (Lecture 3, slide 9)

### 2.1 State space S (tabular version)

A state is s = (a, k, b, m):

| Component | Symbol | Values | Meaning |
|---|---|---|---|
| Age | a | integers 45, 46, ..., 94 (50 values) | patient age in completed years at the start of the year |
| KL grade | k | 0, 1, 2, 3, 4 | radiographic OA severity of the native knee; **not defined after TKR** |
| Pain band | b | 0, 1, 2, 3 | WOMAC knee pain (0-20): 0 = 0; 1 = 1-4; 2 = 5-9; 3 = 10-20 |
| Implant status | m | N (native), P (primary TKR), R (revised) | |

    S_N = {(a, k, b, N)}          50 x 5 x 4 = 1000 states
    S_P = {(a, b, P)}             50 x 4     =  200 states   (KL dropped: the joint is replaced)
    S_R = {(a, b, R)}             50 x 4     =  200 states
    S   = S_N U S_P U S_R U {dagger}                  |S| = 1401

`dagger` is a single absorbing terminal state (death, or the end of the horizon at age 95). Its value is
0 by definition. Episodes are therefore finite (episodic task, Lecture 3 slide 16), at most 50 steps.

Markov property (Lecture 3 slide 10): we *assume* that (a, k, b, m) carries all that matters for the
next year. Known violations, stated as limits: pain history beyond one year, time since surgery and
age at surgery are not in the state (see sections 3.4 and 7).

### 2.2 Action space A(s)

AMENDED 2026-12-11 (D-021): TKR is offered only on native knees with KL >= 2 (tkr_min_kl in
params_base.yaml). On KL 0-1 action 1 is a no-op, like on implanted knees. Reason: only 21 of 459
OAI train TKRs were done on KL 0-1 knees, so post-operative pain there is extrapolated, and
radiographic OA is the accepted indication for TKR.

    A(s) = {0 = wait, 1 = TKR}   if m = N
    A(s) = {0 = wait}            if m in {P, R}

Implementation note (Gymnasium needs one fixed action set): the environment exposes Discrete(2)
everywhere; in a non-native state action 1 is **identical to action 0** (a no-op), so q(s, 0) = q(s, 1)
there. Agreement metrics are computed on native states only. No other treatment action is modelled
(project rule: only actions with a cited effect).

### 2.3 Transition function p(s' | s, a) (Lecture 3 slide 8)

One step = one year. In order of events:

1. **Death.** With probability mu(a) (age-specific annual mortality, life table) plus, if a = TKR,
   the peri-operative mortality mu_op, the next state is dagger:
   p(dagger | s, a) = 1 - (1 - mu(a)) (1 - mu_op 1[a = TKR]).
2. **Horizon.** If the patient survives and a + 1 = 95, the next state is dagger (truncation, value 0).
3. Otherwise the age becomes a + 1 and the knee moves as follows:

| From | Action | Next implant | Next KL | Next pain band |
|---|---|---|---|---|
| N | wait | N | k' ~ K(k, .) | b' ~ Pi_k(b, .) |
| N | TKR | P | - | b' ~ Phi(b, .) (first post-operative band, by pre-operative band) |
| P | wait | R with prob. h(a), else P | - | if revised: b' ~ Phi(b, .); else b' ~ Psi(b, .) |
| R | wait | R | - | b' ~ Psi(b, .) |

with

- K (5 x 5): yearly KL transition matrix of native knees (OAI).
- Pi_k (4 x 4, one per KL grade): yearly pain-band transition of native knees, given the current KL (OAI).
- Phi (4 x 4): pain band at the first visit >= 6 months after TKR, given the last pre-operative band (OAI).
- Psi (4 x 4): yearly pain-band transition after TKR (OAI).
- h(a): annual probability of revision of a primary TKR, by age band (literature).

Structural assumptions (each is a limit to state in the report):
- KL and pain move **independently given (k, b)**: p(k', b' | k, b) = K(k, k') Pi_k(b, b').
- K, Pi_k, Phi, Psi do not depend on age (age enters through mortality and revision only).
- Revision uses the current age, not the age at surgery (keeps the state small; registry hazards are
  reported by age at surgery - a known approximation).
- A revised knee is not revised again (re-revision ignored) and after revision pain follows Phi, as
  after a primary TKR (no OAI data on revision outcomes; flagged assumption, sensitivity in Session 7).
- Contralateral knee and the other joints are ignored: the unit of decision is one knee.

### 2.4 Reward function r(s, a) (Lecture 3 slide 9)

The reward for the year starting in s is

    R_{t+1} = u(b_t) - delta_TKR 1[A_t = TKR] - delta_rev 1[revision during year t]

and its expectation, used by dynamic programming, is

    r(s, a) = u(b) - delta_TKR 1[a = TKR] - delta_rev (1 - mu(a)) h(a) 1[m = P]

- u(b): health utility (QALY weight) of one year lived in pain band b, the same function for native
  and replaced knees (utility is driven by pain, not by the implant).
- delta_TKR: one-time QALY loss of surgery and recovery.
- delta_rev: one-time QALY loss of revision surgery.
- Reward in the terminal state is 0. No half-cycle correction (a documented simplification).

### 2.5 Discount and objective

gamma = 0.97 per year (the 3% annual discount rate used in health-economic evaluation; source in
Session 2; sensitivity 0.95-1.00). Since every episode ends by age 95, gamma = 1 is also well defined.

Return (Lecture 3 slide 16): G_t = sum_{j>=0} gamma^j R_{t+j+1} = discounted QALYs from year t.

Objective: find pi* maximising J(pi) = E_{S_0 ~ d0}[ v_pi(S_0) ] = sum_s d0(s) v_pi(s).

### 2.6 Start-state distribution d0

d0 = empirical joint distribution of (age, KL, pain band) of native knees at the OAI baseline visit,
TRAIN partition only, ages 45-79 (the OAI enrolment range), knees replaced before baseline excluded.
Only the aggregate count table is stored (data_agg/start_dist.csv).

### 2.7 Answer key

Because p and r are known in closed form, the Bellman optimality equation (Lecture 3 slide 28)

    v*(s) = max_a [ r(s, a) + gamma sum_s' p(s' | s, a) v*(s') ]

is solved exactly by value iteration (slide 53) and checked by policy iteration (slide 49). Since
age increases by one every step, the MDP is acyclic in age and one backward sweep from a = 94 is
already exact; value iteration converges in at most 50 sweeps. Every learning agent is compared with
v* and pi*. Any policy (deterministic or stochastic) is evaluated exactly by solving
v_pi = r_pi + gamma P_pi v_pi (slides 35-36).

## 3. The continuous version (function approximation)

Same events, same actions, same reward structure; the observation is

    x = (age in [45, 95), KL in {0..4} (native only), WOMAC pain w in [0, 20], BMI, implant one-hot)

- Age, raw WOMAC pain and BMI are continuous, so no table indexed by state exists.
- BMI is drawn at the start and stays fixed for the episode.
- Native pain: w' = clip( beta_0 + beta_w w + beta_k[k] + beta_a a + beta_B BMI + eps, 0, 20 ),
  eps ~ N(0, sigma^2) (OAI regression f in Session 1; residual spread stored).
  AMENDED 2026-12-11 (D-022): a two-part (hurdle) model replaces this, because half of OAI
  knee-years have w = 0 and the clipped normal gave only 18% pain-free years. P(w' = 0) is a
  logistic regression on the same covariates; w' | w' > 0 is the linear regression above fitted
  on positive outcomes. Post-operative regressions and the start distribution use the same split.
- Post-operative pain: first post-operative w' by a regression on pre-operative w (OAI), then yearly
  post-operative regression (OAI).
- KL: the same matrix K. Mortality, revision, utilities and disutilities: the same as the tabular
  version. Utility u(band(w)) so the two versions share one reward scale.
- Start distribution: age, pain and BMI drawn from a multivariate normal fitted per KL grade
  (aggregate means and covariances from OAI train baseline), clipped to the valid ranges; KL from its
  baseline frequencies.
- Reference policies (no exact optimum here): the tabular pi* applied after discretising w into
  bands; the best threshold rule; all evaluated by Monte Carlo with 95% intervals.

## 4. Policies to compare

| Policy | Definition |
|---|---|
| pi* | value iteration on the tabular MDP (answer key) |
| Never | always wait |
| Immediately | TKR at the first native step |
| Threshold(k0, b0) | TKR when KL >= k0 and pain band >= b0 (grid of clinical rules, e.g. KL >= 3 and band >= 2) |
| Observed OAI | stochastic: P(TKR | KL, band) = observed yearly TKR probability in OAI (table e) |
| Learned | Q-learning, SARSA, Expected SARSA, Double Q-learning, DQN / Double DQN, policy gradient |

## 5. Evaluation metrics (defined now, before training)

1. J(pi) = sum_s d0(s) v_pi(s), exact for the tabular version, Monte Carlo (95% CI) for the continuous one.
2. Value gap J(pi*) - J(pi) and, per state, v*(s) - v_pi(s).
3. Regret curve: sum over training episodes of [J(pi*) - J(pi_greedy at that time)].
4. Sample efficiency: training episodes needed to reach 99% of J(pi*) (or a 0.01-QALY gap).
5. Visitation-weighted agreement: sum_s d_pi*(s) 1[pi(s) = pi*(s)] over native states, where d_pi* is
   the discounted state-visitation distribution of pi* from d0.
6. Everything as the mean over >= 10 seeds with a 95% interval (t-interval over seeds).

## 6. Parameter table

| Symbol | Meaning | Source | Status (2026-12-11) |
|---|---|---|---|
| K | yearly KL transition matrix, native knees | OAI train, commons KL labels | DONE 2026-12-11, CALIBRATION.md (monotone, D-010) |
| Pi_k, k = 0..4 | yearly pain-band transitions by KL | OAI train, AllClinical WOMAC | DONE 2026-12-11 |
| Phi | first post-TKR pain band by pre-op band | OAI train, WOMAC + Outcomes99 TKR dates | DONE 2026-12-11 (row 0 pooled, D-011) |
| Psi | yearly post-TKR pain-band transitions | OAI train | DONE 2026-12-11 |
| P_obs(TKR | k, b) | observed yearly TKR probability | OAI train | DONE 2026-12-11 |
| beta, sigma | continuous pain regressions (native, first post-op, post-op) | OAI train | DONE 2026-12-11 |
| d0 | start distribution (age, KL, band); MVN moments for continuous | OAI train baseline | DONE 2026-12-11 |
| u(b), b = 0..3 | utility of a year by pain band | literature mapping on OAI | DERIVED 2026-12-11, PARAMETERS.md |
| delta_TKR | QALY loss of TKR surgery and recovery | literature | UNSOURCED fallback 0.05, flagged |
| mu_op | 90-day peri-operative mortality after TKR | literature / registry | SOURCED 0.0063 |
| h(a) | annual revision probability by age band | literature / joint registry | DERIVED from Bayliss 2017 |
| delta_rev | QALY loss of revision surgery | literature | UNSOURCED fallback 0.10, flagged |
| mu(a) | annual mortality by age (sex-combined) | national life table | SOURCED US 2021 |
| gamma | discount factor 0.97 | health-economic guideline | SOURCED (Losina 2009 practice) |

## 7. Plain-language explanation of each element

- **State.** What the surgeon would want to know each year: how old the patient is, how bad the X-ray
  is, how much the knee hurts, and whether the knee is still the patient's own, already replaced, or
  re-done. Four numbers, about 1,400 combinations: small enough for a table.
- **Actions.** Each year: wait, or replace the knee. Once replaced, there is nothing left to decide
  in this model (revision happens to the patient, it is not chosen).
- **Dynamics.** Tables of "where do knees like this one stand a year later", counted in the
  Osteoarthritis Initiative; death and revision risks come from life tables and joint registries.
- **Reward.** Each year alive scores its quality of life (about 0.8-0.9 for little pain, lower for
  severe pain); surgery costs a one-time slice of quality of life; revision costs another.
- **Discount.** A year of good life now is worth a bit more than one in twenty years (3% a year),
  the standard convention of health economics.
- **Objective.** The most quality-adjusted life years for this knee, on average over patients that
  look like the OAI cohort at baseline.
- **Why RL at all, when value iteration solves it?** The tabular model is the laboratory: because the
  true answer is known, it tells us exactly how fast and how well model-free agents learn, which
  is impossible in the clinic. The continuous version, where tables fail, is where function
  approximation (DQN, policy gradient) is needed, and the tabular answer becomes a reference.

## 8. Check against COURSE_REQUIREMENTS.md

| Req. | How the spec meets it |
|---|---|
| R4 states | section 2.1, complete enumeration with |S| |
| R5 actions | section 2.2, state-dependent action sets |
| R6 rewards | section 2.4, sampled reward and expected reward |
| R7 dynamics | section 2.3, event order and every table named |
| R8 objective | section 2.5 |
| R10 environment with challenge | tabular (1,401 states, stochastic, delayed consequences of an irreversible action) + continuous version |
| R13 metrics | section 5, fixed before training |
| P1 answer key | section 2.7 |
| P3 baselines | section 4 |
| P12 continuous version | section 3 |

Gap found and fixed while writing: the first draft had no peri-operative mortality, so operating
had no risk except utility loss; mu_op was added (it is what makes very late surgery unattractive
on safety grounds, not only on remaining life expectancy).
