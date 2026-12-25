"""The tabular MDP <S, A, p, r, gamma> of MDP_SPEC.md section 2 as explicit arrays.

State index (|S| = 1401):
    native  (a, k, b): ((a - 45) * 5 + k) * 4 + b           0 .. 999
    primary (a, b)   : 1000 + (a - 45) * 4 + b               1000 .. 1199
    revised (a, b)   : 1200 + (a - 45) * 4 + b               1200 .. 1399
    dagger           : 1400 (death or age 95; absorbing, value 0)
Actions: 0 = wait, 1 = TKR (a no-op on non-native knees, D-007, and on native knees with KL < tkr_min_kl, D-021).

Reward convention: R_{t+1} = u(b_t) - d_tkr 1[A_t = TKR on a native knee] - d_rev 1[S_{t+1} is revised
and S_t is primary]. The revision penalty is read off the next state, so the sampled reward is a
function of (s, a, s') and r(s, a) is its expectation under p(. | s, a) (MDP_SPEC 2.4; in the final
year at age 94 the next state is dagger, so no revision penalty is booked there).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .params import AGE_MIN, N_AGE

N_NATIVE, N_PRIM, N_REV = N_AGE * 20, N_AGE * 4, N_AGE * 4
DAGGER = N_NATIVE + N_PRIM + N_REV          # 1400
N_STATES = DAGGER + 1
N_ACTIONS = 2
NATIVE, PRIMARY, REVISED, DEAD = 0, 1, 2, 3


def idx_native(a, k, b):
    return ((a - AGE_MIN) * 5 + k) * 4 + b


def idx_primary(a, b):
    return N_NATIVE + (a - AGE_MIN) * 4 + b


def idx_revised(a, b):
    return N_NATIVE + N_PRIM + (a - AGE_MIN) * 4 + b


def decode(s):
    """Index -> (implant, age, kl or -1, band); dagger -> (DEAD, -1, -1, -1)."""
    if s == DAGGER:
        return DEAD, -1, -1, -1
    if s < N_NATIVE:
        ai, rest = divmod(s, 20)
        k, b = divmod(rest, 4)
        return NATIVE, AGE_MIN + ai, k, b
    if s < N_NATIVE + N_PRIM:
        ai, b = divmod(s - N_NATIVE, 4)
        return PRIMARY, AGE_MIN + ai, -1, b
    ai, b = divmod(s - N_NATIVE - N_PRIM, 4)
    return REVISED, AGE_MIN + ai, -1, b


@dataclass
class TabularMDP:
    P: np.ndarray          # (A, S, S) transition probabilities
    R: np.ndarray          # (A, S) expected reward r(s, a)
    gamma: float
    d0: np.ndarray         # (S,) start distribution
    is_native: np.ndarray  # (S,) bool
    has_choice: np.ndarray  # (S,) bool: native and KL >= tkr_min_kl (TKR is a real option)
    rev_penalty: float     # d_rev (needed to sample rewards)
    tkr_penalty: float
    u: np.ndarray

    def reward(self, s, a, s2):
        """Sampled reward R_{t+1} as a function of (s, a, s')."""
        if s == DAGGER:
            return 0.0
        m, _, _, b = decode(s)
        r = self.u[b]
        if a == 1 and self.has_choice[s]:
            r -= self.tkr_penalty
        if m == PRIMARY and N_NATIVE + N_PRIM <= s2 < DAGGER:
            r -= self.rev_penalty
        return r


def build_mdp(p) -> TabularMDP:
    """Assemble P and r from the parameter dict of params.load_params."""
    S = N_STATES
    P = np.zeros((N_ACTIONS, S, S))
    R = np.zeros((N_ACTIONS, S))
    K, PI, PHI, PSI, u, q, h = p["K"], p["PI"], p["PHI"], p["PSI"], p["u"], p["q"], p["h"]
    for ai in range(N_AGE):
        a = AGE_MIN + ai
        last = (ai == N_AGE - 1)                     # surviving the year at 94 -> age 95 -> dagger
        for b in range(4):
            # ----- native knees
            for k in range(5):
                s = idx_native(a, k, b)
                # wait
                surv = 1 - q[ai]
                P[0, s, DAGGER] += 1 - surv
                if last:
                    P[0, s, DAGGER] += surv
                else:
                    for k2 in range(5):
                        for b2 in range(4):
                            P[0, s, idx_native(a + 1, k2, b2)] += surv * K[k, k2] * PI[k, b, b2]
                R[0, s] = u[b]
                # TKR (no-op below the minimum KL grade, D-021)
                if k < p["tkr_min_kl"]:
                    P[1, s] = P[0, s]
                    R[1, s] = R[0, s]
                    continue
                surv = (1 - q[ai]) * (1 - p["mu_op"])
                P[1, s, DAGGER] += 1 - surv
                if last:
                    P[1, s, DAGGER] += surv
                else:
                    for b2 in range(4):
                        P[1, s, idx_primary(a + 1, b2)] += surv * PHI[b, b2]
                R[1, s] = u[b] - p["d_tkr"]
            # ----- primary TKR (both actions identical)
            s = idx_primary(a, b)
            surv = 1 - q[ai]
            row = np.zeros(S)
            row[DAGGER] += 1 - surv
            if last:
                row[DAGGER] += surv
                exp_rev = 0.0
            else:
                for b2 in range(4):
                    row[idx_revised(a + 1, b2)] += surv * h[ai] * PHI[b, b2]
                    row[idx_primary(a + 1, b2)] += surv * (1 - h[ai]) * PSI[b, b2]
                exp_rev = surv * h[ai]
            P[0, s] = P[1, s] = row
            R[0, s] = R[1, s] = u[b] - p["d_rev"] * exp_rev
            # ----- revised
            s = idx_revised(a, b)
            row = np.zeros(S)
            row[DAGGER] += 1 - surv
            if last:
                row[DAGGER] += surv
            else:
                for b2 in range(4):
                    row[idx_revised(a + 1, b2)] += surv * PSI[b, b2]
            P[0, s] = P[1, s] = row
            R[0, s] = R[1, s] = u[b]
    P[:, DAGGER, DAGGER] = 1.0                        # absorbing, reward 0
    d0 = np.zeros(S)
    for ai in range(N_AGE):
        for k in range(5):
            for b in range(4):
                d0[idx_native(AGE_MIN + ai, k, b)] = p["d0_native"][ai, k, b]
    is_native = np.zeros(S, bool)
    is_native[:N_NATIVE] = True
    has_choice = is_native.copy()
    for s in range(N_NATIVE):
        has_choice[s] = decode(s)[2] >= p["tkr_min_kl"]
    return TabularMDP(P, R, p["gamma"], d0, is_native, has_choice, p["d_rev"], p["d_tkr"], u)
