# 04 - Multi-Armed Bandit

Compares **epsilon-greedy** and **UCB1** on a k-armed Bernoulli bandit.
Output: cumulative regret curves saved to `regret_curves.png`.

## What it shows

The multi-armed bandit is the canonical exploration/exploitation problem.
Each arm has an unknown true reward probability; the agent must balance
trying new arms (exploration) against pulling the best-known arm (exploitation).

**Epsilon-greedy** is the simplest approach: explore uniformly at random with
probability ε, exploit otherwise. Simple but wasteful - it explores equally
regardless of how much is already known about each arm.

**UCB1** (Upper Confidence Bound) is optimism under uncertainty: add a
confidence bonus that shrinks as an arm is pulled more. Arms that haven't been
tried recently look artificially attractive, so exploration happens where
uncertainty is highest rather than uniformly at random. UCB1 achieves
O(log T) regret, which is asymptotically optimal for this problem class.

## Run

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python bandit.py
```

## Key concepts

| Concept | Where |
|---------|-------|
| Bernoulli bandit environment | `BanditEnv` |
| Epsilon-greedy selection | `EpsilonGreedy.select_arm` |
| UCB1 score formula | `UCB1.select_arm` |
| Incremental sample mean update | `*.update` |
| Cumulative regret | `compute_cumulative_regret` |
