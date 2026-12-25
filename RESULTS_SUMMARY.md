# RESULTS_SUMMARY - KneeCare-RL in one page

Every number below is in RESULTS.md with its script, config and log (IDs in brackets). The simulator is
calibrated on OAI training-partition data and published parameters; its policies are not clinically validated.

**The problem.** One knee, one decision a year: wait or replace (TKR). The state is age, KL grade, WOMAC pain
band and implant status (1,401 states). The reward is the yearly health utility of the pain band minus one-time
losses for the surgery and revision years; the return is discounted QALYs (gamma 0.97).

**The answer key.** Value iteration gives J* = 11.177 QALY from the OAI baseline start distribution (S-01).
The optimal policy operates on KL 3-4 knees at any pain above band 0, and on KL 2 knees with severe pain before
68 or moderate pain from 68 to 90 (S-11). Never operating loses 0.170 QALY, the OAI practice pattern 0.114 and
the simple rule "KL >= 2 and pain band >= 2" only 0.007 (S-03 to S-05). Half of the visit-weighted decisions
differ by less than 0.037 QALY between the two actions (T-07): the landscape is flat.

**Tabular agents (tuned, 10 fresh seeds, 1M episodes).** Gap to J* and visit-weighted agreement with pi*:
Q-learning 0.0100 +- 0.0006 and 85%; SARSA 0.0132 and 69%; Expected SARSA 0.0133 and 69%; Double Q-learning
0.0194 and 45% (F-01, F-02). On decisive states (action gap >= 0.05) Q-learning agrees 97% (F-03). Median
episodes to a 0.02 gap: 180k / 290k / 240k / 470k (F-04). 99% of J* is reached within 250 episodes by all agents,
but never operating already earns 98.5%, so that criterion is uninformative (F-05).

**Why.** (1) With a 20% exploration floor the on-policy methods learn the value of their exploring policy, while
Q-learning learns q*. (2) Double Q-learning removes a maximisation bias that is small with two actions, and its
split updates underestimate waiting (-0.22 vs -0.05 QALY), so it over-operates (T-06). (3) States visited 1-9
times keep a wrong greedy action 56-63% of the time, against 5-38% for states visited 10,000 times or more (F-08).

**Tuning.** All tabular agents chose the exploration floor 0.2 and agent discount 0.95; optimistic initialisation
hurt every agent (H-01, H-02). Deep agents: random search of 10 settings x 5 seeds (H-03); 4 of 10 actor-critic
settings collapsed to "never operate" (H-04).

**Deep agents (continuous simulator, 10 fresh seeds, 300k steps, 20,000 test patients).** Relative to the rule,
on the same patients: DQN -0.074, Double DQN -0.061, actor-critic -0.083 QALY (D-07). None beats the rule;
6 of 10 actor-critic seeds collapsed to a degenerate policy (D-08). On the tabular simulator DQN reaches a gap of
0.063 +- 0.032 (best seed 0.004) (D-09).

**Robustness.** Across every literature parameter range the optimal policy operates in 3.3-5.6% of native
knee-years (base 4.7%) and agrees with the base policy in at least 91.7% of decisions; using the base policy
under any scenario costs at most 0.003 QALY (V-01 to V-03). The unsourced surgery disutility and the utility
scale move the KL 2-3 thresholds (V-04, V-05). Resampling the OAI tables: J* 11.172 [11.145, 11.214], agreement
93% (B-01 to B-04).

**Limits.** A simulator, not reality; post-operative outcomes come from patients who chose surgery; two
disutilities are unsourced fallbacks; the Markov state omits pain history, the other knee and comorbidity; the
utility is person-level but attached to one knee; the deep agents had a modest budget. No clinical recommendation.
