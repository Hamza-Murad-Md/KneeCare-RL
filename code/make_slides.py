"""Session 9: build slides/KneeCare_RL_slides.pptx (13 slides, 16:9, speaker notes for ~13 minutes).

Numbers come from RESULTS.md (IDs in the notes) or from results/headline.csv; figures from figures/.
Usage: .venv\\Scripts\\python.exe code\\make_slides.py
"""
import csv
import os
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kneecare.params import ROOT  # noqa: E402

FIG = os.path.join(ROOT, "figures")
OUT = os.path.join(ROOT, "slides", "KneeCare_RL_slides.pptx")
NAVY = RGBColor(0x1B, 0x33, 0x4A)
TEAL = RGBColor(0x2A, 0x7F, 0x8E)
CORAL = RGBColor(0xD9, 0x6C, 0x4F)
INK = RGBColor(0x22, 0x22, 0x22)
GREY = RGBColor(0x5F, 0x66, 0x6D)
LIGHT = RGBColor(0xEE, 0xF3, 0xF6)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
HEAD, BODY = "Cambria", "Calibri"

head = {r["policy"] + "|" + r["simulator"]: r for r in csv.DictReader(open(os.path.join(ROOT, "results", "headline.csv")))}
prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
W, H = 13.333, 7.5


def bg(slide, color):
    f = slide.background.fill
    f.solid()
    f.fore_color.rgb = color


