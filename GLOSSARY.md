# GLOSSARY.md (running; plain language, with the course lecture it comes from)

| Term | Plain meaning | Lecture |
|---|---|---|
| MDP | A decision problem where the next situation depends only on the current situation and action: tuple <S, A, p, r, gamma>. | L3 (3.pdf s8-9) |
| State s | The summary of the patient that matters for the future: here age, KL, pain band, implant. | L1 s30-32; L3 s8 |
| Markov property | Knowing the current state, the past adds nothing for predicting the next state. | L3 s10 |
| Action a | The decision: wait or TKR. | L3 s8 |
| Transition p(s'|s,a) | The probability of each next state; here tables counted in OAI plus life tables and registries. | L3 s8 |
| Reward r(s,a) | The score of one year: utility of the pain level minus surgery costs. | L1 s22; L3 s9 |
| Return G_t | Sum of future rewards, discounted: here discounted QALYs. | L3 s16-17 |
| Discount gamma | How much a reward one year later is worth now (0.97). | L3 s17-18 |
| Policy pi | A rule mapping states to actions (deterministic) or to action probabilities (stochastic). | L1 s43; L3 s19 |
| v_pi, q_pi | Expected return from a state (and action) when following pi. | L3 s20, s25-27 |
| v*, q*, pi* | The best possible values and a policy that achieves them. | L3 s21-23 |
| Bellman equation | Value now = reward now + discounted value of where you land. | L3 s25-28 |
| Value iteration | Repeatedly apply the Bellman optimality equation as an update until values stop changing. | L3 s53 |
| Policy iteration | Alternate exact evaluation of a policy and greedy improvement. | L3 s49 |
| Episodic task | Interaction that ends (death or age 95), so returns are finite. | L3 s16 |
| QALY | Quality-adjusted life year: one year in perfect health = 1; a year in pain counts less. | (health economics) |
| KL grade | Kellgren-Lawrence radiographic OA grade 0-4. | (clinical) |
| WOMAC pain | 5-item knee pain score, 0-20, higher = worse. | (clinical) |

## Session 3
- **Value iteration**: repeat v(s) <- max_a [r(s,a) + gamma sum p(s'|s,a) v(s')] until it stops changing; gives v* and pi* (Lecture 3).
- **Policy iteration**: alternate exact evaluation of a policy and greedy improvement; finite steps to pi* (Lecture 3).
- **Answer key**: the exact optimum from dynamic programming, against which every learning agent is scored.
- **Discounted visitation d_pi**: how often (discounted) a policy visits each state from d0; weights the agreement metric.
- **Hurdle (two-part) model**: one model for "is the outcome zero?", another for its size when positive.

## Session 4
- **TD control**: learn q(s,a) from single transitions, bootstrapping from the current estimate of the next state (Lecture 5, 6.pdf).
- **On-policy (SARSA)**: learns the value of the policy it follows, exploration included; **off-policy (Q-learning)**: learns the greedy policy's value while exploring (6.pdf slides 17-25).
- **Expected SARSA**: replaces the sampled next action by its expectation under the policy; lower variance than SARSA (6.pdf slide 45).
- **Maximisation bias / Double Q-learning**: max over noisy estimates overestimates; two tables, one picks the action, the other evaluates it (6.pdf slides 28-33).
- **GLIE**: exploration that visits everything infinitely often but becomes greedy in the limit (6.pdf slide 12).
- **Robbins-Monro step sizes**: sum alpha = infinity, sum alpha^2 < infinity, e.g. 1/N^omega with 0.5 < omega <= 1 (6.pdf slide 25).
- **Action gap**: q*(s, best) - q*(s, second best); small gaps need many samples to resolve.
- **Visit-weighted agreement**: share of time, weighted by how often pi* visits each state, that the agent picks pi*'s action.

## Session 5
- **DQN**: Q-learning with a neural network, a replay buffer (reuse and decorrelate samples) and a frozen target network (stable targets) (7.pdf slides 60-62).
- **Double DQN**: online network picks the next action, target network evaluates it.
- **Deadly triad**: function approximation + bootstrapping + off-policy learning can diverge (7.pdf slides 44-47).
- **Actor-critic**: the actor is the policy, the critic estimates v(s); the TD error r + gamma v(s') - v(s) is the advantage that scales the policy-gradient step (9.pdf slide 40).
- **Common random numbers**: evaluating every policy on the same simulated patients so that differences are not hidden by patient-to-patient noise.

## Session 6
- **Grid search / random search**: try every combination of a few values, or a fixed number of randomly sampled settings; random search covers wide continuous ranges more efficiently.
- **Selection bias in tuning**: the best of many noisy settings looks better than it is; hence the re-run with fresh seeds.
- **Optimistic initialisation**: start Q above any true value so that untried actions look attractive (exploration by optimism, Lecture 2/5).

## Session 7
- **One-way / two-way sensitivity analysis**: re-solve the model with one (or two) parameters moved across their plausible range.
- **Parametric bootstrap**: redraw the count tables from their estimated multinomial distribution to see how sampling error moves the result.
- **Regret**: cumulative shortfall from the optimum while learning; for the behaviour policy it includes the cost of exploration.
