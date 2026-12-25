"""Draws figures/mdp_diagram.png: the MDP in one picture (states, actions, transitions, rewards)."""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kneecare import plotstyle  # noqa: E402
from kneecare.params import ROOT  # noqa: E402

plotstyle.apply()
fig, ax = plt.subplots(figsize=(10, 4.6))
ax.set_xlim(0, 10)
ax.set_ylim(0, 4.6)
ax.axis("off")
B = {"N": (0.3, 2.2, 2.9, 1.5), "P": (4.2, 2.4, 2.4, 1.1), "R": (7.6, 2.4, 2.1, 1.1), "D": (4.2, 0.2, 2.4, 0.9)}
txt = {"N": "Native knee\n(age, KL 0-4, pain band 0-3)\nactions: wait / TKR (KL >= 2)",
       "P": "Primary TKR\n(age, pain band)", "R": "Revised TKR\n(age, pain band)",
       "D": "Dead or age 95\n(terminal, value 0)"}
cols = {"N": plotstyle.SERIES[0], "P": plotstyle.SERIES[2], "R": plotstyle.SERIES[1], "D": "#9c9c9c"}
for k, (x, y, w, h) in B.items():
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05", fc=cols[k], ec="none", alpha=0.18))
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05", fc="none", ec=cols[k], lw=1.5))
    ax.text(x + w / 2, y + h / 2, txt[k], ha="center", va="center", fontsize=9, color=plotstyle.TEXT)


def arrow(a, b, label, rad=0.0, lx=0, ly=0):
    ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="-|>", color=plotstyle.TEXT2, lw=1.2,
                                                    connectionstyle=f"arc3,rad={rad}"))
    ax.text((a[0] + b[0]) / 2 + lx, (a[1] + b[1]) / 2 + ly, label, fontsize=8, color=plotstyle.TEXT, ha="center")


arrow((3.25, 3.0), (4.15, 3.0), "TKR\npain ~ Phi\n(OAI)", ly=-0.75)
arrow((6.65, 3.0), (7.55, 3.0), "revision\nh(age)\n(Bayliss)", ly=-0.75)
arrow((1.0, 3.75), (2.6, 3.75), "", rad=-0.6)
ax.text(1.8, 4.35, "wait: KL ~ K, pain ~ Pi_KL (OAI)", fontsize=8, ha="center", color=plotstyle.TEXT)
ax.text(5.4, 3.85, "no revision: pain ~ Psi (OAI)", fontsize=8, ha="center", color=plotstyle.TEXT)
arrow((2.6, 2.15), (4.15, 0.7), "death q(age)\n(+ mu_op if TKR)", lx=0.55, ly=0.05)
arrow((5.4, 2.35), (5.4, 1.15), "death", lx=0.3)
arrow((8.6, 2.35), (6.65, 0.7), "death", lx=0.3, ly=-0.1)
ax.text(1.75, 0.65, "Reward each year: u(pain band)\n(Barton EQ-5D map);\nminus d_TKR in the year of TKR,\nminus d_rev in the year of revision;\ngamma = 0.97",
        ha="center", va="center", fontsize=8, color=plotstyle.TEXT)
ax.text(8.6, 0.6, "one step = one year\nstart: OAI train baseline\nknees, ages 45-79", fontsize=8, ha="center",
        color=plotstyle.TEXT2)
fig.savefig(os.path.join(ROOT, "figures", "mdp_diagram.png"), bbox_inches="tight")
