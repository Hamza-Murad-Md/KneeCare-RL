"""Session 8: build report/KneeCare_RL_report.docx (Arial 12, 1.5 spacing, one-inch margins, A4).

Every number in the text is taken from RESULTS.md (IDs in the comments) or read here from the
results/*.csv files that RESULTS.md points to; tables are built from those files, figures are the
PNGs made by the scripts in code/. Run after all experiment scripts:
    .venv\\Scripts\\python.exe code\\make_report.py
"""
import csv
import os
import sys

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kneecare.params import ROOT  # noqa: E402

FIG = os.path.join(ROOT, "figures")
RES = os.path.join(ROOT, "results")
OUT = os.path.join(ROOT, "report", "KneeCare_RL_report.docx")

doc = Document()
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
    setattr(sec, side, Inches(1))

st = doc.styles["Normal"]
st.font.name = "Arial"
st.font.size = Pt(12)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
st.paragraph_format.line_spacing = 1.5
st.paragraph_format.space_after = Pt(6)
for lvl, size in ((1, 15), (2, 13), (3, 12)):
    h = doc.styles[f"Heading {lvl}"]
    h.font.name = "Arial"
    h.font.size = Pt(size)
    h.font.bold = True
    h.font.color.rgb = RGBColor(0x19, 0x19, 0x19)
    rf = h.element.rPr.rFonts
    rf.set(qn("w:eastAsia"), "Arial")
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):  # theme fonts would override Arial
        rf.attrib.pop(qn(a), None)
    h.paragraph_format.space_before = Pt(12 if lvl == 1 else 8)
    h.paragraph_format.space_after = Pt(4)
    h.paragraph_format.keep_with_next = True
    h.paragraph_format.line_spacing = 1.5
cap = doc.styles["Caption"]
cap.font.name = "Arial"

cap.font.name = "Arial"
cap.font.size = Pt(10)
cap.font.italic = False
cap.font.color.rgb = RGBColor(0x40, 0x40, 0x40)

# page numbers in the footer
fp = sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
for t, txt in (("begin", None), (None, "PAGE"), ("end", None)):
    r = fp.add_run()
    if t:
        el = OxmlElement("w:fldChar")
        el.set(qn("w:fldCharType"), t)
    else:
        el = OxmlElement("w:instrText")
        el.set(qn("xml:space"), "preserve")
        el.text = txt
    r._r.append(el)

NFIG = [0]
NTAB = [0]


def H(text, lvl=1):
    doc.add_heading(text, level=lvl)


def P(text, bold_lead=None, size=None, align=None):
    p = doc.add_paragraph()
    if bold_lead:
        p.add_run(bold_lead).bold = True
    r = p.add_run(text)
    if size:
        r.font.size = Pt(size)
    if align:
        p.alignment = align
    return p


def B(items):
    for it in items:
        p = doc.add_paragraph(style="List Bullet")
        if isinstance(it, tuple):
            p.add_run(it[0]).bold = True
            p.add_run(it[1])
        else:
            p.add_run(it)


def F(name, caption, width=6.2):
    NFIG[0] += 1
    doc.add_picture(os.path.join(FIG, name), width=Inches(width))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    c = doc.add_paragraph(style="Caption")
    c.add_run(f"Figure {NFIG[0]}. ").bold = True
    c.add_run(caption)
    c.paragraph_format.line_spacing = 1.15
    return NFIG[0]


