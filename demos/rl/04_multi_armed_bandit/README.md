# 04 - Multi-Armed Bandit

Compares **epsilon-greedy** and **UCB1** on a k-armed Bernoulli bandit.
Output: cumulative regret curves saved to `output.png`. `regret_curves.png` is the committed reference plot from the default run.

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
python bandit.py            # UCB1 with c = 0.5
python bandit.py --c 1.414  # textbook UCB1
python bandit.py -v         # arm setup, step-by-step traces, per-run regret
```

Expected result (10 arms, 1,000 steps, mean of 50 runs): UCB1 ≈ 35 regret vs ε-greedy ≈ 74.

### Why `c` matters

UCB1's guarantee is asymptotic. Over a short horizon, the exploration constant decides who wins:

| UCB1 `c` | 1,000 steps (UCB1 vs ε-greedy) | 10,000 steps |
|---|---|---|
| 0.5 (default) | 35 vs 74 | 70 vs 459 |
| 1.414 (textbook) | 132 vs 74 | 360 vs 459 |
| 2.0 | 182 vs 74 | 594 vs 459 |

The bonus `c·sqrt(ln t / N)` is on the same scale as the rewards (0 to 1). A large `c` keeps re-trying arms that are clearly worse long after the evidence is in. ε-greedy's fixed 10% exploration is cheap early on, but its regret grows linearly, so it falls behind any well-tuned UCB1 as the run gets longer.

## Key concepts

| Concept | Where |
|---------|-------|
| Bernoulli bandit environment | `BanditEnv` |
| Epsilon-greedy selection | `EpsilonGreedy.select_arm` |
| UCB1 score formula | `UCB1.select_arm` |
| Incremental sample mean update | `*.update` |
| Cumulative regret | `compute_cumulative_regret` |
