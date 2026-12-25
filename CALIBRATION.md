# CALIBRATION.md - OAI-derived parameters (Session 1, 2026-12-11)

Script `code/calibrate_oai.py`, config `configs/calibration.yaml`, log
`logs/calibrate_oai_2026-12-11.log`, full summary `data_agg/calibration_summary.json`.
TRAIN partition only (2,656 participants). Aggregate tables only; every table carries its counts
and a flag for rows with fewer than 20 observations.

## Cohort

| Quantity | Value |
|---|---|
| Train participants | 2,656 |
| Eligible knees (knees replaced before baseline excluded, X2) | 5,283 |
| Excluded: replaced before baseline | 29 |
| Post-baseline **total** knee replacements (V99E?KTLPR = 1) | 459 |
| Post-baseline partial / unclassified replacements (censored at surgery) | 49 |

## (a) Yearly KL transitions K (native knees)

16,150 pairs of X-ray visits 6-18 months apart (real visit dates), knee still native at the second
visit. Pair precedence 15 -> 37 -> 43 (commons rule R4): project 15 supplied 16,071 pairs, 37 supplied
70, 43 supplied 9. Row-normalised (raw):

| from \ to | 0 | 1 | 2 | 3 | 4 | n |
|---|---|---|---|---|---|---|
| 0 | .976 | .014 | .008 | .002 | .000 | 5,995 |
| 1 | .008 | .924 | .055 | .013 | .000 | 2,877 |
| 2 | .002 | .007 | .945 | .046 | .000 | 4,445 |
| 3 | 0 | 0 | .013 | .914 | .073 | 2,242 |
| 4 | 0 | .002 | 0 | .054 | .944 | 591 |

**Validation** (K^4 against 3,922 observed V00 -> V06 pairs). The observed 4-year matrix has **no
decreases at all**, while the yearly pairs show 0.8-5% decreases: these are reading variability
(project 15 read films in sequence; a 4-year paired reading is monotone). Total-variation distance
per row between K^4 and the observed 4-year rows:

| Version | KL 0 | KL 1 | KL 2 | KL 3 | KL 4 |
|---|---|---|---|---|---|
| Raw K | .023 | .075 | .062 | .087 | .185 |
| Monotone K (decreases folded into "stay") | .024 | .053 | .037 | .068 | .000 |

Decision D-010: the **monotone K** is the base case (radiographic OA does not regress; the
decreases are measurement noise), raw K is a sensitivity case. The remaining gap (K^4 predicts
slightly more progression than observed, e.g. KL 3 -> 4 in 4 years .261 vs .192) is expected: the
4-year comparison keeps only knees still native at 48 months, which removes the fastest
progressors (they were replaced). So the yearly K is, if anything, the less biased of the two.

## (b) Yearly pain-band transitions Pi_k by KL (native knees)

34,381 pairs of consecutive yearly-chain WOMAC visits (V00, V01, V03, V05-V14; the 18- and 30-month
half-year visits are skipped so each year counts once), 6-18 months apart, KL of the latest X-ray at
or before the first visit (at most 2 years old). Pairs per KL: 13,493 / 6,307 / 8,949 / 4,409 / 1,223.
No row has fewer than 20 pairs (smallest: KL 4, band 3, n = 110). Counts in
`data_agg/pain_yearly_by_kl_counts.csv`. Pain is sticky and worse with KL: the probability of
staying in band 3 rises from .44 (KL 0) to .52 (KL 3), and from band 0 the yearly risk of moving to
band >= 2 rises from .02 (KL 0) to .09 (KL 4).

## (c) First post-operative pain band Phi

288 total TKRs with a WOMAC visit at most 2 years before surgery (median 0.48 years) and one 6-24
months after (median 0.95 years).

| pre-op band \ post-op | 0 | 1 | 2 | 3 | n |
|---|---|---|---|---|---|
| 0 | 11 | 2 | 0 | 0 | **13 (< 20, flagged)** |
| 1 | 37 | 33 | 5 | 0 | 75 |
| 2 | 46 | 60 | 24 | 7 | 137 |
| 3 | 21 | 25 | 12 | 5 | 63 |