def T(header, rows, caption, widths=None, size=9):
    NTAB[0] += 1
    c = doc.add_paragraph(style="Caption")
    c.add_run(f"Table {NTAB[0]}. ").bold = True
    c.add_run(caption)
    c.paragraph_format.keep_with_next = True
    c.paragraph_format.line_spacing = 1.15
    t = doc.add_table(rows=1 + len(rows), cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate([header] + rows):
        for j, v in enumerate(row):
            cell = t.cell(i, j)
            cell.text = ""
            par = cell.paragraphs[0]
            par.paragraph_format.line_spacing = 1.0
            par.paragraph_format.space_after = Pt(0)
            par.paragraph_format.keep_with_next = i < len(rows)  # keep the whole table on one page
            run = par.add_run(str(v))
            run.font.size = Pt(size)
            run.bold = (i == 0)
            if i == 0:
                sh = OxmlElement("w:shd")
                sh.set(qn("w:val"), "clear")
                sh.set(qn("w:fill"), "E8EEF7")
                cell._tc.get_or_add_tcPr().append(sh)
            if widths:
                cell.width = Inches(widths[j])
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return NTAB[0]


def rcsv(name):
    return list(csv.DictReader(open(os.path.join(RES, name))))


head = rcsv("headline.csv")
hd = {r["policy"] + "|" + r["simulator"]: r for r in head}


def hv(policy, sim, key, fmt="{:.3f}"):
    return fmt.format(float(hd[policy + "|" + sim][key]))


# ======================================================================= title
t = doc.add_paragraph()
t.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = t.add_run("When to replace the knee: reinforcement learning on an OAI-calibrated simulator of "
              "total knee replacement timing")
r.bold = True
r.font.size = Pt(16)
P("Hamza Murad", align=WD_ALIGN_PARAGRAPH.CENTER)
P("Final project, Introduction to Reinforcement Learning (214.3704), Prof. Teddy Lazebnik, University of Haifa. "
  "December 2026.", size=11, align=WD_ALIGN_PARAGRAPH.CENTER)
P("The simulator is calibrated on Osteoarthritis Initiative (OAI) data and published parameters. The policies "
  "reported here are optimal for that model; they are not clinically validated and are not treatment "
  "recommendations.", size=10, align=WD_ALIGN_PARAGRAPH.CENTER)

# ======================================================================= 1
H("1. Project overview")
P("Total knee replacement (TKR) relieves pain in end-stage knee osteoarthritis, but the decision of when "
  "to operate is a trade-off over many years. Operating early buys more pain-free years but exposes the "
  "patient to peri-operative risk, to a one-time loss of quality of life during surgery and recovery, and, "
  "for young patients, to a high lifetime chance of revision. Waiting avoids these costs but leaves the "
  "patient in pain, and the knee keeps degenerating. This is a sequential decision under uncertainty with "
  "delayed consequences: the natural setting of a Markov decision process (MDP) and of reinforcement "
  "learning (RL).")
P("The project builds a patient simulator for one knee, one decision per year, with dynamics estimated from "
  "the Osteoarthritis Initiative (OAI) and utilities, revision and mortality risks taken from the "
  "literature. Because the tabular version is small (1,401 states), it can be solved exactly by value "
  "iteration. That exact solution is used as an answer key: every model-free agent of the course "
  "(Q-learning, SARSA, Expected SARSA, Double Q-learning, DQN with replay and a target network, Double DQN "
  "and a one-step actor-critic) is scored against it by value gap, regret, sample efficiency and agreement "
  "with the optimal action. A continuous version with raw WOMAC pain, age and BMI makes tables impossible "
  "and forces function approximation.")
P("The main findings are these. The tuned tabular Q-learning agent comes within 0.010 QALY of the optimum "
  "and chooses the optimal action in 85% of the visit-weighted decision states, better than the on-policy "
  "agents, which learn the value of their own exploring policy, and much better than Double Q-learning, "
  "whose pessimism pushes it towards surgery. The deep agents are noisy and do not beat a simple clinical "
  "threshold rule on the continuous simulator. The optimal policy itself is robust to sampling error in the "
  "OAI tables and to every literature parameter, except for the surgery disutility and the utility scale, "
  "which move the operating threshold for knees with moderate radiographic disease (Kellgren-Lawrence "
  "grade 2).")

# ======================================================================= 2
H("2. Problem formulation")
P("The problem is the MDP M = <S, A, p, r, gamma> of Lecture 3. One step is one year; an episode follows "
  "one knee of one patient from the start age until death or age 95. Figure 1 shows the whole model.")
F("mdp_diagram.png", "The MDP in one picture. Boxes are the implant states; arrows are the yearly "
  "transitions with the source of each probability. Only the native knee has a choice.", 6.3)
H("2.1 States", 2)
P("A state is s = (a, k, b, m): age a in years (45-94), Kellgren-Lawrence (KL) grade k in {0, ..., 4} for a "
  "native knee, WOMAC pain band b in {0, 1, 2, 3} for raw WOMAC pain 0, 1-4, 5-9 and 10-20, and implant "
  "status m in {native, primary TKR, revised TKR}. After surgery the KL grade is no longer defined. There "
  "are 1,000 native, 200 primary and 200 revised states, plus one terminal state for death or the age "
  "limit: |S| = 1,401. The Markov property is an assumption: the state omits pain history beyond one year, "
  "time since surgery and the age at surgery; these are stated as limitations.")
H("2.2 Actions", 2)
P("A(s) = {wait, TKR} on a native knee with KL >= 2, and A(s) = {wait} elsewhere. Restricting TKR to "
  "radiographic osteoarthritis (KL >= 2) is a logged change to the frozen specification (decision D-021): "
  "only 21 of the 459 replacements in the OAI training data were done on KL 0-1 knees, so post-operative "
  "outcomes there are not estimable. In the Gymnasium environment the action space is Discrete(2) "
  "everywhere, and TKR is a no-op where it is not allowed; all agents use the same legal-action mask.")
H("2.3 Dynamics", 2)
P("The yearly transition p(s' | s, a) applies, in order: death with the age-specific annual probability "
  "q(a), plus the peri-operative mortality mu_op if the knee is operated; the age limit (reaching 95 ends "
  "the episode); then the disease or implant step. A waiting native knee moves its KL grade with the "
  "yearly matrix K and its pain band with the matrix Pi_k for its KL grade. An operated knee becomes a "
  "primary TKR, with the first post-operative pain band drawn from Phi given the pre-operative band. A "
  "primary TKR is revised with the age-specific yearly probability h(a), after which pain follows Phi "
  "again; otherwise its pain band follows Psi. K, Pi_k, Phi and Psi are estimated from OAI; q, mu_op and h "
  "come from the literature (Section 3).")
H("2.4 Reward, discount and objective", 2)
P("Each year alive earns the health utility u(b) of the current pain band; the year of surgery loses a "
  "one-time disutility d_TKR, and the year of a revision loses d_rev. The return is therefore discounted "
  "quality-adjusted life years (QALYs), with gamma = 0.97 (3% per year, the convention used in the US "
  "cost-effectiveness analysis of TKR by Losina et al. [6]). The objective is J(pi) = sum_s d0(s) v_pi(s), "
  "the expected return from the OAI baseline distribution d0 of knees aged 45-79 (4,947 knees).")
P("Table 1 lists every parameter. Two values, d_TKR and d_rev, could not be sourced: no retrieved study "
  "reported a one-time QALY loss in a form usable here. Following the project rules they are plausible "
  "fallbacks with wide ranges, and Section 5.6 shows exactly how the policy depends on them.")
T(["Symbol", "Meaning", "Base value", "Range tested", "Source"],
  [["K", "yearly KL transitions (monotone)", "OAI, 16,150 pairs", "raw K", "OAI train"],
   ["Pi_k", "yearly pain-band transitions by KL", "OAI, 34,381 pairs", "bootstrap", "OAI train"],
   ["Phi", "first post-op pain band | pre-op band", "OAI, 288 TKRs", "bootstrap", "OAI train"],
   ["Psi", "yearly post-op pain transitions", "OAI, 747 pairs", "bootstrap", "OAI train"],
   ["u(b)", "utility by pain band 0-3", ".768/.746/.649/.439", "Xie map; gaps x0.5-1.5", "Barton map [1] on OAI"],
   ["d_TKR", "one-time QALY loss of TKR", "0.05", "0-0.20", "UNSOURCED (fallback)"],
   ["d_rev", "one-time QALY loss of revision", "0.10", "0-0.20", "UNSOURCED (fallback)"],
   ["mu_op", "peri-operative mortality", "0.0063", "0.0020-0.0114", "Losina [6]; Hunt [5]"],
   ["h(a)", "yearly revision prob., <60/60-69/>=70", ".0219/.0128/.0036", "x0.5-2.0", "calibrated to Bayliss [4]"],
   ["q(a)", "yearly mortality by age", "US 2021 life table", "x0.85-1.15", "Arias et al. [7]"],
   ["gamma", "discount factor", "0.97", "0.95-1.00", "Losina [6]"]],
  "Model parameters. Counts are from the OAI training partition (RESULTS C-03, C-07 to C-09); literature "
  "values and ranges from PARAMETERS.md (L-01 to L-04).", widths=[0.6, 2.0, 1.3, 1.2, 1.4])
H("2.5 The continuous version", 2)
P("The continuous simulator keeps the same events, actions and reward scale but observes raw WOMAC pain "
  "w in [0, 20], continuous age and a fixed BMI: x = (age, KL one-hot, w/20, BMI, implant one-hot). Next-year "
  "pain is drawn from two-part OAI regressions: a logistic model for P(w' = 0) and a linear model with "
  "normal noise for w' given w' > 0 (decision D-022, adopted because a single clipped-normal regression "
  "produced only 18% pain-free years against 50% in OAI). The start state is drawn from per-KL moments of "
  "OAI baseline (age, pain, BMI). No table indexed by this state exists, so only function approximation "
  "can learn here; there is also no exact optimum, so policies are compared by Monte Carlo on 20,000 "
  "simulated patients that are the same for every policy (common random numbers).")

# ======================================================================= 3
H("3. Data and environment")
H("3.1 OAI calibration", 2)
P("All OAI quantities were estimated on the training partition of the project's fixed participant split "
  "(2,656 participants, 5,283 eligible knees; RESULTS C-01); the validation, test and site-holdout "
  "partitions were never read. Only aggregate counts left the analysis computer. KL transitions use "
  "16,150 pairs of radiographs 6-18 months apart (C-03). Yearly KL decreases (0.8-5% per row) are reading "
  "noise: the 4-year paired readings contain none. They were folded into 'stay', which also fits the "
  "observed 4-year matrix better (maximum row distance .068 against .185 for the raw matrix; C-05, C-06). "
  "Pain transitions use 34,381 yearly WOMAC pairs (C-07); post-operative pain uses the 288 TKRs with a "
  "WOMAC visit within two years before and 6-24 months after surgery (C-08) and 747 later post-operative "
  "pairs (C-09). The observed yearly TKR probability per KL grade and pain band (188 events in 34,569 "
  "intervals; C-10, C-11) defines the 'observed OAI practice' baseline, not the dynamics.")
H("3.2 Literature parameters", 2)
P("Utilities were obtained by applying the Barton WOMAC-to-EQ-5D mapping (Model E) [1] to OAI baseline "
  "knees and averaging by pain band (L-01); the Xie mapping [2], with coefficients from Kiadaliri and "
  "Englund [3], is a sensitivity scenario (L-02). The yearly revision probability by age band was "
  "calibrated so that, with the life table, the model reproduces the lifetime revision risks by age at "
  "surgery reported by Bayliss et al. [4]; the implied 10-year revision risk from age 70 is 3.5% against "
  "3.9% reported (L-03, L-04). Peri-operative mortality is from Losina et al. [6] (range from Hunt et al. "
  "[5]), and background mortality from the US 2021 life table [7]. Every DOI was checked against "
  "Crossref.")
H("3.3 Simulators and tests", 2)
P("The tabular MDP is stored as two 1,401 x 1,401 transition matrices and an expected-reward table "
  "(code/kneecare/mdp.py). The Gymnasium environment samples from exactly these arrays, so the answer key "
  "and the simulator cannot drift apart. Nine unit tests check that rows sum to one, that the terminal "
  "state absorbs, that TKR is a no-op where not allowed, that value and policy iteration agree, and that "
  "Monte Carlo returns of the 'never' and optimal policies over 20,000 episodes agree with exact policy "
  "evaluation within four standard errors. For the continuous simulator, start pain-band shares are "
  ".442/.328/.199/.032 against .446/.350/.151/.053 in OAI, and the pain-free share in the first four "
  "simulated years is .445 against .502 observed (S-07, S-08); the remaining gap is a limitation.")

# ======================================================================= 4
H("4. Methodology")
H("4.1 Answer key: dynamic programming", 2)
P("Value iteration (Lecture 3) repeats the Bellman optimality backup v(s) <- max_a [r(s, a) + gamma sum_s' "
  "p(s' | s, a) v(s')] until the largest change is below 1e-12. Because age increases every step the MDP "
  "is acyclic in age, and 51 sweeps suffice; policy iteration reaches the same policy in 5 iterations, and "
  "the two value functions differ by 9e-15 (S-01, S-02). Any policy, deterministic or stochastic, is "
  "evaluated exactly by solving v_pi = r_pi + gamma P_pi v_pi. The discounted visitation d* of the optimal "
  "policy weights the agreement metric.")
H("4.2 Tabular model-free control", 2)
P("The four tabular agents of Lecture 5 share one training loop and differ only in the TD target: SARSA "
  "uses the next action actually taken (on-policy); Q-learning uses the maximum over next actions "
  "(off-policy, learns q* while exploring) [9]; Expected SARSA uses the expectation under the "
  "epsilon-greedy policy, which removes the variance of the sampled next action [10]; Double Q-learning "
  "keeps two tables, one selecting and the other evaluating the next action, to remove the maximisation "
  "bias of Q-learning [11]. Exploration is epsilon-greedy with epsilon_k = max(eps_min, 1/(1 + k/500)) over "
  "episodes k; step sizes are alpha = 1/N(s, a)^omega, which satisfy the Robbins-Monro conditions for "
  "0.5 < omega <= 1 (Lecture 5, slides 12 and 25). Each run lasts one million episodes (about 22 million "
  "transitions) and is evaluated exactly every 20,000 episodes.")
P("Two lessons from the first runs shaped the defaults (D-024). With alpha = 1/N the tables stayed biased "
  "by several QALYs: early targets bootstrapped from zero-initialised neighbours are averaged in forever. "
  "With exploration decaying to zero, late-life native states were rarely reached. A floor on epsilon and "
  "a step size between 1/N^0.6 and 1/N^0.8 fixed both, at the price that the schedule is not GLIE, so SARSA "
  "and Expected SARSA learn the value of the exploring policy rather than q*. This is reported as the "
  "on-policy effect, not hidden.")
H("4.3 Deep and policy-gradient agents", 2)
P("DQN [12] uses a two-layer multilayer perceptron (64 units, ReLU), an experience-replay buffer, a target "
  "network copied every few thousand steps, the Huber loss and Adam (Lecture 6, slides 60-62; Lecture 9). "
  "Double DQN [13] selects the next action with the online network and evaluates it with the target "
  "network. The policy-gradient agent is the one-step actor-critic of Lecture 7-8 (9.pdf, slide 40): the "
  "critic learns v(s) by TD(0), and the TD error r + gamma v(s') - v(s) is the advantage that scales the "
  "actor's step along grad log pi(a | s), with an entropy bonus. It was preferred to REINFORCE [14] because "
  "Monte Carlo returns over up to 50 yearly steps are very noisy compared with the small differences "
  "between actions, and the lecture recommends bootstrapping to reduce variance (D-025). Sixteen "
  "environment copies run in lockstep so each update averages 16 transitions. Every deep agent receives "
  "the same environment-step budget, and DQN is also trained on the tabular simulator (13 features) as a "
  "check against the answer key.")
H("4.4 Evaluation metrics", 2)
P("Fixed before training (MDP_SPEC section 5): the value J of the greedy policy; the value gap J* - J; "
  "cumulative regret of the behaviour policy; sample efficiency (episodes to reach 99% of J*, and to a "
  "0.02 and a 0.01 QALY gap); and agreement with the optimal action weighted by the optimal visitation d* "
  "over decision states. Every agent result is the mean over 10 seeds with a t-based 95% interval.")
H("4.5 Hyperparameter protocol", 2)
P("The protocol was fixed before running (D-027). Tabular agents: a full grid of step size (constant 0.05, "
  "1/N^0.6, 1/N^0.8) x exploration floor (0.05, 0.1, 0.2) x the agent's own discount (0.95, 0.97, 0.99) x "
  "initial Q (0 or an optimistic 20), 54 settings x 5 seeds x 300,000 episodes for every agent (1,080 "
  "runs); evaluation always uses the true discount. Deep agents: a random search over 10 settings sampled "
  "once with a fixed seed, 5 seeds each, 150,000 steps; DQN and Double DQN share the same 10 settings, and "
  "the actor-critic searches its two learning rates, the baseline on or off, the entropy bonus and the "
  "width. The selected settings were then re-run with 10 fresh seeds at the full budget, and only those "
  "runs enter the headline comparison.")

# ======================================================================= 5
H("5. Results")
H("5.1 The answer key and the baselines", 2)
P("The optimal policy reaches J* = 11.177 discounted QALYs from the OAI baseline distribution (S-01). It "
  "operates on KL 3-4 knees at any pain above band 0, on KL 2 knees with severe pain before age 68 and with "
  "moderate or worse pain from 68 to 90 (S-11), and never on KL 0-1 knees, where surgery is not offered (Figure 7, left). Never operating loses 0.170 QALY per knee and the stochastic pattern observed in OAI loses 0.114, "
  "because it operates in 0.9% of native knee-years against 4.7% for pi* (S-03, S-04, S-06). A simple rule, "
  "'operate when KL >= 2 and pain band >= 2', is within 0.007 QALY of the optimum (S-05). The value "
  "landscape is therefore flat near the optimum: half of the visit-weighted decision states have an "
  "action gap |q*(s, TKR) - q*(s, wait)| below 0.037 QALY (T-07). Table 2 collects every policy.")
rows = []
for r in head:
    if r["simulator"] != "tabular":
        continue
    jm = f"{float(r['J_mean']):.3f}" + (f" ± {float(r['J_ci95']):.4f}" if float(r["J_ci95"]) > 0 else "")
    gap = f"{float(r['gap_or_diff_vs_rule']):.4f}" + (f" ± {float(r['gap_ci95']):.4f}" if float(r["gap_ci95"]) > 0 else "")
    ag = f"{float(r['agreement']):.3f}" + (f" ± {float(r['agreement_ci95']):.3f}" if r["agreement_ci95"] else "") if r["agreement"] else ""
    rows.append([r["policy"], jm, gap, ag, r["median_to_gap_0.02"], r["train_time_s"]])
T(["Policy (tabular simulator)", "J (QALY)", "Gap to J*", "Agreement with pi*", "Median episodes to gap <= 0.02",
   "Train time (s)"], rows,
  "Headline comparison on the tabular simulator: exact values; learned agents with their selected settings, "
  "mean ± 95% interval over 10 seeds (results/headline.csv; RESULTS S-01 to S-05, F-01 to F-04, D-05).",
  widths=[1.9, 1.15, 1.05, 1.05, 1.05, 0.6], size=8)
H("5.2 Tabular agents", 2)
P("All four agents reach 99% of J* within the first 250 episodes (F-05), but this says little, because "
  "never operating already achieves 98.5%. The informative measures are the remaining gap and the "
  "agreement (Figure 2). With the tuned settings, Q-learning ends 0.0100 ± 0.0006 QALY from the optimum "
  "with 85.3% visit-weighted agreement (96.6% on the decisive states, where the action gap is at least "
  "0.05 QALY); SARSA and Expected SARSA end at about 0.013 with 69% agreement; Double Q-learning at 0.019 "
  "with 45% (F-01 to F-03). Q-learning reaches a 0.02-QALY gap after a median of 180,000 episodes and a "
  "0.01-QALY gap in 6 of 10 seeds; none of the other agents reaches 0.01 within one million episodes "
  "(F-04, F-06).")
F("tabular_final_learning_curves.png", "Tabular agents with their selected settings: value gap of the greedy "
  "policy (left) and visit-weighted agreement with pi* (right), mean of 10 seeds with 95% bands. The dashed "
  "line is the best threshold rule.")
P("Why do they differ? Three mechanisms explain the ordering, and each is visible in the data. First, "
  "on-policy versus off-policy: with a 20% exploration floor, a waiting knee faces a random TKR in later "
  "years, so SARSA and Expected SARSA value waiting as a policy that sometimes operates at random; "
  "Q-learning evaluates the greedy continuation and is not affected. Second, the bias of the estimates: "
  "after one million episodes the d*-weighted bias of the default-setting tables is -0.04 for waiting and "
  "-0.08 for TKR in Q-learning, but -0.22 for waiting and -0.05 for TKR in Double Q-learning (T-06). Double "
  "Q-learning removes the maximisation bias of Q-learning, but here, with only two actions, that bias is "
  "small, while splitting the data over two tables slows the propagation of value along the long chain of "
  "native states. Waiting, whose value depends on many future native states, is underestimated most, so "
  "Double Q-learning operates too often. Third, rare states stay unlearned: the share of decision states "
  "with the wrong greedy action is 56-63% for states visited 1 to 9 times, against 5% (Q-learning) to "
  "38% (Double Q-learning) for states visited 10,000 times or more (F-08, Figure 4).")
F("tabular_final_regret.png", "Cumulative regret of the tuned tabular agents. Left: behaviour policy, "
  "exploration included, which grows linearly because of the 20% exploration floor. Right: sum of the value "
  "gaps of the greedy policy at each checkpoint, which bends down as the policy improves.")
P("Cumulative regret (Figure 3) separates the costs of learning: the behaviour policy's regret, about "
  "18,500 QALY over one million simulated patients for Q-learning, SARSA and Expected SARSA and 23,000 for "
  "Double Q-learning (F-07), is dominated by the deliberate 20% exploration; the greedy policy's regret "
  "bends down earliest for Q-learning.")
F("tabular_final_visits_vs_error.png", "Share of decision states whose greedy action differs from pi*, by the "
  "number of visits during training (10 seeds per agent). States that are rarely visited keep their "
  "initial, arbitrary preference.", 4.6)
H("5.3 Hyperparameter study", 2)
P("In the tabular grid every agent selected the 20% exploration floor and the agent discount 0.95; "
  "Q-learning, SARSA and Expected SARSA selected 1/N^0.8 and Double Q-learning 1/N^0.6 (H-01). Optimistic "
  "initialisation was harmful for every agent: the mean gap rose from about 0.023 to between 0.044 and "
  "0.067 QALY (H-02), because with decaying step sizes the optimism is never fully unlearned in the many "
  "rarely visited states. A slightly smaller agent discount helps because it shortens the effective "
  "horizon over which errors in bootstrapped values accumulate, while the policy is still evaluated at the "
  "true discount. Tuning improved Q-learning from a gap of 0.019 to 0.010 QALY and from 77% to 85% "
  "agreement (T-01, F-01).")
F("hparam_tabular_sensitivity.png", "Tabular grid: mean final value gap for each level of each factor, "
  "averaged over the other factors (5 seeds per setting, 300,000 episodes).")
H("5.4 Deep and policy-gradient agents", 2)
P(deep_text_placeholder := "DEEP_RESULTS_TEXT")
F("deep_final_learning_curves.png", "Deep agents with their selected settings. Left: Monte Carlo value of the "
  "greedy policy on the continuous simulator (1,000 fixed patients) with reference policies evaluated on "
  "the same patients. Right: DQN on the tabular simulator, exact value gap. Mean of 10 seeds, 95% bands.")
rows = []
for r in head:
    if r["simulator"] != "continuous":
        continue
    rows.append([r["policy"], f"{float(r['J_mean']):.3f} ± {float(r['J_ci95']):.3f}",
                 f"{float(r['gap_or_diff_vs_rule']):+.4f}" + (f" ± {float(r['gap_ci95']):.4f}" if float(r["gap_ci95"]) > 0 else ""),
                 r["train_time_s"]])
T(["Policy (continuous simulator)", "J (QALY), 20,000 patients", "Difference from best rule", "Train time (s)"], rows,
  "Continuous simulator. References: 95% interval over patients; deep agents: mean ± 95% interval over 10 "
  "seeds. Differences are paired on the same simulated patients (results/headline.csv).",
  widths=[2.4, 1.6, 1.6, 0.9], size=8)
H("5.5 Optimal, learned and observed policies", 2)
P("Figure 7 places the optimal policy, the tuned Q-learning agent and OAI practice side by side. Q-learning "
  "reproduces the broad pattern but is noisy at the edges of the operating region, mostly at KL 3-4 with "
  "no or mild pain, where action gaps are small. OAI practice is far more conservative than pi*: in the "
  "states where pi* almost always operates, observed yearly TKR probabilities are 0.203 (KL 4, severe pain), "
  "0.036 (KL 3, severe pain), 0.009 (KL 2, severe pain) and 0.011 (KL 3, mild pain) (P-01). In this model, "
  "pi* would therefore operate earlier than practice did, especially at KL 3 with mild or moderate pain. "
  "That conclusion depends on the surgery disutility and on post-operative outcomes that come from "
  "patients who chose surgery (Section 6).")
F("policy_maps_compare.png", "Policy maps for KL 2-4 by age and pain band. Left: pi* (dark = operate). "
  "Middle: share of the 10 tuned Q-learning seeds that operate. Right: observed yearly TKR probability in "
  "OAI train (by KL and pain band; not age-specific).")
H("5.6 Sensitivity analysis", 2)
P("Each literature parameter was moved to the ends of its range and the MDP re-solved exactly (Figure 8). "
  "The share of native knee-years in which pi* operates stays between 0.033 and 0.056 against 0.047 in the "
  "base case, and every scenario's pi* agrees with the base pi* on at least 91.7% of the visit-weighted "
  "decision states (V-01, V-02). Using the base policy when a scenario is true costs at most 0.003 QALY "
  "(V-03). The parameters that matter are the utility scale, the unsourced surgery disutility and "
  "peri-operative mortality; revision hazard, background mortality, the discount factor and the raw KL "
  "matrix barely move the policy. The two-way analysis (Figure 9) shows the mechanism: as d_TKR rises, "
  "surgery for KL 2 is postponed to severe pain at every age, and from d_TKR = 0.15 the KL 3 threshold "
  "rises to moderate pain from about age 64 to 80, depending on the revision hazard (V-04, V-05). Higher "
  "revision risk shifts these thresholds only slightly, because few modelled patients are young.")
F("sensitivity_tornado.png", "One-way sensitivity: share of native knee-years in which the optimal policy "
  "operates, for the low and high value of each parameter and for the alternative scenarios.", 5.6)
F("sensitivity_twoway.png", "Two-way analysis. Left: share of knee-years operated against the surgery "
  "disutility for four revision-hazard multipliers. Right: lowest pain band at which pi* operates on a KL 3 "
  "knee, by age (solid: base revision hazard; dashed: doubled).")
H("5.7 Robustness to sampling error", 2)
P("Each OAI count table was redrawn 20 times from its multinomial counts and the model re-solved (B-01 to "
  "B-04). J* varied between 11.145 and 11.214 (2.5-97.5%), the replicate optimal policy agreed with the "
  "base policy on 93% of the visit-weighted decision states on average (range 77-99%), and the tuned "
  "Q-learning agent, retrained on each replicate, again came within 0.010 QALY of that replicate's "
  "optimum with 86% agreement. The conclusions are therefore not an artefact of one sample of the OAI "
  "tables.")

# ======================================================================= 6
H("6. Discussion")
H("6.1 What the comparison shows", 2)
P("The tabular laboratory makes the textbook properties of the algorithms measurable. Off-policy "
  "Q-learning wins because it learns the value of the greedy policy while exploring heavily, and heavy "
  "exploration is what this problem needs: the decisive states are late in an episode and are reached "
  "only if earlier steps wait. The on-policy agents pay for the same exploration in their targets. Double "
  "Q-learning illustrates that a remedy for one bias (maximisation) can introduce another (slower "
  "propagation and a pessimistic tilt) when the first was not the binding problem. All agents converge "
  "quickly in value and slowly in policy, because action gaps are small relative to the noise of the "
  "returns; this is typical of clinical timing problems, where many decisions are nearly equivalent and "
  "a few matter.")
P("Function approximation did not help on this problem within the budget. On the tabular simulator DQN "
  "generalises across ages and reaches some very good policies, but its seed-to-seed variance is large, "
  "the signature of the deadly triad of bootstrapping, off-policy learning and function approximation "
  "(Lecture 6, slides 44-47). On the continuous simulator, where no table can be used, a clinical "
  "threshold rule remains the policy to beat. The actor-critic is the clearest case: its policy becomes "
  "deterministic before the critic has resolved the small advantages, and individual seeds lock into "
  "'never operate' or 'operate whenever allowed'.")
H("6.2 Comparison with existing work", 2)
P("Ferket et al. [15] used OAI data in a cost-effectiveness model and concluded that restricting TKR to "
  "more severe disease would be more efficient than current practice; Losina et al. [6] found TKR "
  "cost-effective in US Medicare patients. Our model asks a different question, the timing for one knee "
  "measured in QALYs without costs, and its optimum operates earlier than OAI practice at KL 3-4. The two "
  "are compatible: without costs, the only brake on surgery is the surgery disutility, which is unsourced "
  "here and, as Section 5.6 shows, is exactly the parameter that moves the threshold. In the RL "
  "literature, Komorowski et al. [16] learned sepsis treatment from records, and Gottesman et al. [17] "
  "warn that such retrospective policies inherit confounding. Our design avoids learning directly from "
  "records: OAI calibrates a simulator, and the agents learn by interacting with it, as in the RL for "
  "knee osteoarthritis trial design of Nguyen et al. [18].")
H("6.3 Limitations", 2)
B([("The simulator is not reality. ", "Its dynamics are tables from one cohort, and a policy that is "
    "optimal in the model has not been validated clinically."),
   ("Selection in post-operative outcomes. ", "Phi and Psi come from patients who chose and were offered "
    "surgery; patients who were not operated might do worse or better."),
   ("Unsourced disutilities. ", "d_TKR and d_rev are fallbacks; the policy at KL 2 depends on d_TKR."),
   ("Markov simplification. ", "Pain history, time since surgery, the other knee, comorbidity and "
    "patient preference are not in the state; revision depends on current age, not age at surgery."),
   ("Utilities are person-level. ", "The EQ-5D mapping values the person, but the reward is attached to "
    "one knee's pain band."),
   ("Limited deep-learning budget. ", "The deep agents had 300,000 steps and a small random search; a "
    "larger budget could change their ranking."),
   ("Continuous calibration. ", "The continuous simulator has fewer pain-free years than OAI (.445 vs "
    ".502).")])
H("6.4 Practical impact", 2)
P("The practical value is methodological. The project shows how an RL formulation of surgical timing can "
  "be anchored to an exact answer, so that claims about learned policies are checkable, and it shows that "
  "a transparent threshold rule (KL >= 2 and moderate pain) captures almost all of the attainable value "
  "in this model. The sensitivity analysis points to the evidence that would matter most for such "
  "models: the quality-of-life cost of the operation year and post-operative outcomes free of selection.")

# ======================================================================= 7
H("7. Conclusion")
P("An MDP for the timing of total knee replacement was built, calibrated on the OAI training data and "
  "published parameters, and solved exactly. Against this answer key, tabular Q-learning with a tuned "
  "exploration floor and step size learned a near-optimal policy (0.010 QALY from the optimum, 85% "
  "agreement), outperforming SARSA, Expected SARSA and Double Q-learning for reasons the course predicts: "
  "off-policy targets, estimation bias and rarely visited states. Deep agents did not beat a simple rule on "
  "the continuous version. The optimal policy is stable under resampling of the OAI tables and under most "
  "parameter changes, and moves mainly with the unsourced surgery disutility. The model is a laboratory "
  "for RL methods, not a clinical tool.")

# ======================================================================= references
H("References")
refs = [
    "Barton GR, Sach TH, Jenkinson C, Avery AJ, Doherty M, Muir KR. Do estimates of cost-utility based on the EQ-5D differ from those based on the mapping of utility scores? Health Qual Life Outcomes. 2008;6:51. doi:10.1186/1477-7525-6-51",
    "Xie F, Pullenayegum EM, Li SC, Hopkins R, Thumboo J, Lo NN. Use of a disease-specific instrument in economic evaluations: mapping WOMAC onto the EQ-5D utility index. Value Health. 2010;13(8):873-878. doi:10.1111/j.1524-4733.2010.00770.x",
    "Kiadaliri AA, Englund M. Assessing the external validity of algorithms to estimate EQ-5D-3L from the WOMAC. Health Qual Life Outcomes. 2016;14(1):141. doi:10.1186/s12955-016-0547-y",
    "Bayliss LE, Culliford D, Monk AP, et al. The effect of patient age at intervention on risk of implant revision after total replacement of the hip or knee: a population-based cohort study. Lancet. 2017;389(10077):1424-1430. doi:10.1016/S0140-6736(17)30059-4",
    "Hunt LP, Ben-Shlomo Y, Clark EM, et al. 45-day mortality after 467,779 knee replacements for osteoarthritis from the National Joint Registry for England and Wales: an observational study. Lancet. 2014;384(9952):1429-1436. doi:10.1016/S0140-6736(14)60540-7",
    "Losina E, Walensky RP, Kessler CL, et al. Cost-effectiveness of total knee arthroplasty in the United States: patient risk and hospital volume. Arch Intern Med. 2009;169(12):1113-1121. doi:10.1001/archinternmed.2009.136",
    "Arias E, Xu J, Kochanek K. United States Life Tables, 2021. National Vital Statistics Reports 72(12). Hyattsville, MD: National Center for Health Statistics; 2023. doi:10.15620/cdc:132418",
    "Sutton RS, Barto AG. Reinforcement Learning: An Introduction. 2nd ed. Cambridge, MA: MIT Press; 2018.",
    "Watkins CJCH, Dayan P. Q-learning. Mach Learn. 1992;8:279-292. doi:10.1007/BF00992698",
    "van Seijen H, van Hasselt H, Whiteson S, Wiering M. A theoretical and empirical analysis of Expected Sarsa. IEEE Symposium on Adaptive Dynamic Programming and Reinforcement Learning; 2009. doi:10.1109/ADPRL.2009.4927542",
    "van Hasselt H. Double Q-learning. Advances in Neural Information Processing Systems 23; 2010.",
    "Mnih V, Kavukcuoglu K, Silver D, et al. Human-level control through deep reinforcement learning. Nature. 2015;518:529-533. doi:10.1038/nature14236",
    "van Hasselt H, Guez A, Silver D. Deep reinforcement learning with double Q-learning. Proceedings of the AAAI Conference on Artificial Intelligence. 2016;30. doi:10.1609/aaai.v30i1.10295",
    "Williams RJ. Simple statistical gradient-following algorithms for connectionist reinforcement learning. Mach Learn. 1992;8:229-256. doi:10.1007/BF00992696",
    "Ferket BS, Feldman Z, Zhou J, Oei EH, Bierma-Zeinstra SMA, Mazumdar M. Impact of total knee replacement practice: cost effectiveness analysis of data from the Osteoarthritis Initiative. BMJ. 2017;356:j1131. doi:10.1136/bmj.j1131",
    "Komorowski M, Celi LA, Badawi O, Gordon AC, Faisal AA. The Artificial Intelligence Clinician learns optimal treatment strategies for sepsis in intensive care. Nat Med. 2018;24:1716-1720. doi:10.1038/s41591-018-0213-5",
    "Gottesman O, Johansson F, Komorowski M, et al. Guidelines for reinforcement learning in healthcare. Nat Med. 2019;25:16-18. doi:10.1038/s41591-018-0310-5",
    "Nguyen K, Nguyen HH, Panfilov E, Tiulpin A. Toward cost-efficient adaptive clinical trials in knee osteoarthritis with reinforcement learning. arXiv:2408.02349; 2024. doi:10.48550/arXiv.2408.02349",
]
for i, r_ in enumerate(refs, 1):
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.left_indent = Cm(0.8)
    p.paragraph_format.first_line_indent = Cm(-0.8)
    run = p.add_run(f"[{i}] {r_}")
    run.font.size = Pt(10)

# ======================================================================= appendices
H("Appendix A. Reproducibility")
P("Code, configuration and aggregate results are under Git in the project folder; OAI files are not. "
  "Every number in this report is listed in RESULTS.md with the script, configuration and log that "
  "produced it; every design decision is in DECISIONS.md. With the project virtual environment, the "
  "full pipeline is: calibrate_oai.py, utility_by_band.py, calibrate_revision.py (parameters); "
  "run_planning.py (answer key); run_tabular.py and run_deep.py (Sessions 4-5); run_hparam_tabular.py and "
  "run_hparam_deep.py (tuning); run_tabular.py configs/tabular_final.yaml and run_deep.py "
  "configs/deep_final.yaml (headline runs); run_early.py, run_policy_maps.py, run_sensitivity.py, "
  "run_bootstrap.py and run_headline.py (evaluation); make_report.py (this document). All scripts are "
  "seeded, run on a CPU and take minutes each; the test suite runs with pytest.", size=11)
H("Appendix B. OAI acknowledgement and use of AI assistance")
P("The data used in this project were obtained from the Osteoarthritis Initiative (OAI) database, "
  "available for public access at https://nda.nih.gov/oai/. The OAI is a public-private partnership "
  "comprising five contracts (N01-AR-2-2258; N01-AR-2-2259; N01-AR-2-2260; N01-AR-2-2261; N01-AR-2-2262) "
  "funded by the National Institutes of Health, a branch of the Department of Health and Human Services, "
  "and conducted by the OAI Study Investigators. Private funding partners include Merck Research "
  "Laboratories; Novartis Pharmaceuticals Corporation, GlaxoSmithKline; and Pfizer, Inc. Private sector "
  "funding for the OAI is managed by the Foundation for the National Institutes of Health. This manuscript "
  "was prepared using an OAI public use data set and does not necessarily reflect the opinions or views of "
  "the OAI investigators, the NIH, or the private funding partners.", size=11)
P("AI assistance: an AI assistant (Claude, Anthropic) was used to draft code, run experiments and draft "
  "text under the author's direction; the record of what it did is kept in DECISIONS.md. The author "
  "designed the study, checked the decisions and results, and is responsible for the content.", size=11)


def finish(deep_text):
    for p in doc.paragraphs:
        if p.text == "DEEP_RESULTS_TEXT":
            p.runs[0].text = deep_text
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    doc.save(OUT)
    print("saved", OUT)


def deep_paragraph():
    dt = hd["DQN (13 features)|tabular"]
    rule = hd["Rule: KL >= 2 and pain band >= 2|continuous"]
    pis = hd["Tabular pi* applied to binned pain|continuous"]
    nev = hd["Never operate|continuous"]
    txt = (f"On the tabular simulator, DQN with 13 hand-made features ends {float(dt['gap_or_diff_vs_rule']):.3f} "
           f"± {float(dt['gap_ci95']):.3f} QALY from J* with {float(dt['agreement']):.2f} agreement (Table 2): "
           "some seeds find policies as good as tuned Q-learning with far fewer transitions, others are poor, so "
           "the average is worse and much more variable. On the continuous simulator the best threshold rule "
           f"reaches {float(rule['J_mean']):.3f} QALY on the 20,000 evaluation patients, the tabular pi* applied "
           f"to binned pain {float(pis['J_mean']):.3f} and never operating {float(nev['J_mean']):.3f} (Table 3). ")
    parts = []
    for a in ("DQN", "Double DQN", "Actor-critic (one-step)"):
        r = hd[a + "|continuous"]
        parts.append(f"{a} {float(r['gap_or_diff_vs_rule']):+.3f} ± {float(r['gap_ci95']):.3f}")
    txt += ("Relative to the rule, on the same patients, the deep agents end at " + "; ".join(parts) +
            " QALY. None of them beats the rule; the actor-critic is the most unstable, because its policy "
            "becomes deterministic before the small advantages are resolved, and individual seeds lock into "
            "'never operate' or 'operate whenever allowed' (6 of 10 seeds; D-08).")
    return txt


if __name__ == "__main__":
    finish(deep_paragraph())
