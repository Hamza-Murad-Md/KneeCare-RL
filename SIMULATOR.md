# SIMULATOR.md - Session 3 note

Simulator calibrated on OAI train data (Session 1) and literature parameters (Session 2). It is a
model, not a validated clinical tool.

## What was built
- `code/kneecare/mdp.py`: exact tabular MDP, 1,401 states (1,000 native, 200 primary, 200 revised,
  1 terminal), Discrete(2) actions, P[a] as 1401x1401 matrices, expected rewards.
- `code/kneecare/planning.py`: exact policy evaluation (linear solve), value iteration, policy
  iteration, discounted visitation and visit-weighted agreement with pi*.
- `code/kneecare/env_tabular.py`: Gymnasium environment sampling the same P (tests show Monte Carlo
  returns agree with exact values within 4 standard errors).
- `code/kneecare/env_continuous.py`: continuous version (age, raw WOMAC 0-20, BMI); two-part pain
  model (D-022).
- `tests/test_mdp.py`: 9 tests, all pass.

## Answer key (RESULTS S-01..S-06, S-10)
- J* = 11.177 discounted QALYs; VI and PI agree to 9e-15.
- pi* operates on KL 3-4 knees at any pain above band 0, on KL 2 knees with severe pain (band 3)
  before 68 and moderate-or-worse pain (band >= 2) from 68 to 90 (RESULTS S-11); never on KL 0-1 (action not offered,
  D-021).
- The simple rule "operate when KL >= 2 and pain band >= 2" is within 0.007 QALY of optimal.
  Never operating loses 0.170 QALY; the pattern seen in OAI loses 0.114 (it operates on 0.9% of
  visits against 4.7% for pi*).

## Clinical reading, with its caveats
pi* is more aggressive than practice at KL 3-4 with mild pain. Two reasons, both limits of the
model: the one-time surgery disutility (0.05 QALY) is unsourced and may be too small; and
post-operative pain comes from patients who chose surgery, who may differ from those who did not
(selection). Session 7 tests the disutility range. No clinical recommendation follows.

## Continuous version check
Start band shares sim .442/.328/.199/.032 vs OAI .446/.350/.151/.053; pain-free share in the first
four years .445 vs .502. The remaining gap is a stated limit.
