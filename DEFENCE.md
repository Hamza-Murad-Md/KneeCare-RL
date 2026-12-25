# DEFENCE.md - 25 likely questions from an RL lecturer

Each answer is three sentences. Numbers refer to RESULTS.md IDs; lectures are the course decks
(L3 = 3.pdf MDP/DP, L4 = 5.pdf prediction, L5 = 6.pdf control, L6 = 7.pdf function approximation,
L7-8 = 8.pdf/9.pdf planning and policy gradients, L9-10 = 10.pdf/14.pdf deep RL).

**1. Why RL at all, when value iteration solves the tabular model? (L3)**
The tabular model is a laboratory: because the true optimum is known, it measures exactly how well and how
fast model-free agents learn. Real clinical problems do not come with a known p(s'|s,a), so the agents are the
methods one would have to use there. The continuous version shows the step beyond tables, where no exact answer
exists.

**2. Why not learn directly from the OAI records (offline RL)? (L5, off-policy)**
The records contain almost no surgery in most states (0.9% of knee-years), so the behaviour policy barely covers
the actions we need to evaluate, and importance weights would explode. Who was operated is also confounded by
unrecorded factors (Gottesman et al.). OAI is therefore used to estimate transition tables, which are then
explored freely in simulation.

**3. On-policy versus off-policy here? (L5 slides 17-25)**
SARSA learns q of the epsilon-greedy policy it follows; with a 20% exploration floor, waiting is valued as a
policy that sometimes operates at random later, which biases it. Q-learning's max target learns q* while
exploring. That is why Q-learning ends at a 0.010 gap and SARSA at 0.013 (F-01).

**4. What would change the policy? (sensitivity, V-01 to V-05)**
Mainly the one-time QALY loss of surgery (unsourced) and the scale of the utility differences between pain
bands. Revision hazard, background mortality, the discount and the raw KL matrix barely move it. Resampling the
OAI tables kept 93% agreement on average (B-02).

**5. Is the Markov property justified?**
Only approximately: pain history beyond one year, time since surgery, the other knee and comorbidity are not in
the state. Age is in the state, which captures the main time dependence (mortality, revision). This is listed as
a limitation, and the continuous version adds BMI and raw pain.

**6. Why gamma = 0.97? (L3)**
It is 3% annual discounting, the health-economic convention used by Losina et al. for US TKR. Results at 0.95
and 1.00 barely change the policy (agreement > 99%; V-02 table). Since episodes end by age 95, gamma = 1 is also
well defined (D-028).

**7. Why restrict TKR to KL >= 2? (D-021)**
Only 21 of 459 OAI TKRs were on KL 0-1 knees, so post-operative pain there is not estimable, and an early solve
operated on KL 0-1 knees with severe pain, an artefact. Restricting A(s) is a legitimate state-dependent action
set (L3). It is a logged change to the frozen specification.

**8. Why did Double Q-learning do worst? (L5 slides 28-33)**
It removes maximisation bias, but with two actions that bias is small here. Splitting updates over two tables
slows value propagation along the long native-knee chain, so waiting is underestimated (-0.22 vs -0.05 QALY,
T-06) and the agent over-operates. A remedy for a bias the problem does not have only costs data.

**9. Why did alpha = 1/N fail at first? (L5 slide 25; S&B 2.5)**
1/N is a sample average: every target ever seen keeps equal weight, including early targets bootstrapped from
zero-initialised tables, so Q stayed biased by several QALYs. 1/N^omega with omega < 1 forgets faster and still
satisfies Robbins-Monro. The grid selected omega = 0.8 for three agents (H-01).

**10. Why an exploration floor, not GLIE? (L5 slide 12)**
Decisive states are late in an episode and are reached only if earlier steps wait, so exploration that decays
to zero stops visiting them. With a floor Q-learning still learns q* (off-policy), but SARSA no longer converges
to q*. The floor 0.2 won the grid for every agent.

**11. Why did optimistic initialisation hurt? (H-02)**
With decaying count-based step sizes, rarely visited states never unlearn the optimism. In this problem many
states are rare, so optimism leaves many wrong greedy actions. Mean gaps rose from about 0.023 to 0.044-0.067.

**12. What does "agreement weighted by d*" mean, and why weight? (MDP_SPEC 5)**
It is the probability that the agent picks pi*'s action in a state drawn from pi*'s discounted visitation. Unweighted
agreement would be dominated by states that almost never occur. It complements the value gap, which can be small
even when many actions differ, because action gaps are small.

**13. Why is the value gap small while agreement is low?**
The landscape is flat: half of the visit-weighted decisions differ by less than 0.037 QALY (T-07). Wrong actions
in such states cost little. Agreement on decisive states (gap >= 0.05) is 0.97 for Q-learning (F-03).

**14. Why does 99% of J* take only 250 episodes? (F-05)**
Never operating already earns 98.5% of J*, so that criterion is too loose for this problem. I report gaps of 0.02
and 0.01 QALY instead (F-04, F-06). Choosing a meaningful threshold is part of defining the metric.

**15. Why the actor-critic rather than REINFORCE? (L7-8, 9.pdf slides 26, 38, 40; D-025)**
Returns span up to 50 yearly steps and are noisy compared with action gaps of a few hundredths of a QALY.
Bootstrapping with a critic reduces variance, which the lecture recommends. The search still chose no baseline
with a larger entropy bonus, and the policy collapsed in several seeds (H-04, D-04).

**16. Why did the deep agents not beat a simple rule? (L6 deadly triad)**
DQN combines bootstrapping, off-policy learning and function approximation, which can be unstable, and seed
variance was large. 300k steps is little compared with the 22 million transitions tabular Q-learning used. Small
action gaps make the greedy policy flip with small errors in Q.

**17. Is DQN correct, given it does worse? (D-05)**
On the tabular simulator some DQN seeds reach gaps near 0.005, better than tabular Q-learning, so the
implementation learns. The average is worse because other seeds fail, which is variance, not a bug. Tests and
the tabular check are the evidence.

**18. How do you know the simulator is right? (tests, S-07, S-08)**
Unit tests check probabilities, absorbing terminal, action masking and that Monte Carlo returns match exact
values within 4 standard errors. The KL matrix reproduces observed 4-year transitions (C-06). The continuous
version matches OAI start pain shares and is close on pain-free years (.445 vs .502).

**19. Is post-operative pain biased?**
Yes, possibly: Phi and Psi come from patients who chose and were offered surgery. Those patients may differ from
those who were not operated. This is the main reason the model is not a clinical recommendation.

**20. Where do the utilities come from?**
The Barton WOMAC-to-EQ-5D map (Model E) applied to OAI baseline knees, averaged by pain band; Xie's map is a
scenario. Utility is a person-level measure attached to one knee's pain band, a stated limitation.

**21. Why is the optimum more aggressive than practice? (P-01)**
In the model, surgery's only costs are a 0.05 QALY one-time loss, small operative mortality and revision, while
post-operative pain is much better. Practice also weighs costs, patient preference, comorbidity and the other
knee. With a larger surgery disutility the KL 2-3 thresholds move towards practice (V-04, V-05).

**22. How was hyperparameter tuning made fair? (D-027)**
A protocol fixed in advance: same budget per agent, a full grid for the tabular agents, a random search with
the same sampled settings for DQN and Double DQN, 5 seeds per setting. Selected settings were re-run with 10
fresh seeds, so selection noise does not inflate the headline.

**23. Why 95% t-intervals over seeds?**
Seeds are the independent replicates of a learning run, and 10 is small, so the t distribution is used. For
Monte Carlo policy values on the continuous simulator, intervals are over patients, and comparisons are paired on
the same patients (common random numbers).

**24. What is original here?**
A clinical timing problem formulated as an MDP and calibrated on a large cohort, with an exact answer key that
turns RL comparison into measurement, plus a continuous twin that forces function approximation. The diagnosis
of why each algorithm behaves as it does (on/off-policy, bias, rare states) is shown with data, not assumed.

**25. What would you do with more time?**
Source the surgery disutility, add time since surgery and the other knee to the state, and model selection in
post-operative outcomes. Give the deep agents a larger budget and try n-step or eligibility-trace targets (L4)
to propagate value faster along the long native-knee chain.
