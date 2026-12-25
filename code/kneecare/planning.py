"""Dynamic programming on the tabular arrays (Lecture 3, slides 35-36, 41, 49, 53).

- policy_evaluation: exact v_pi = (I - gamma P_pi)^-1 r_pi for any deterministic or stochastic pi.
- value_iteration:   synchronous Bellman optimality backups until the max change < tol.
- policy_iteration:  exact evaluation + greedy improvement until the policy is stable.
- visitation:        discounted state-visitation distribution d_pi from d0.
A policy is an (S, A) array of action probabilities; deterministic policies are one-hot rows.
"""
from __future__ import annotations

import numpy as np


def as_stochastic(pi, n_actions=2):
    pi = np.asarray(pi)
    if pi.ndim == 1:
        out = np.zeros((pi.size, n_actions))
        out[np.arange(pi.size), pi.astype(int)] = 1.0
        return out
    return pi


def policy_evaluation(mdp, pi):
    pi = as_stochastic(pi)
    P_pi = np.einsum("sa,ast->st", pi, mdp.P)
    P_pi[-1] = 0.0                                       # dagger: value 0, row removed so gamma = 1 is solvable
    r_pi = (pi * mdp.R.T).sum(1)
    return np.linalg.solve(np.eye(len(r_pi)) - mdp.gamma * P_pi, r_pi)


def q_from_v(mdp, v):
    return (mdp.R + mdp.gamma * mdp.P @ v).T            # (S, A)


def value_iteration(mdp, tol=1e-12, max_iter=10_000):
    v = np.zeros(mdp.P.shape[1])
    for it in range(1, max_iter + 1):
        v_new = q_from_v(mdp, v).max(1)
        delta = np.abs(v_new - v).max()
        v = v_new
        if delta < tol:
            break
    q = q_from_v(mdp, v)
    return v, q, greedy(q, mdp), it


def greedy(q, mdp=None, tie_tol=1e-12):
    """Greedy policy; ties (and states where both actions are identical) -> wait."""
    pi = (q[:, 1] > q[:, 0] + tie_tol).astype(int)
    if mdp is not None:
        pi[~mdp.has_choice] = 0
    return pi


def policy_iteration(mdp, pi0=None, max_iter=100):
    pi = np.zeros(mdp.P.shape[1], int) if pi0 is None else pi0.copy()
    for it in range(1, max_iter + 1):
        v = policy_evaluation(mdp, pi)
        new = greedy(q_from_v(mdp, v), mdp)
        if np.array_equal(new, pi):
            return v, pi, it
        pi = new
    return v, pi, max_iter


def visitation(mdp, pi):
    """Discounted visitation d_pi(s) = (1 - gamma) sum_t gamma^t P(S_t = s), normalised over live states."""
    pi = as_stochastic(pi)
    P_pi = np.einsum("sa,ast->st", pi, mdp.P)
    P_pi[-1] = 0.0                                       # dagger absorbs; its own mass is discarded below
    d = np.linalg.solve((np.eye(len(mdp.d0)) - mdp.gamma * P_pi).T, mdp.d0)
    d[-1] = 0.0                                          # dagger
    return d / d.sum()


def J(mdp, v):
    """Objective: expected return from the start distribution."""
    return float(mdp.d0 @ v)


def agreement(mdp, pi, pi_star, d_star):
    """Visitation-weighted agreement with pi* over states with a real choice (MDP_SPEC 5.5, D-021)."""
    pi = as_stochastic(pi)
    ps = as_stochastic(pi_star)
    w = d_star * mdp.has_choice
    agree = (pi * ps).sum(1)                             # P(pi picks the optimal action)
    return float((w * agree).sum() / w.sum())
