"""Panel of three openly licensed knee radiographs from Wikimedia Commons (not OAI data):
normal knee, knee osteoarthritis, knee after total knee replacement. Output: figures/knee_xrays.png

Sources (downloaded 25 Dec 2026 to figures/external/):
- cand1.jpg  "Knee plain X-ray weight bearing.jpg", Ptrump16, CC BY-SA 4.0
- cand2.jpg  "Osteoarthritis on X-ray.jpg", James Heilman, MD, CC BY-SA 4.0
- cand3.jpg  "Postoperative X-ray of normal knee prosthesis, anteroposterior view.jpg", CC0
The derived panel (cropped, labelled) is shared under CC BY-SA 4.0.
Usage: .venv\\Scripts\\python.exe code\\make_knee_xrays.py
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kneecare import plotstyle  # noqa: E402
from kneecare.params import ROOT  # noqa: E402

EXT = os.path.join(ROOT, "figures", "external")
PANELS = [("cand1.jpg", 0.48, "Normal knee"),
          ("cand2.jpg", 0.56, "Knee osteoarthritis"),
          ("cand3.jpg", 0.52, "After total knee replacement")]
CREDIT = ("Images: Wikimedia Commons. Normal: Ptrump16, CC BY-SA 4.0. Osteoarthritis: James Heilman, MD, "
          "CC BY-SA 4.0. Replacement: CC0. Cropped; not OAI data.")


def crop(path, joint):
    im = Image.open(path).convert("L")
    w, h = im.size
    ch = min(h, int(w * 1.3))
    top = int(min(max(joint * h - ch / 2, 0), h - ch))
    return im.crop((0, top, w, top + ch))


plotstyle.apply()
fig, axs = plt.subplots(1, 3, figsize=(10, 5.4))
for ax, (f, j, label) in zip(axs, PANELS):
    ax.imshow(crop(os.path.join(EXT, f), j), cmap="gray")
    ax.set_title(label, fontsize=13)
    ax.axis("off")
fig.text(0.5, 0.02, CREDIT, ha="center", fontsize=8, color="#666666")
fig.tight_layout(rect=(0, 0.05, 1, 1))
fig.savefig(os.path.join(ROOT, "figures", "knee_xrays.png"), dpi=200)
print("saved figures/knee_xrays.png")