Decision D-011: row 0 (n = 13) is pooled with row 1 in the simulator (n = 88). After TKR, 33% of
knees with severe pre-operative pain (band 3) are pain-free and 8% stay in band 3.

## (d) Yearly post-operative pain transitions Psi

747 pairs, both visits >= 6 months after a total TKR. Row n: 307 / 298 / 116 / 26 (no flag).

## (e) Observed yearly TKR probability (the "observed OAI practice" policy)

188 total TKRs within one year of a native yearly-chain visit, over 34,569 at-risk intervals.
Zero in KL 0 (all bands); highest at KL 4: band 0 .017, band 1 .032, band 2 .095, band 3 .203.
KL 3: .002 / .011 / .026 / .036. (Event counts in several cells are small: < 5 events in 12 of 20
cells; the policy is used as a baseline, not as a parameter of the dynamics.)

## (f) Continuous version: pain regressions (OLS, WOMAC 0-20)

| Model | n | Coefficients | Residual SD | R^2 | P(y = 0) |
|---|---|---|---|---|---|
| native yearly: w' ~ w + KL + age + BMI | 34,335 | int -0.142, w .628, KL1 .075, KL2 .317, KL3 .738, KL4 1.206, age -.006, BMI .038 | 2.27 | .45 | .50 |
| first post-op: w' ~ w_pre + age + BMI | 288 | int 2.834, w_pre .252, age -.037, BMI .017 | 2.88 | .11 | .40 |
| post-op yearly: w' ~ w + age + BMI | 747 | int -2.617, w .569, age .021, BMI .068 | 2.29 | .37 | .44 |

Half of next-year native pain scores are exactly 0; the simulator draws w' from a normal with this
mean and SD and clips at 0 and 20, which puts a point mass at 0 (checked against P(y = 0) in Session 3).

## Start distribution d0

4,947 native knees at baseline, ages 45-79, with KL and WOMAC: counts by 5-year age band x KL x pain
band in `data_agg/start_dist_tabular.csv`; age is drawn uniformly within its band. For the
continuous version, mean and covariance of (age, WOMAC pain, BMI) per KL grade in
`data_agg/start_mvn_by_kl.json` (5th/95th percentiles only; no extreme single values).

## Comparison with the trial run of 11 Dec 2026

| Quantity | Trial | Session 1 | Why they differ |
|---|---|---|---|
| Train participants / knees | 2,656 / 5,312 | 2,656 / 5,283 eligible | trial counted all knees minus pre-baseline TKR differently (5,312 = 2 x 2,656: it did not drop the 29 pre-baseline replacements from the knee count) |
| Post-baseline TKR knees | 508 | 459 total + 49 partial = 508 | identical events; Session 1 keeps only total replacements as TKR and censors partials |
| KL yearly pairs | 16,102 | 16,150 | trial: project 15 only and nominal months (V00-V06 annual pairs only); Session 1 adds projects 37/43 by pair precedence (+79 pairs), and applies the real-date (6-18 months) and knee-eligibility rules, which remove a few pairs (net +48) |
| KL 3 -> 4 per year | 163/2,244 = .073 | 163/2,242 = .073 | same |
| Pain pairs, KL 0 | 13,936 | 13,493 | trial: nominal months, V00-V11 only, no gap check, KL from project 15 at the same visit only; Session 1: V00-V14 with real dates 6-18 months apart (pairs bridging a missed visit are dropped), KL carried from the latest X-ray (rule R5) |
| Pre-op -> first post-op pairs | 266 | 288 | trial took the first visit after TKR with no 6-month minimum and any pre-op distance; Session 1: 6-24 months after, pre-op at most 2 years before, total TKR only |
| Observed TKR, KL 4 band 3 | 42 / 203 = .207 | 28 / 138 = .203 | trial counted every visit-year including half-year visits and partial replacements; the probability agrees |

Neither run is "right" by default; the Session 1 numbers follow the frozen rules (real dates,
commons deduplication, total TKR only) and the differences are explained above, all small.
