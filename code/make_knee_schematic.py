"""Schematic (not anatomical, not patient data) of a normal knee, an osteoarthritic knee before TKR,
and a knee after total knee replacement. Output: figures/knee_schematic.png
Usage: .venv\\Scripts\\python.exe code\\make_knee_schematic.py
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon, Ellipse, Rectangle

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kneecare import plotstyle  # noqa: E402
from kneecare.params import ROOT  # noqa: E402

BONE, EDGE, CART, METAL, POLY = "#EFE6D2", "#8C7B5A", "#7FB8E6", "#9AA3AD", "#FFFFFF"


def femur(ax, gap_top):
    ax.add_patch(Rectangle((-0.55, gap_top + 0.55), 1.1, 2.0, fc=BONE, ec=EDGE, lw=1.5))
    for x in (-0.45, 0.45):
        ax.add_patch(Ellipse((x, gap_top + 0.45), 0.95, 0.9, fc=BONE, ec=EDGE, lw=1.5))
    ax.add_patch(Rectangle((-0.53, gap_top + 0.5), 1.06, 0.4, fc=BONE, ec="none"))


def tibia(ax, top):
    ax.add_patch(FancyBboxPatch((-0.95, top - 0.35), 1.9, 0.35, boxstyle="round,pad=0.02", fc=BONE, ec=EDGE, lw=1.5))
    ax.add_patch(Polygon([(-0.95, top - 0.33), (0.95, top - 0.33), (0.5, top - 1.0), (0.5, top - 1.7),
                          (-0.5, top - 1.7), (-0.5, top - 1.0)], fc=BONE, ec=EDGE, lw=1.5))
    ax.add_patch(Rectangle((-0.93, top - 0.4), 1.86, 0.12, fc=BONE, ec="none"))


def panel(ax, kind):
    ax.set_xlim(-1.6, 1.6)
    ax.set_ylim(-2.7, 3.2)
    ax.set_aspect("equal")
    ax.axis("off")
    if kind == "normal":
        femur(ax, 0.3)
        tibia(ax, 0.0)
        for x in (-0.45, 0.45):
            ax.add_patch(Ellipse((x, 0.29), 0.8, 0.22, fc=CART, ec="none", alpha=0.9))
        ax.add_patch(Rectangle((-0.9, -0.05), 1.8, 0.08, fc=CART, ec="none"))
        ax.text(0, -2.3, "Normal knee\njoint space and cartilage preserved", ha="center", fontsize=11)
    elif kind == "oa":
        femur(ax, 0.05)
        tibia(ax, 0.0)
        for x, y in ((-0.98, -0.05), (0.98, -0.05), (-0.92, 0.45), (0.92, 0.45)):
            ax.add_patch(Polygon([(x, y), (x + (0.18 if x < 0 else -0.18), y + 0.08),
                                  (x + (0.18 if x < 0 else -0.18), y - 0.08)], fc=BONE, ec=EDGE, lw=1.2))
        ax.text(0, -2.3, "Osteoarthritis (KL 4)\nnarrow joint space, osteophytes", ha="center", fontsize=11)
    else:
        femur(ax, 0.35)
        for x in (-0.45, 0.45):
            ax.add_patch(Ellipse((x, 0.78), 1.02, 0.97, fc=METAL, ec="#5E6670", lw=1.5))
        ax.add_patch(Rectangle((-0.52, 0.8), 1.04, 0.5, fc=BONE, ec="none"))
        ax.add_patch(Rectangle((-0.55, 0.8), 1.1, 0.02, fc=EDGE, ec="none"))
        tibia(ax, -0.05)
        ax.add_patch(Rectangle((-0.9, 0.05), 1.8, 0.25, fc=POLY, ec="#5E6670", lw=1.3))
        ax.add_patch(Rectangle((-0.95, -0.08), 1.9, 0.13, fc=METAL, ec="#5E6670", lw=1.3))
        ax.add_patch(Rectangle((-0.12, -1.0), 0.24, 0.95, fc=METAL, ec="#5E6670", lw=1.3))
        ax.text(0, -2.3, "After total knee replacement\nmetal components, plastic insert", ha="center", fontsize=11)


plotstyle.apply()
fig, axs = plt.subplots(1, 3, figsize=(10, 5.2))
for ax, k in zip(axs, ("normal", "oa", "tkr")):
    panel(ax, k)
fig.suptitle("Schematic illustration (not to scale, not patient data)", fontsize=10, color="#666666", y=0.04)
fig.tight_layout(rect=(0, 0.05, 1, 1))
fig.savefig(os.path.join(ROOT, "figures", "knee_schematic.png"), dpi=200)
print("saved figures/knee_schematic.png")
