# PARAMETERS.md - literature parameters (Session 2, 2026-12-11)

Base values in `configs/params_base.yaml`, ranges in `configs/params_ranges.yaml`, references in
`report/references.bib` (every DOI checked against Crossref: `logs/doi_check_2026-12-11.tsv`).

| Symbol | Base | Range (sensitivity) | Source | Status |
|---|---|---|---|---|
| u(b), b=0..3 | .768 / .746 / .649 / .439 | scenario: Xie map .830 / .803 / .755 / .695; gap scale x0.5-1.5 | Barton 2008 Model E (UK EQ-5D tariff) applied to OAI train V00 knees (n = 2,321 / 1,825 / 811 / 297), `code/utility_by_band.py`; Xie 2010 coefficients as printed in Kiadaliri 2016 | DERIVED from sourced mapping |
| gamma | 0.97 | 0.95-1.00 | 3%/yr as used by Losina 2009 (US reference-case practice) | SOURCED |
| mu_op | 0.0063 | 0.0020-0.0114 | Losina 2009 Table 1 (US Medicare, overall); low = Hunt 2014 NJR 45-day 2011; high = Losina high-risk | SOURCED |
| h(a) | <60: .0219; 60-69: .0128; >=70: .0036 per year | x0.5-2.0 (convention, flagged) | calibrated (`code/calibrate_revision.py`) to Bayliss 2017 lifetime revision risks 27.5% (52 y), 15% (60 y), 5% (70 y), with the US 2021 life table. Check: implied 10-year revision from age 70 = 3.5% vs Bayliss overall 10-year 3.9% (mean age 70) | DERIVED |
| mu(a) | US 2021 total-population qx, ages 45-99 | x0.85-1.15 (convention, flagged) | Arias, Xu, Kochanek 2023, NVSR 72(12) Table 1, `data_lit/us_lifetable_2021_total_qx.csv` (e.g. 60: .0115, 70: .0219, 80: .0541, 90: .1516) | SOURCED |
| delta_TKR | 0.05 QALY | 0.00-0.10 | none retrieved | **UNSOURCED** (fallback) |
| delta_rev | 0.10 QALY | 0.00-0.20 | none retrieved | **UNSOURCED** (fallback) |

Notes and limits
- The mapping functions predict EQ-5D for the *person*; we attach it to the pain band of one knee.
  Both mappings over-predict utility in severe states and under-predict in mild ones (Kiadaliri 2016),
  so the utility gain from relieving severe pain is, if anything, understated.
- Barton's band-0 value (.768) is below the population norm because OAI knees with zero pain still
  carry the person's other-knee and function burden (WOMAC total enters the map).
- h(a) uses current age, not age at surgery (MDP_SPEC 2.3); targets for the 50-54 group are a
  sex-combined approximation (men 35.0%, women about 15 points lower).
- 2021 mortality includes COVID-19 excess deaths, hence the mortality multiplier range.
- The two disutilities have no retrieved source. Fallback per the project rules: plausible values
  with wide ranges, flagged; Session 7 shows how the policy depends on them. **Hamza: if you know a
  source for the QALY loss of the TKR and revision year, it replaces these.**
