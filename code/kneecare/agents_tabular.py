"""Tabular model-free control agents (Session 4).

Course sources (lecture decks in course_materials/lectures, 6.pdf = Lesson 5 "model-free control"):
  - SARSA, on-policy TD control ............................ 6.pdf slides 17-19
  - Q-learning, off-policy TD control ....................... 6.pdf slides 22-25
  - overestimation (maximisation bias), Double Q-learning ... 6.pdf slides 28-33
  - Expected SARSA ......................................... 6.pdf slides 45, 50
  - GLIE exploration and Robbins-Monro step sizes ........... 6.pdf slides 12, 25
  Sutton & Barto (2018) sections 6.4-6.7 give the same algorithms.

All four agents share ONE training loop (`train`); they differ only in the TD target:

  SARSA           r + gamma * Q(s', a')                      a' ~ behaviour policy (taken next)
  Q-learning      r + gamma * max_a Q(s', a)
  Expected SARSA  r + gamma * sum_a pi_eps(a | s') Q(s', a)
  Double Q        r + gamma * Q_B(s', argmax_a Q_A(s', a))   (A, B swapped at random each step)

Action sets follow MDP_SPEC 2.2: A(s) = {wait, TKR} on native knees with KL >= 2, {wait} elsewhere.
Restricting the max and the exploration to A(s) means no agent wastes samples on the no-op action.

Plain Python lists are used for the tables: indexing them is much faster than numpy scalars, and
the environment sampler (env_tabular.FastSampler) is the same one the tests check against the
exact model.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

import numpy as np

from .env_tabular import FastSampler
from .mdp import N_STATES
from .planning import J, agreement, policy_evaluation

ALGORITHMS = ("q_learning", "sarsa", "expected_sarsa", "double_q")


@dataclass
class Schedule:
    """epsilon_k = max(eps_min, eps0 / (1 + k / eps_tau))   (k = episode; GLIE when eps_min = 0)
    alpha    = alpha_const                      if alpha_mode == "constant"
             = 1 / N(s, a) ** alpha_omega       if alpha_mode == "count"  (Robbins-Monro for omega in (0.5, 1])
             = alpha_c0 / (alpha_c0 + N(s, a))  if alpha_mode == "harmonic" (Robbins-Monro; forgets the
                                                  early, badly bootstrapped targets faster than 1/N)
    """
    eps0: float = 1.0
    eps_tau: float = 500.0
    eps_min: float = 0.0
    alpha_mode: str = "count"
    alpha_const: float = 0.1
    alpha_omega: float = 0.6
    alpha_c0: float = 100.0
    q_init: float = 0.0          # optimistic initialisation when > 0 (Session 6)
    gamma: float | None = None   # agent discount; None = the MDP gamma (evaluation always uses the MDP gamma)

    def eps(self, k):
        return max(self.eps_min, self.eps0 / (1.0 + k / self.eps_tau))


@dataclass
class RunLog:
    episodes: list = field(default_factory=list)       # checkpoint episode index
    J_greedy: list = field(default_factory=list)       # exact value of the greedy policy from d0
    gap: list = field(default_factory=list)            # J* - J(greedy)
    agree: list = field(default_factory=list)          # visit-weighted agreement with pi*
    train_return: list = field(default_factory=list)   # mean discounted return of the behaviour
    steps: list = field(default_factory=list)          # cumulative environment steps


def greedy_from_table(Q, has_choice):
    q = np.asarray(Q)
    pi = (q[:, 1] > q[:, 0] + 1e-12).astype(int)
    pi[~has_choice] = 0
    return pi


def train(mdp, algo, n_episodes, seed, sched: Schedule, ref, eval_every=500, sampler=None):
    """Run one agent. `ref` = dict(J_star, pi_star, d_star). Returns (final Q, RunLog, visit counts)."""
    assert algo in ALGORITHMS
    sampler = sampler or FastSampler(mdp)
    rng = random.Random(seed)
    gamma = mdp.gamma if sched.gamma is None else sched.gamma
    choice = mdp.has_choice.tolist()
    nS = N_STATES
    q0 = float(sched.q_init)
    QA = [[q0, q0] for _ in range(nS)]
    QB = [[q0, q0] for _ in range(nS)] if algo == "double_q" else None
    N = [[0, 0] for _ in range(nS)]
    log = RunLog()
    ret_sum, ret_n, total_steps = 0.0, 0, 0
    mode = sched.alpha_mode
    a_c, omega, c0 = sched.alpha_const, sched.alpha_omega, sched.alpha_c0

    def act(s, eps):
        if not choice[s]:
            return 0
        if rng.random() < eps:
            return rng.randrange(2)
        if QB is None:
            q0, q1 = QA[s]
        else:
            q0, q1 = QA[s][0] + QB[s][0], QA[s][1] + QB[s][1]
        return 1 if q1 > q0 + 1e-12 else 0

    def checkpoint(k):
        Qg = QA if QB is None else [[x[0] + y[0], x[1] + y[1]] for x, y in zip(QA, QB)]
        pi = greedy_from_table(Qg, mdp.has_choice)
        Jg = J(mdp, policy_evaluation(mdp, pi))
        log.episodes.append(k)
        log.J_greedy.append(Jg)
        log.gap.append(ref["J_star"] - Jg)
        log.agree.append(agreement(mdp, pi, ref["pi_star"], ref["d_star"]))
        log.train_return.append(ret_sum / max(ret_n, 1))
        log.steps.append(total_steps)

    checkpoint(0)
    for k in range(1, n_episodes + 1):
        eps = sched.eps(k)
        s = sampler.reset(rng)
        a = act(s, eps)
        G, disc, done = 0.0, 1.0, False
        while not done:
            s2, r, done = sampler.step(s, a, rng)
            G += disc * r
            disc *= mdp.gamma                   # training return always on the true objective
            total_steps += 1
            a2 = 0 if done else act(s2, eps)
            N[s][a] += 1
            if mode == "constant":
                alpha = a_c
            elif mode == "harmonic":
                alpha = c0 / (c0 + N[s][a])
            else:
                alpha = 1.0 / N[s][a] ** omega
            if algo == "double_q" and rng.random() < 0.5:
                tbl, other = QB, QA
            else:
                tbl, other = QA, QB
            if done:
                target = r
            else:
                q2 = tbl[s2]
                if not choice[s2]:
                    nxt = q2[0] if algo != "double_q" else other[s2][0]
                elif algo == "q_learning":
                    nxt = q2[1] if q2[1] > q2[0] else q2[0]
                elif algo == "sarsa":
                    nxt = q2[a2]
                elif algo == "expected_sarsa":
                    g = 1 if q2[1] > q2[0] + 1e-12 else 0
                    nxt = (1 - eps) * q2[g] + eps * 0.5 * (q2[0] + q2[1])
                else:                                   # double_q: select with tbl, evaluate with other
                    g = 1 if q2[1] > q2[0] + 1e-12 else 0
                    nxt = other[s2][g]
                target = r + gamma * nxt
            tbl[s][a] += alpha * (target - tbl[s][a])
            s, a = s2, a2
        ret_sum += G
        ret_n += 1
        if k % eval_every == 0:
            checkpoint(k)
            ret_sum, ret_n = 0.0, 0
    Qf = QA if QB is None else [[(x[0] + y[0]) / 2, (x[1] + y[1]) / 2] for x, y in zip(QA, QB)]
    return np.asarray(Qf), log, np.asarray(N)


def ci95(x, axis=0):
    """Mean and half-width of a t-based 95% interval over seeds."""
    x = np.asarray(x, float)
    n = x.shape[axis]
    from scipy import stats
    half = stats.t.ppf(0.975, n - 1) * x.std(axis=axis, ddof=1) / math.sqrt(n)
    return x.mean(axis=axis), half