def text(slide, x, y, w, h, runs, size=16, color=INK, font=BODY, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    paras = runs if isinstance(runs, list) else [runs]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(8)
        segs = para if isinstance(para, tuple) and isinstance(para[0], tuple) else (para,)
        for seg in segs:
            t, kw = (seg, {}) if isinstance(seg, str) else seg
            r = p.add_run()
            r.text = t
            r.font.size = Pt(kw.get("size", size))
            r.font.bold = kw.get("bold", bold)
            r.font.name = kw.get("font", font)
            r.font.color.rgb = kw.get("color", color)
            r.font.italic = kw.get("italic", False)
    return tb


def title(slide, t, dark=False):
    text(slide, 0.6, 0.35, W - 1.2, 0.9, t, size=34, color=WHITE if dark else NAVY, font=HEAD, bold=True)


def card(slide, x, y, w, h, fill=LIGHT):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.adjustments[0] = 0.08
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    s.line.fill.background()
    s.shadow.inherit = False
    return s


def stat(slide, x, y, w, big, label, color=TEAL, dark=False):
    text(slide, x, y, w, 0.9, big, size=44, color=color, font=HEAD, bold=True)
    text(slide, x, y + 0.95, w, 0.9, label, size=14, color=WHITE if dark else GREY)


def pic(slide, name, x, y, w=None, h=None):
    path = os.path.join(FIG, name)
    iw, ih = Image.open(path).size
    if w and h:
        if iw / ih > w / h:
            h = w * ih / iw
        else:
            w = h * iw / ih
    elif w:
        h = w * ih / iw
    else:
        w = h * iw / ih
    return slide.shapes.add_picture(path, Inches(x), Inches(y), Inches(w), Inches(h))


def footer(slide, n, dark=False):
    text(slide, 0.6, H - 0.45, 9, 0.3, "Simulator calibrated on OAI data; not a clinically validated policy.",
         size=10, color=LIGHT if dark else GREY)
    text(slide, W - 1.2, H - 0.45, 0.6, 0.3, str(n), size=10, color=LIGHT if dark else GREY, align=PP_ALIGN.RIGHT)


def new(notes, dark=False):
    s = prs.slides.add_slide(BLANK)
    bg(s, NAVY if dark else WHITE)
    s.notes_slide.notes_text_frame.text = notes
    return s


n = 0
# 1 --------------------------------------------------------------- title
n += 1
s = new("Good morning. My name is Hamza Murad; I am an orthopaedic and hand surgeon. The question of this project is "
        "one I face in clinic: when should a knee with osteoarthritis be replaced? I built a simulator of that decision "
        "from the Osteoarthritis Initiative, solved it exactly, and then asked how well the reinforcement-learning agents "
        "of this course learn the same answer from experience alone. Everything you will see is a model; it is calibrated "
        "on real data, but it is not a treatment recommendation. (About 40 seconds.)", dark=True)
text(s, 0.8, 1.6, 11.5, 1.6, "When to replace the knee", size=48, color=WHITE, font=HEAD, bold=True)
text(s, 0.8, 2.75, 11.5, 1.2, "Reinforcement learning on an OAI-calibrated simulator of total knee replacement timing",
     size=24, color=LIGHT)
text(s, 0.8, 4.6, 11.5, 1.2, ["Hamza Murad", "Introduction to Reinforcement Learning (214.3704), University of Haifa, December 2026"],
     size=16, color=LIGHT)
footer(s, n, dark=True)

# 2 --------------------------------------------------------------- question
n += 1
s = new("Total knee replacement relieves pain, but timing is a trade-off over decades. Operating early buys pain-free "
        "years, but costs a recovery period, a small operative mortality and, in the young, a high lifetime risk of "
        "revision. Waiting avoids that but leaves the patient in pain while the joint degenerates. In the OAI training "
        "data, surgeons operated in under one percent of knee-years, even in severe disease: only about one in five knees "
        "with grade 4 osteoarthritis and severe pain was replaced in a given year. Decisions that pay off years later, "
        "under uncertainty, are exactly what a Markov decision process describes. (About 60 seconds.)")
title(s, "A decision with consequences decades later")
for i, (big, lab) in enumerate((("0.9%", "of native knee-years in OAI practice ended in TKR (RESULTS S-06)"),
                                 ("0.20", "yearly TKR probability for KL 4 knees with severe pain in OAI (C-11)"),
                                 ("27.5%", "lifetime revision risk after TKR at age 52, against 5% at age 70 (Bayliss)"))):
    card(s, 0.6 + i * 4.1, 1.8, 3.8, 2.6)
    stat(s, 0.85 + i * 4.1, 2.0, 3.4, big, lab, color=CORAL if i == 0 else TEAL)
text(s, 0.6, 4.8, 12, 1.6, ["Operate early: more pain-free years, but surgery, operative risk and revision.",
                            "Wait: no surgical risk, but years of pain while the joint degenerates."], size=18)
footer(s, n)

# 3 --------------------------------------------------------------- MDP
n += 1
s = new("Here is the whole MDP. One step is one year, one episode is one knee from the start age until death or age 95. "
        "The state is age, Kellgren-Lawrence grade, a WOMAC pain band and the implant status, 1,401 states in total. "
        "The only choice is on a native knee: wait or replace, and replacement is offered from KL 2 upwards. The reward "
        "is the health utility of the pain band each year, minus a one-time loss for the surgery year and for a revision "
        "year, discounted at 3 percent. So the return is discounted quality-adjusted life years. (About 75 seconds.)")
title(s, "The MDP in one picture")
pic(s, "mdp_diagram.png", 0.6, 1.35, w=8.3)
card(s, 9.2, 1.5, 3.55, 3.9)
text(s, 9.4, 1.65, 3.2, 4.6, [(("State  ", {"bold": True, "color": NAVY}), "age, KL 0-4, pain band 0-3, implant: 1,401 states"),
                              (("Action  ", {"bold": True, "color": NAVY}), "wait or TKR, native knee with KL >= 2"),
                              (("Reward  ", {"bold": True, "color": NAVY}), "utility of the pain band; minus surgery and revision losses"),
                              (("Return  ", {"bold": True, "color": NAVY}), "discounted QALYs, gamma = 0.97")], size=15)
footer(s, n)

# 4 --------------------------------------------------------------- calibration
n += 1
s = new("The dynamics come from the OAI training partition only; the test and site-holdout partitions were never read, "
        "and only aggregate counts left the analysis computer. Sixteen thousand radiograph pairs give the yearly KL "
        "matrix, thirty-four thousand WOMAC pairs give pain transitions by grade, and 288 replaced knees give pain after "
        "surgery. Utilities come from a published WOMAC to EQ-5D mapping, revision risk is calibrated to the Bayliss "
        "registry study, and mortality is the US life table. Two values, the quality-of-life loss of surgery and of "
        "revision, could not be sourced, so they are flagged and tested over wide ranges. (About 70 seconds.)")
title(s, "How OAI calibrates the simulator")
rows = [("16,150", "yearly KL radiograph pairs", "K"), ("34,381", "yearly WOMAC pain pairs by KL", "Pi_k"),
        ("288", "replaced knees with pre- and post-op pain", "Phi"), ("4,947", "baseline knees for the start state", "d0")]
for i, (big, lab, sym) in enumerate(rows):
    card(s, 0.6 + (i % 2) * 3.3, 1.5 + (i // 2) * 2.35, 3.1, 2.1)
    stat(s, 0.8 + (i % 2) * 3.3, 1.6 + (i // 2) * 2.35, 2.8, big, f"{lab} ({sym})")
card(s, 7.4, 1.5, 5.35, 4.45)
text(s, 7.6, 1.65, 5.0, 4.2, [(("Training partition only. ", {"bold": True, "color": NAVY}), "2,656 participants; aggregate counts only."),
                              (("Literature. ", {"bold": True, "color": NAVY}), "Barton EQ-5D map, Bayliss revision risk, US 2021 life table, Losina operative mortality."),
                              (("Flagged. ", {"bold": True, "color": CORAL}), "Surgery and revision QALY losses: no source found; tested 0-0.20."),
                              (("Checked. ", {"bold": True, "color": NAVY}), "Simulator returns match exact values within 4 standard errors.")], size=15)
footer(s, n)

# 5 --------------------------------------------------------------- answer key
n += 1
s = new("Because the tabular model is small, value iteration solves it exactly in 51 sweeps, and policy iteration gives "
        "the identical policy. This is the answer key. The optimal policy operates on grade 3 and 4 knees as soon as "
        "there is any pain, and on grade 2 knees only with severe pain, or moderate pain after 68. Never operating loses "
        "0.17 QALY per knee, the pattern seen in OAI loses 0.11, and a simple rule, KL 2 or more with moderate pain, is "
        "within 0.007 of the optimum. Note how flat this landscape is: half of the decisions differ by less than 0.04 QALY. "
        "That will matter for learning. (About 70 seconds.)")
title(s, "The answer key: value iteration")
pic(s, "policy_map.png", 0.6, 1.3, w=12.1, h=3.0)
for i, (big, lab, col) in enumerate((("11.177", "J*, discounted QALYs (S-01)", TEAL),
                                      ("0.007", "QALY lost by the rule KL >= 2 and pain band >= 2 (S-05)", TEAL),
                                      ("0.114", "QALY lost by the OAI practice pattern (S-04)", CORAL))):
    card(s, 0.6 + i * 4.1, 4.55, 3.8, 2.2)
    stat(s, 0.85 + i * 4.1, 4.7, 3.4, big, lab, color=col)
footer(s, n)

# 6 --------------------------------------------------------------- agents
n += 1
s = new("I compared seven learners against that answer key. Four tabular methods from lesson five: SARSA, which is "
        "on-policy; Q-learning, which is off-policy; Expected SARSA; and Double Q-learning. Then DQN with replay and a "
        "target network, Double DQN, and a one-step actor-critic, which I chose over REINFORCE because the returns are "
        "long and noisy and the lecture recommends bootstrapping to reduce variance. Hyperparameters were tuned on a fixed "
        "protocol with the same budget for every agent, and the final runs use ten fresh seeds. (About 60 seconds.)")
title(s, "Seven agents, one protocol")
cols = (("Tabular (lesson 5)", ["SARSA (on-policy)", "Q-learning (off-policy)", "Expected SARSA", "Double Q-learning"]),
        ("Function approximation (lessons 6-9)", ["DQN: replay + target network", "Double DQN", "One-step actor-critic"]),
        ("Protocol", ["Grid: 54 settings x 5 seeds (tabular)", "Random search: 10 x 5 (deep)", "Final: 10 fresh seeds, 95% CI",
                      "Metrics: value gap, regret, agreement"]))
for i, (hd, items) in enumerate(cols):
    card(s, 0.6 + i * 4.1, 1.5, 3.8, 3.6)
    text(s, 0.85 + i * 4.1, 1.65, 3.4, 0.6, hd, size=18, color=NAVY, font=HEAD, bold=True)
    text(s, 0.85 + i * 4.1, 2.45, 3.4, 3.8, items, size=16)
text(s, 0.6, 5.5, 12.1, 1.0, "Same simulator, same legal-action mask, every policy evaluated at gamma = 0.97 against the "
     "exact optimum.", size=18, color=NAVY, font=HEAD, bold=True)
footer(s, n)

# 7 --------------------------------------------------------------- tabular result
n += 1
q = head["Q-learning|tabular"]
s = new("This is the headline result for the tabular agents. All of them reach 99 percent of the optimum within a few "
        "hundred episodes, but that is easy: never operating already gets 98.5 percent. What separates them is the "
        f"remaining gap and the agreement with the optimal action. Tuned Q-learning ends {float(q['gap_or_diff_vs_rule']):.3f} QALY from "
        f"the optimum and picks the optimal action in {100 * float(q['agreement']):.0f} percent of the visit-weighted decisions. SARSA "
        "and Expected SARSA reach about 0.013, and Double Q-learning stays at 0.019. (About 60 seconds; RESULTS F-01 to F-05.)")
title(s, "Q-learning gets closest to the optimum")
pic(s, "tabular_final_learning_curves.png", 0.6, 1.45, w=8.9)
stat(s, 9.9, 1.6, 3.0, f"{float(q['gap_or_diff_vs_rule']):.3f}", "QALY gap of tuned Q-learning, 10 seeds (F-01)")
stat(s, 9.9, 3.35, 3.0, f"{100 * float(q['agreement']):.0f}%", "visit-weighted agreement with pi* (F-02)")
footer(s, n)

# 8 --------------------------------------------------------------- why
n += 1
s = new("Why this order? Three reasons, all from the course. First, on- versus off-policy: with twenty percent "
        "exploration, SARSA values waiting as a policy that sometimes operates at random later, so it learns the value of "
        "its exploring policy; Q-learning learns the greedy one. Second, bias: Double Q-learning removes maximisation bias, "
        "but with two actions that bias is small, while splitting data over two tables makes it underestimate waiting by "
        "0.22 QALY, so it operates too often. Third, rare states: states seen fewer than ten times have the wrong action "
        "more than half the time. (About 75 seconds; T-06, Figure of visits.)")
title(s, "Why the agents differ")
pic(s, "tabular_final_visits_vs_error.png", 7.3, 1.4, w=5.5)
for i, (hd, body) in enumerate((("On- vs off-policy", "SARSA learns the value of its exploring policy; Q-learning learns the greedy one."),
                                ("Estimation bias", "Double Q underestimates waiting (-0.22 vs -0.05 QALY) and over-operates."),
                                ("Rare states", "Few visits, wrong action: the error rate falls with visit count."))):
    card(s, 0.6, 1.45 + i * 1.7, 6.3, 1.5)
    text(s, 0.8, 1.55 + i * 1.7, 6.0, 1.4, [((hd, {"bold": True, "color": NAVY, "size": 18}),), body], size=15)
footer(s, n)

# 9 --------------------------------------------------------------- deep
n += 1
r = head["Rule: KL >= 2 and pain band >= 2|continuous"]
d = {a: head[a + "|continuous"] for a in ("DQN", "Double DQN", "Actor-critic (one-step)")}
s = new("On the continuous simulator, with raw pain, age and BMI, tables are impossible and only function approximation "
        "can learn. There is no exact optimum here, so I compare with reference policies on the same twenty thousand "
        f"simulated patients. The simple rule reaches {float(r['J_mean']):.2f} QALY. None of the deep agents beats it: "
        + "; ".join(f"{a} ends {float(x['gap_or_diff_vs_rule']):+.3f}" for a, x in d.items()) +
        ". The curves are noisy from seed to seed, which is the deadly triad of lesson six, and the actor-critic often "
        "collapses to never or always operating before the small advantages are learned. (About 70 seconds.)")
title(s, "Deep agents do not beat a simple rule")
pic(s, "deep_final_learning_curves.png", 0.6, 1.45, w=8.9)
stat(s, 9.9, 1.6, 3.0, f"{float(d['Double DQN']['gap_or_diff_vs_rule']):+.3f}", "QALY, best deep agent vs the rule (Double DQN)", color=CORAL)
text(s, 9.9, 3.4, 3.0, 2.5, ["Deadly triad: bootstrapping + off-policy + function approximation",
                             "Actor-critic: 6 of 10 seeds collapse to 'never' or 'always' (D-08)"], size=15)
footer(s, n)

# 10 -------------------------------------------------------------- policy maps
n += 1
s = new("Here is the optimal policy, tuned Q-learning and OAI practice side by side, for grades 2 to 4. Q-learning "
        "reproduces the shape but is noisy where the action gaps are small. OAI practice is far more conservative: where "
        "the model's optimum almost always operates, the observed yearly probability is 20 percent for grade 4 with severe "
        "pain and under 4 percent for grade 3. Within this model, the optimum operates earlier than practice did. Whether "
        "that is real depends on the surgery disutility and on outcomes that come from patients who chose surgery. "
        "(About 65 seconds; P-01.)")
title(s, "Optimal, learned and observed policies")
pic(s, "policy_maps_compare.png", 0.6, 1.3, w=12.1, h=5.55)
footer(s, n)

# 11 -------------------------------------------------------------- sensitivity
n += 1
s = new("I re-solved the model at both ends of every literature parameter. The optimal policy keeps operating in 3 to 6 "
        "percent of knee-years, and agrees with the base policy in at least 92 percent of decisions; using the base policy "
        "when a scenario is true costs at most 0.003 QALY. What moves it is the utility scale and the unsourced surgery "
        "disutility: as the cost of the operation year rises, grade 2 surgery waits for severe pain, and from 0.15 QALY "
        "the grade 3 threshold rises too. Resampling the OAI tables twenty times gave the same picture. (About 70 seconds; "
        "V-01 to V-05, B-01 to B-04.)")
title(s, "What would change the policy")
pic(s, "sensitivity_tornado.png", 0.6, 1.4, w=6.1)
pic(s, "sensitivity_twoway.png", 6.9, 1.6, w=5.9)
text(s, 6.9, 4.4, 5.9, 2.0, [(("Robust: ", {"bold": True, "color": NAVY}), "revision risk, mortality, discount, KL matrix, OAI resampling (93% agreement)."),
                             (("Moves it: ", {"bold": True, "color": CORAL}), "utility scale and the unsourced surgery disutility.")], size=15)
footer(s, n)

# 12 -------------------------------------------------------------- limits
n += 1
s = new("The limits, plainly. This is a simulator, not reality. Post-operative outcomes come from patients who chose "
        "surgery, so they may be optimistic or pessimistic for others. Two disutilities are unsourced. The state leaves out "
        "pain history, the other knee, comorbidity and preference. The utilities value the person, but I attach them to one "
        "knee. And the deep agents had a modest budget. None of this is a clinical recommendation. (About 50 seconds.)")
title(s, "Limits")
items = (("Simulator, not reality", "calibrated on one cohort; not clinically validated"),
         ("Selection", "post-operative outcomes from patients who chose surgery"),
         ("Unsourced", "surgery and revision QALY losses are fallbacks"),
         ("Markov state", "no pain history, other knee, comorbidity or preference"),
         ("Person vs knee", "EQ-5D values the person; reward attached to one knee"),
         ("Budget", "deep agents: 300k steps, 10-setting search"))
for i, (hd, body) in enumerate(items):
    x, y = 0.6 + (i % 3) * 4.1, 1.5 + (i // 3) * 2.45
    card(s, x, y, 3.8, 1.9)
    text(s, x + 0.2, y + 0.15, 3.4, 1.9, [((hd, {"bold": True, "color": NAVY, "size": 18}),), body], size=15)
footer(s, n)

# 13 -------------------------------------------------------------- take-home
n += 1
s = new("To finish. The exact answer key turned this into a laboratory: it showed that off-policy Q-learning with enough "
        "exploration learns a near-optimal timing policy, that the on-policy methods learn the value of their own "
        "exploration, that Double Q-learning pays for a bias this problem does not have, and that deep agents do not yet "
        "beat a transparent clinical rule. The take-home line: in this model, a simple rule, KL 2 or more with moderate "
        "pain, captures almost all the attainable value, and the number that would most change the answer is the quality "
        "of life lost in the year of surgery. Thank you. (About 50 seconds; total about 13 minutes.)", dark=True)
text(s, 0.8, 1.3, 11.8, 1.0, "Take-home", size=34, color=WHITE, font=HEAD, bold=True)
text(s, 0.8, 2.4, 11.8, 2.2, "In this OAI-calibrated model, a simple rule (KL >= 2 and moderate pain) captures almost all "
     "the attainable value; tabular Q-learning learns it, deep agents do not yet beat it, and the cost of the surgery "
     "year is the evidence that would change the answer.", size=24, color=WHITE)
text(s, 0.8, 5.0, 11.8, 1.6, ["Data: Osteoarthritis Initiative (OAI), a public-private partnership funded by the NIH (contracts "
                              "N01-AR-2-2258 to N01-AR-2-2262) and private partners; this work does not necessarily reflect the "
                              "views of the OAI investigators, the NIH or the private funding partners."], size=12, color=LIGHT)
footer(s, n, dark=True)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
prs.save(OUT)
print("saved", OUT, "slides:", n)
