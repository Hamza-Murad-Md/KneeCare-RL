"""Session 4 diagnosis: d*-weighted bias of the final Q tables (Q - q*) by action, decision states."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kneecare.mdp import build_mdp  # noqa: E402
from kneecare.params import ROOT, load_params  # noqa: E402
from kneecare.planning import value_iteration, visitation  # noqa: E402

mdp = build_mdp(load_params())
v, q, pi, _ = value_iteration(mdp)
d = visitation(mdp, pi)
ch = mdp.has_choice
w = d * ch
print("d*-weighted mean bias of final Q tables (Q - q*), decision states, 10 seeds")
for algo in ["q_learning", "sarsa", "expected_sarsa", "double_q"]:
    b = np.array([[np.average(np.load(os.path.join(ROOT, "results", "tabular", f"{algo}_s{s}.npz"))["Q"][ch, a] - q[ch, a],
                              weights=w[ch]) for a in (0, 1)] for s in range(10)])
    print(f"{algo:15s} wait {b[:,0].mean():+.3f}  TKR {b[:,1].mean():+.3f}  (wait - TKR) {b[:,0].mean()-b[:,1].mean():+.3f}")
