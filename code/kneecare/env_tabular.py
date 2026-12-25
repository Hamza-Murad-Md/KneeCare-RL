"""Gymnasium environment for the tabular MDP (MDP_SPEC.md section 2).

The environment samples from exactly the arrays that value iteration uses (mdp.build_mdp), so the
answer key and the simulator cannot drift apart; tests/ check rollouts against exact evaluation.
`FastSampler` is the same sampler without the Gymnasium wrapper, used by the tabular agents for
speed (millions of steps in plain Python).
"""
from __future__ import annotations

import bisect

import gymnasium as gym
import numpy as np
from gymnasium import spaces

from .mdp import DAGGER, N_ACTIONS, N_STATES, build_mdp, decode
from .params import load_params


class FastSampler:
    """Sparse cumulative rows of p(. | s, a) for O(log n) sampling."""

    def __init__(self, mdp):
        self.mdp = mdp
        self.next = {}
        self.cum = {}
        for a in range(N_ACTIONS):
            for s in range(N_STATES):
                nz = np.nonzero(mdp.P[a, s] > 0)[0]
                c = np.cumsum(mdp.P[a, s, nz])
                c[-1] = 1.0
                self.next[(s, a)] = nz.tolist()
                self.cum[(s, a)] = c.tolist()
        nz = np.nonzero(mdp.d0 > 0)[0]
        c = np.cumsum(mdp.d0[nz])
        c[-1] = 1.0
        self.start_states, self.start_cum = nz.tolist(), c.tolist()
        # reward lookup: base u(b) - tkr penalty per (s, a); revision penalty added on s'
        self.base_r = np.zeros((N_STATES, N_ACTIONS))
        self.is_primary = np.zeros(N_STATES, bool)
        self.is_revised = np.zeros(N_STATES, bool)
        for s in range(N_STATES - 1):
            m, _, _, b = decode(s)
            self.base_r[s] = mdp.u[b]
            if mdp.has_choice[s]:
                self.base_r[s, 1] -= mdp.tkr_penalty
            self.is_primary[s] = (m == 1)
            self.is_revised[s] = (m == 2)
        self.base_r = self.base_r.tolist()
        self.is_primary = self.is_primary.tolist()
        self.is_revised = self.is_revised.tolist()

    def reset(self, rng):
        return self.start_states[bisect.bisect_left(self.start_cum, rng.random())]

    def step(self, s, a, rng):
        """Return (s', r, done)."""
        i = bisect.bisect_left(self.cum[(s, a)], rng.random())
        s2 = self.next[(s, a)][i]
        r = self.base_r[s][a]
        if self.is_primary[s] and self.is_revised[s2]:
            r -= self.mdp.rev_penalty
        return s2, r, s2 == DAGGER


class KneeTabularEnv(gym.Env):
    """Observation: state index in Discrete(1401). Action: Discrete(2) (0 wait, 1 TKR)."""

    metadata = {"render_modes": []}

    def __init__(self, params=None, mdp=None):
        super().__init__()
        self.mdp = mdp if mdp is not None else build_mdp(params if params is not None else load_params())
        self.sampler = FastSampler(self.mdp)
        self.observation_space = spaces.Discrete(N_STATES)
        self.action_space = spaces.Discrete(N_ACTIONS)
        self.s = None

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        self.s = self.sampler.reset(self.np_random)
        return self.s, {}

    def step(self, action):
        s2, r, done = self.sampler.step(self.s, int(action), self.np_random)
        self.s = s2
        return s2, r, done, False, {}

    @staticmethod
    def features(s):
        """Compact features for function approximation: age, KL one-hot, band one-hot, implant one-hot."""
        x = np.zeros(1 + 5 + 4 + 3, np.float32)
        m, a, k, b = decode(s)
        if m == 3:
            return x
        x[0] = (a - 45) / 50.0
        if k >= 0:
            x[1 + k] = 1
        x[6 + b] = 1
        x[10 + m] = 1
        return x
