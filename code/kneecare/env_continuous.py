"""Gymnasium environment for the continuous version (MDP_SPEC.md section 3).

Hidden state: age (float), KL (native only), raw WOMAC pain w in [0, 20], BMI (fixed), implant.
Observation (float32, length 11):
    [ (age-45)/50, KL one-hot (5, zeros after TKR), w/20, (BMI-30)/10, implant one-hot (3) ]
Pain follows two-part OAI regressions (Session 1, D-022): P(w' = 0) by logistic regression and
w' | w' > 0 by linear regression with normal residuals, clipped to (0, 20].
Mortality, revision, utilities and disutilities are shared with the tabular version, and the reward
is u(band(w)), so both versions are on the same QALY scale.
"""
from __future__ import annotations

import gymnasium as gym
import numpy as np
from gymnasium import spaces

from .params import AGE_MAX, AGE_MIN, load_params

OBS_DIM = 11


def band(w):
    return 0 if w <= 0 else (1 if w < 5 else (2 if w < 10 else 3))


class KneeContinuousEnv(gym.Env):
    metadata = {"render_modes": []}

    def __init__(self, params=None):
        super().__init__()
        self.p = params if params is not None else load_params()
        self.observation_space = spaces.Box(-5.0, 5.0, (OBS_DIM,), np.float32)
        self.action_space = spaces.Discrete(2)
        r = self.p["reg"]
        # two-part pain models (D-022): P(w' = 0) logistic, w' | w' > 0 normal, clipped to (0, 20]
        self.models = {}
        for name in ("native_yearly", "postop_first", "postop_yearly"):
            h = r[name + "_hurdle"]
            self.models[name] = (np.array(h["p_zero"]["coef"]), np.array(h["positive"]["coef"]),
                                 h["positive"]["resid_sd"])
        self.mvn = self.p["mvn"]
        self.state = None

    # ------------------------------------------------------------------ dynamics pieces
    def _draw(self, name, x):
        bz, bp, sd = self.models[name]
        if self.np_random.random() < 1 / (1 + np.exp(-(x @ bz))):
            return 0.0
        return float(np.clip(x @ bp + self.np_random.normal(0, sd), 0.01, 20))

    def _native_pain(self, w, k, age, bmi):
        return self._draw("native_yearly", np.array([1, w, k == 1, k == 2, k == 3, k == 4, age, bmi], float))

    def _first_postop(self, w, age, bmi):
        return self._draw("postop_first", np.array([1, w, age, bmi], float))

    def _postop(self, w, age, bmi):
        return self._draw("postop_yearly", np.array([1, w, age, bmi], float))

    def obs(self):
        age, k, w, bmi, m = self.state
        x = np.zeros(OBS_DIM, np.float32)
        x[0] = (age - AGE_MIN) / 50.0
        if m == 0:
            x[1 + k] = 1
        x[6] = w / 20.0
        x[7] = (bmi - 30.0) / 10.0
        x[8 + m] = 1
        return x

    # ------------------------------------------------------------------ gym API
    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        rng = self.np_random
        if options and "state" in options:
            self.state = list(options["state"])
            return self.obs(), {}
        k = int(rng.choice(5, p=self.p["kl0_freq"]))
        m = self.mvn[str(k)]
        if rng.random() < m["p_zero_pain"]:
            age, bmi = rng.multivariate_normal(m["zero_mean_age_bmi"], m["zero_cov_age_bmi"])
            w = 0.0
        else:
            age, w, bmi = rng.multivariate_normal(m["positive_mean"], m["positive_cov"])
            w = float(np.clip(w, 0.01, 20.0))
        age = float(np.clip(age, 45.0, 79.99))
        bmi = float(np.clip(bmi, 16.0, 55.0))
        self.state = [age, k, w, bmi, 0]
        return self.obs(), {}

    def step(self, action):
        age, k, w, bmi, m = self.state
        rng = self.np_random
        ai = min(int(age) - AGE_MIN, AGE_MAX - AGE_MIN - 1)
        tkr = (int(action) == 1 and m == 0 and k >= self.p["tkr_min_kl"])   # D-021
        r = float(self.p["u"][band(w)]) - (self.p["d_tkr"] if tkr else 0.0)
        p_death = 1 - (1 - self.p["q"][ai]) * (1 - (self.p["mu_op"] if tkr else 0.0))
        if rng.random() < p_death or age + 1 >= AGE_MAX:
            self.state = [age + 1, k, w, bmi, 3]
            return np.zeros(OBS_DIM, np.float32), r, True, False, {}
        if m == 0 and not tkr:
            k2 = int(rng.choice(5, p=self.p["K"][k]))
            w2 = self._native_pain(w, k, age, bmi)
            k, w = k2, w2
        elif tkr:
            m, w = 1, self._first_postop(w, age, bmi)
        elif m == 1:
            if rng.random() < self.p["h"][ai]:
                m, w = 2, self._first_postop(w, age, bmi)
                r -= self.p["d_rev"]
            else:
                w = self._postop(w, age, bmi)
        else:
            w = self._postop(w, age, bmi)
        self.state = [age + 1, k, w, bmi, m]
        return self.obs(), r, False, False, {}
