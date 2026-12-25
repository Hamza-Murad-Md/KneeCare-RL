"""Episodes to value gap <= 0.01 QALY (MDP_SPEC metric 4, second form), final tabular runs."""
import os
import sys

import numpy as np
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kneecare.params import ROOT  # noqa: E402

cfg = yaml.safe_load(open(os.path.join(ROOT, "configs", "tabular_final.yaml")))
for a in cfg["algorithms"]:
    hits = []
    for s in cfg["seeds"]:
        r = np.load(os.path.join(ROOT, cfg["out_dir"], f"{a}_s{s}.npz"))
        h = np.nonzero(r["gap"] <= 0.01)[0]
        hits.append(r["episodes"][h[0]] if len(h) else np.nan)
    hits = np.array(hits, float)
    n = int(np.sum(~np.isnan(hits)))
    print(f"{a}: seeds reaching gap <= 0.01: {n}/10; median episodes among those: "
          f"{np.nanmedian(hits) if n else float('nan'):.0f}")
