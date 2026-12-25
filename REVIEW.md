# REVIEW.md - strict-grader review of the report (Session 8)

Checked against COURSE_REQUIREMENTS.md (R1-R29, G1-G4, P1-P12). Fixed during the review:
1. Regret was required (P5) but missing: added regret curves (Figure 3, F-07).
2. A visit-count claim had no RESULTS entry and overstated the effect: logged as F-08 and corrected.
3. KL 2 threshold age was "70" in text but 68 in the solver output: corrected (S-11).
4. Headings and captions rendered in a theme font, not Arial: forced Arial (R23).
5. Table 1 header was split from its body across pages: tables now kept on one page.
6. Deep results were from the default settings: replaced by tuned settings with 10 fresh seeds (D-06 to D-10).

Remaining weaknesses a grader may raise (stated in the report as limitations):
- Two disutilities are unsourced; the deep-agent budget is modest; post-operative data are self-selected.
- The continuous simulator has no exact optimum; comparison is against reference policies.

## Five sentences for Hamza to check clinically
1. "The optimal policy operates on KL 3-4 knees at any pain above band 0" (Section 5.1): is operating at WOMAC
   pain 1-4 on a KL 3 knee clinically defensible within the model's assumptions, and is the caveat strong enough?
2. "Only 21 of the 459 replacements in the OAI training data were done on KL 0-1 knees" (Section 2.2): the
   justification for D-021.
3. "A one-time QALY loss of 0.05 for the surgery year and 0.10 for a revision year" (Table 1): plausible
   fallbacks for recovery, given no source was found?
4. "Peri-operative mortality 0.63%" (Table 1, Losina/Hunt): is a 90-day figure appropriate for the ages modelled?
5. "OAI practice is far more conservative: the observed yearly TKR probability is 20% for KL 4 with severe pain"
   (Section 5.5): does this reflect access, patient preference and comorbidity rather than surgeon choice alone?
