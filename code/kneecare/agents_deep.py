"""Deep and policy-gradient agents (Session 5), PyTorch on CPU.

Course sources (course_materials/lectures):
  - function approximation, deadly triad ............ 7.pdf slides 44-47; 10.pdf slides 20-28
  - DQN: experience replay + target network .......... 7.pdf slides 60-62; 10.pdf slides 19-23
  - Double DQN (decouple selection and evaluation) ... 6.pdf slides 32-33 (Double Q idea)
  - policy gradient, REINFORCE, baselines ............ 9.pdf slides 23-26, 38
  - one-step actor-critic (TD error as advantage) .... 9.pdf slide 40  <- the agent used here (D-025)

Action masking: TKR is legal only on a native knee with KL >= 2 (MDP_SPEC 2.2, D-021). Both agents
see the same legal-action mask, computed from the observation, so neither wastes samples on the
no-op action. Observation layout is env_continuous.obs(): [age, KL one-hot(5), w/20, BMI, implant(3)];
for the tabular sanity check the 13-dim KneeTabularEnv.features() is used with the same masking rule.
"""
from __future__ import annotations

import copy
from dataclasses import dataclass

import numpy as np
import torch
import torch.nn as nn

torch.set_num_threads(1)


# ---------------------------------------------------------------- masks
def mask_continuous(x):
    """x: (n, 11) observations -> (n, 2) bool legal-action mask."""
    x = np.atleast_2d(x)
    m = np.ones((len(x), 2), bool)
    m[:, 1] = (x[:, 8] > 0.5) & (x[:, 3:6].sum(1) > 0.5)        # native and KL in {2, 3, 4}
    return m


def mask_tabular_features(x):
    """x: (n, 13) KneeTabularEnv.features -> legal mask (native = x[10], KL one-hot x[1:6])."""
    x = np.atleast_2d(x)
    m = np.ones((len(x), 2), bool)
    m[:, 1] = (x[:, 10] > 0.5) & (x[:, 3:6].sum(1) > 0.5)
    return m


def mlp(n_in, n_out, width, depth=2):
    layers, d = [], n_in
    for _ in range(depth):
        layers += [nn.Linear(d, width), nn.ReLU()]
        d = width
    layers.append(nn.Linear(d, n_out))
    return nn.Sequential(*layers)


# ---------------------------------------------------------------- DQN / Double DQN
@dataclass
class DQNConfig:
    total_steps: int = 300_000
    lr: float = 5e-4
    batch: int = 64
    buffer: int = 100_000
    target_period: int = 2_000          # env steps between hard target-network copies
    train_every: int = 4
    learn_start: int = 5_000
    width: int = 64
    eps_start: float = 1.0
    eps_end: float = 0.05
    eps_decay_steps: int = 100_000
    double: bool = False
    gamma: float = 0.97
    eval_every: int = 30_000


class Replay:
    def __init__(self, cap, dim):
        self.s = np.zeros((cap, dim), np.float32)
        self.s2 = np.zeros((cap, dim), np.float32)
        self.a = np.zeros(cap, np.int64)
        self.r = np.zeros(cap, np.float32)
        self.d = np.zeros(cap, np.float32)
        self.m2 = np.zeros((cap, 2), bool)
        self.cap, self.n, self.i = cap, 0, 0

    def add(self, s, a, r, s2, d, m2):
        j = self.i
        self.s[j], self.a[j], self.r[j], self.s2[j], self.d[j], self.m2[j] = s, a, r, s2, d, m2
        self.i = (j + 1) % self.cap
        self.n = min(self.n + 1, self.cap)

    def sample(self, rng, b):
        j = rng.integers(0, self.n, b)
        return (torch.from_numpy(self.s[j]), torch.from_numpy(self.a[j]), torch.from_numpy(self.r[j]),
                torch.from_numpy(self.s2[j]), torch.from_numpy(self.d[j]), torch.from_numpy(self.m2[j]))


def masked(q, m):
    return q.masked_fill(~m, -1e9)


