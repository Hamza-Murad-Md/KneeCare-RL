"""d*-weighted distribution of the optimal action gap |q*(s,TKR) - q*(s,wait)| on decision states."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kneecare.mdp import build_mdp  # noqa: E402
from kneecare.params import load_params  # noqa: E402
from kneecare.planning import value_iteration, visitation  # noqa: E402

mdp = build_mdp(load_params())
v, q, pi, _ = value_iteration(mdp)
d = visitation(mdp, pi)
ch = mdp.has_choice
g = np.abs(q[ch, 1] - q[ch, 0])
w = d[ch] / d[ch].sum()
o = np.argsort(g)
cw = np.cumsum(w[o])
for qq in (0.1, 0.25, 0.5, 0.75, 0.9):
    print(f"quantile {qq:.2f}: {g[o][np.searchsorted(cw, qq)]:.4f} QALY")
print(f"d*-weighted share of decision states with gap >= 0.05: {w[g >= 0.05].sum():.3f}")
