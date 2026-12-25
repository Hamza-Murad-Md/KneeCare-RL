"""Shared matplotlib style for report figures: fixed categorical order, thin marks, recessive axes."""
import matplotlib as mpl

SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
TEXT, TEXT2 = "#191919", "#666666"


def apply():
    mpl.rcParams.update({
        "font.family": "Arial", "font.size": 10, "axes.edgecolor": TEXT2, "axes.labelcolor": TEXT,
        "xtick.color": TEXT2, "ytick.color": TEXT2, "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.6, "lines.linewidth": 2,
        "legend.frameon": False, "savefig.dpi": 200, "figure.dpi": 100,
    })