def train_dqn(env, cfg: DQNConfig, seed, mask_fn, evaluate=None):
    """Generic DQN loop on a Gymnasium env. `evaluate(greedy_fn) -> dict` is called every
    cfg.eval_every steps; greedy_fn maps an (n, d) observation array to actions."""
    rng = np.random.default_rng(seed)
    torch.manual_seed(seed)
    obs_fn = getattr(env, "obs_fn", lambda o: o)
    o, _ = env.reset(seed=int(rng.integers(2**31)))
    x = np.asarray(obs_fn(o), np.float32)
    dim = x.shape[0]
    net = mlp(dim, 2, cfg.width)
    tgt = copy.deepcopy(net)
    opt = torch.optim.Adam(net.parameters(), lr=cfg.lr)
    buf = Replay(cfg.buffer, dim)

    def greedy(x):
        with torch.no_grad():
            q = masked(net(torch.as_tensor(np.atleast_2d(x), dtype=torch.float32)), torch.from_numpy(mask_fn(x)))
        return q.argmax(1).numpy()

    o, _ = env.reset(seed=int(rng.integers(2**31)))
    x = obs_fn(o)
    log = {"steps": [], "eval": [], "loss": []}
    losses, ep_ret, disc = [], 0.0, 1.0
    for t in range(1, cfg.total_steps + 1):
        eps = max(cfg.eps_end, cfg.eps_start - (cfg.eps_start - cfg.eps_end) * t / cfg.eps_decay_steps)
        m = mask_fn(x)[0]
        if rng.random() < eps:
            a = int(rng.choice(np.flatnonzero(m)))
        else:
            a = int(greedy(x)[0])
        o2, r, done, trunc, _ = env.step(a)
        x2 = obs_fn(o2)
        buf.add(x, a, r, x2, float(done), mask_fn(x2)[0])
        x = x2
        if done or trunc:
            o, _ = env.reset(seed=int(rng.integers(2**31)))
            x = obs_fn(o)
        if t >= cfg.learn_start and t % cfg.train_every == 0:
            s, a_b, r_b, s2, d, m2 = buf.sample(rng, cfg.batch)
            with torch.no_grad():
                if cfg.double:                              # select with online net, evaluate with target
                    a2 = masked(net(s2), m2).argmax(1, keepdim=True)
                    nxt = tgt(s2).gather(1, a2).squeeze(1)
                else:
                    nxt = masked(tgt(s2), m2).max(1).values
                y = r_b + cfg.gamma * (1 - d) * nxt
            qsa = net(s).gather(1, a_b[:, None]).squeeze(1)
            loss = nn.functional.smooth_l1_loss(qsa, y)
            opt.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(), 10.0)
            opt.step()
            losses.append(float(loss))
        if t % cfg.target_period == 0:
            tgt.load_state_dict(net.state_dict())
        if evaluate is not None and t % cfg.eval_every == 0:
            log["steps"].append(t)
            log["eval"].append(evaluate(greedy))
            log["loss"].append(float(np.mean(losses)) if losses else np.nan)
            losses = []
    return net, greedy, log


# ---------------------------------------------------------------- one-step actor-critic
@dataclass
class ACConfig:
    total_steps: int = 300_000
    n_envs: int = 16                    # synchronous copies; one batched update per joint step
    lr_actor: float = 3e-4
    lr_critic: float = 1e-3
    entropy: float = 0.01
    width: int = 64
    baseline: bool = True               # False -> advantage = TD target without subtracting v(s)
    gamma: float = 0.97
    eval_every: int = 30_000


