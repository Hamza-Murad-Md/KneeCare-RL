"""Session 3 tests: probabilities, absorbing death, TKR only on native knees, DP agreement,
and simulator rollouts against exact policy evaluation (within Monte Carlo error)."""
import numpy as np
import pytest

from kneecare.env_continuous import KneeContinuousEnv
from kneecare.env_tabular import FastSampler, KneeTabularEnv
from kneecare.mdp import DAGGER, N_NATIVE, build_mdp
from kneecare.params import load_params
from kneecare.planning import J, policy_evaluation, policy_iteration, value_iteration


@pytest.fixture(scope="module")
def mdp():
    return build_mdp(load_params())


def test_rows_sum_to_one(mdp):
    np.testing.assert_allclose(mdp.P.sum(axis=2), 1.0, atol=1e-12)
    assert (mdp.P >= 0).all()
    assert abs(mdp.d0.sum() - 1) < 1e-12 and mdp.d0[N_NATIVE:].sum() == 0


def test_death_absorbing_no_reward(mdp):
    for a in range(2):
        assert mdp.P[a, DAGGER, DAGGER] == 1.0
        assert mdp.R[a, DAGGER] == 0.0


def test_tkr_only_on_native(mdp):
    np.testing.assert_array_equal(mdp.P[0, N_NATIVE:], mdp.P[1, N_NATIVE:])
    np.testing.assert_array_equal(mdp.R[0, N_NATIVE:], mdp.R[1, N_NATIVE:])
    # TKR from a native state with a choice never leads to a native state; below KL 2 it is a no-op
    ch = mdp.has_choice[:N_NATIVE]
    assert mdp.P[1, :N_NATIVE][ch][:, :N_NATIVE].sum() == 0
    np.testing.assert_array_equal(mdp.P[1, :N_NATIVE][~ch], mdp.P[0, :N_NATIVE][~ch])


def test_age_increases(mdp):
    # every live transition goes one year older: no native->native at same or lower age
    for s in range(0, N_NATIVE, 97):
        nz = np.nonzero(mdp.P[0, s, :N_NATIVE])[0]
        assert (nz // 20 == s // 20 + 1).all()


def test_vi_equals_pi(mdp):
    v, q, pi, _ = value_iteration(mdp)
    v2, pi2, _ = policy_iteration(mdp)
    np.testing.assert_allclose(v, v2, atol=1e-9)
    np.testing.assert_allclose(v, policy_evaluation(mdp, pi), atol=1e-9)


@pytest.mark.parametrize("which", ["never", "optimal"])
def test_rollouts_match_exact(mdp, which):
    v, q, pi_star, _ = value_iteration(mdp)
    pi = np.zeros(len(v), int) if which == "never" else pi_star
    exact = J(mdp, policy_evaluation(mdp, pi))
    sm = FastSampler(mdp)
    rng = np.random.default_rng(0)
    G = []
    for _ in range(20000):
        s, g, disc, done = sm.reset(rng), 0.0, 1.0, False
        while not done:
            s2, r, done = sm.step(s, int(pi[s]), rng)
            g += disc * r
            disc *= mdp.gamma
            s = s2
        G.append(g)
    G = np.array(G)
    se = G.std(ddof=1) / np.sqrt(len(G))
    assert abs(G.mean() - exact) < 4 * se, (G.mean(), exact, se)


def test_gym_env_api():
    env = KneeTabularEnv()
    s, _ = env.reset(seed=1)
    assert env.mdp.d0[s] > 0
    steps = 0
    done = False
    while not done:
        s, r, done, trunc, _ = env.step(0)
        steps += 1
    assert s == DAGGER and steps <= 50


def test_continuous_env_runs_and_terminates():
    env = KneeContinuousEnv()
    for seed in range(20):
        obs, _ = env.reset(seed=seed)
        assert obs.shape == (11,)
        for t in range(60):
            obs, r, done, _, _ = env.step(t == 3)
            if done:
                break
        assert done and t < 51