def train_actor_critic(make_env, cfg: ACConfig, seed, mask_fn, evaluate=None):
    """One-step actor-critic (9.pdf slide 40): delta = r + gamma v(s') - v(s); critic by TD(0);
    actor by delta * grad log pi(a|s) plus an entropy bonus. n_envs copies run in lockstep so each
    update averages n_envs transitions (lower-variance gradient, same algorithm)."""
    rng = np.random.default_rng(seed)
    torch.manual_seed(seed)
    envs = [make_env() for _ in range(cfg.n_envs)]
    obs_fn = getattr(envs[0], "obs_fn", lambda o: o)
    X = np.stack([obs_fn(e.reset(seed=int(rng.integers(2**31)))[0]) for e in envs]).astype(np.float32)
    dim = X.shape[1]
    actor, critic = mlp(dim, 2, cfg.width), mlp(dim, 1, cfg.width)
    oa = torch.optim.Adam(actor.parameters(), lr=cfg.lr_actor)
    oc = torch.optim.Adam(critic.parameters(), lr=cfg.lr_critic)

    def dist(x, m):
        return torch.distributions.Categorical(logits=masked(actor(x), m))

    def greedy(x):
        with torch.no_grad():
            lg = masked(actor(torch.as_tensor(np.atleast_2d(x), dtype=torch.float32)), torch.from_numpy(mask_fn(x)))
        return lg.argmax(1).numpy()

    log = {"steps": [], "eval": [], "entropy": []}
    ents = []
    t = 0
    while t < cfg.total_steps:
        M = mask_fn(X)
        xs, ms = torch.from_numpy(X), torch.from_numpy(M)
        pd = dist(xs, ms)
        A = pd.sample()
        R = np.zeros(cfg.n_envs, np.float32)
        X2 = np.zeros_like(X)
        D = np.zeros(cfg.n_envs, np.float32)
        Xn = np.zeros_like(X)
        for i, e in enumerate(envs):
            o2, r, done, trunc, _ = e.step(int(A[i]))
            R[i], X2[i], D[i] = r, obs_fn(o2), float(done)
            Xn[i] = obs_fn(e.reset(seed=int(rng.integers(2**31)))[0]) if (done or trunc) else X2[i]
        v = critic(xs).squeeze(1)
        with torch.no_grad():
            v2 = critic(torch.from_numpy(X2)).squeeze(1)
            y = torch.from_numpy(R) + cfg.gamma * (1 - torch.from_numpy(D)) * v2
        delta = (y - v).detach() if cfg.baseline else y
        lc = 0.5 * ((y - v) ** 2).mean()
        oc.zero_grad()
        lc.backward()
        oc.step()
        ent = pd.entropy().mean()
        la = -(delta * pd.log_prob(A)).mean() - cfg.entropy * ent
        oa.zero_grad()
        la.backward()
        oa.step()
        ents.append(float(ent))
        X = Xn
        t_old, t = t, t + cfg.n_envs
        if evaluate is not None and t // cfg.eval_every > t_old // cfg.eval_every:
            log["steps"].append(t)
            log["eval"].append(evaluate(greedy))
            log["entropy"].append(float(np.mean(ents)))
            ents = []
    return actor, greedy, log


# ---------------------------------------------------------------- evaluation on the continuous env
def mc_evaluate(policy, make_env, n=2000, seed0=10**6, gamma=0.97):
    """Discounted return of a deterministic policy on n simulated patients (patient i uses seed
    seed0 + i, so every policy meets the same start states: common random numbers). `policy` maps
    an (k, 11) observation array to actions; all live patients are stepped together."""
    envs = [make_env() for _ in range(n)]
    X = np.stack([e.reset(seed=seed0 + i)[0] for i, e in enumerate(envs)])
    G = np.zeros(n)
    disc = np.ones(n)
    live = np.arange(n)
    ops = 0
    native_visits = 0
    while len(live):
        A = policy(X[live])
        nxt = []
        for j, i in enumerate(live):
            e = envs[i]
            native_visits += int(e.state[4] == 0)
            ops += int(A[j] == 1 and e.state[4] == 0 and e.state[1] >= 2)
            o2, r, done, _, _ = e.step(int(A[j]))
            G[i] += disc[i] * r
            disc[i] *= gamma
            if not done:
                X[i] = o2
                nxt.append(i)
        live = np.array(nxt, int)
    return G, ops / max(native_visits, 1)
