"""
Multi-armed bandit: epsilon-greedy vs UCB1.

Simulates a k-armed Bernoulli bandit and compares two exploration strategies
by averaging cumulative regret over multiple independent runs.
"""

import argparse

import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
from typing import Optional


# ---------------------------------------------------------------------------
# Environment
# ---------------------------------------------------------------------------

class BanditEnv:
    """k-armed Bernoulli bandit with fixed true reward probabilities."""

    def __init__(self, k: int = 10, seed: Optional[int] = 42):
        """
        Initialize the environment.

        Draws k true reward probabilities uniformly from [0, 1] using `seed`.
        Store them as `self.probs` (shape: (k,)).
        Also store `self.k` and set `self.best_prob = max(self.probs)`.
        """
        if seed is not None:
            np.random.seed(seed)
        self.k = k
        self.probs = np.random.uniform(0, 1, size=k)
        self.best_prob = max(self.probs)

    def pull(self, arm: int) -> float:
        """
        Pull `arm` (0-indexed) and return a Bernoulli reward.

        Sample from Bernoulli(self.probs[arm]): return 1.0 with probability
        self.probs[arm], else 0.0.
        """
        return 1.0 if np.random.uniform() < self.probs[arm] else 0.0


# ---------------------------------------------------------------------------
# Agents
# ---------------------------------------------------------------------------

class EpsilonGreedy:
    """
    Epsilon-greedy agent.

    With probability epsilon, explore (pick a random arm).
    With probability 1-epsilon, exploit (pick the arm with the highest Q estimate).
    """

    def __init__(self, k: int, epsilon: float = 0.1):
        """
        Initialize the agent.

        Store k and epsilon. Initialize:
          self.q      — Q-value estimates, shape (k,), all zeros
          self.counts — pull counts per arm, shape (k,), all zeros
          self.t      — total steps taken, int, starts at 0
        """
        self.k = k
        self.epsilon = epsilon
        self.q = np.zeros(k)
        self.counts = np.zeros(k, dtype=int)
        self.t = 0

    def selection_probs(self) -> np.ndarray:
        """Probability of selecting each arm under the current ε-greedy policy."""
        probs = np.full(self.k, self.epsilon / self.k)
        greedy = self.q == np.max(self.q)
        probs[greedy] += (1 - self.epsilon) / greedy.sum()
        return probs

    def select_arm(self) -> int:
        """
        Select an arm using the epsilon-greedy rule.

        With probability self.epsilon return a random arm in [0, k).
        Otherwise return argmax(self.q), breaking ties randomly.
        """
        if np.random.uniform() < self.epsilon:
            return np.random.randint(self.k)
        max_q = np.max(self.q)
        best_arms = np.where(self.q == max_q)[0]
        return np.random.choice(best_arms)

    def update(self, arm: int, reward: float) -> None:
        """
        Update Q estimate for `arm` using incremental sample mean.

        Increment self.counts[arm] and self.t.
        Update: Q(arm) <- Q(arm) + (1 / counts[arm]) * (reward - Q(arm))
        """
        self.counts[arm] += 1
        self.t += 1
        self.q[arm] += (reward - self.q[arm]) / self.counts[arm]


class UCB1:
    """
    Upper Confidence Bound agent (UCB1).

    Selects the arm that maximises Q(a) + c * sqrt(ln(t) / N(a)),
    where t is the total number of steps and N(a) is the pull count for arm a.
    Arms that have never been pulled are always selected first (infinite bonus).
    """

    def __init__(self, k: int, c: float = 0.5):
        """
        Initialize the agent.

        Store k and c. Initialize:
          self.q      — Q-value estimates, shape (k,), all zeros
          self.counts — pull counts per arm, shape (k,), all zeros
          self.t      — total steps taken, int, starts at 0
        """
        self.k = k
        self.c = c
        self.q = np.zeros(k)
        self.counts = np.zeros(k, dtype=int)
        self.t = 0

    def selection_scores(self) -> np.ndarray:
        """UCB score for each arm (inf for unvisited arms)."""
        if np.any(self.counts == 0):
            return np.where(self.counts == 0, np.inf,
                            self.q + self.c * np.sqrt(np.log(self.t + 1) / np.maximum(self.counts, 1)))
        return self.q + self.c * np.sqrt(np.log(self.t + 1) / self.counts)

    def select_arm(self) -> int:
        """
        Select the arm with the highest UCB score.

        For any arm a with counts[a] == 0, the UCB score is +inf (pull it first).
        Otherwise: score(a) = q[a] + c * sqrt(ln(t) / counts[a])
        Return argmax over scores.
        """
        zero_counts = np.where(self.counts == 0)[0]
        if zero_counts.size > 0:
            return np.random.choice(zero_counts)
        # t+1: self.t counts completed rounds; UCB formula indexes from the current round
        ucb_scores = self.q + self.c * np.sqrt(np.log(self.t + 1) / self.counts)
        best_arms = np.where(ucb_scores == np.max(ucb_scores))[0]
        return np.random.choice(best_arms)

    def update(self, arm: int, reward: float) -> None:
        """
        Update Q estimate for `arm` using incremental sample mean.

        Same update rule as EpsilonGreedy.update.
        """
        self.counts[arm] += 1
        self.t += 1
        self.q[arm] += (reward - self.q[arm]) / self.counts[arm]


# ---------------------------------------------------------------------------
# Simulation
# ---------------------------------------------------------------------------

def simulate(env: BanditEnv, agent, n_steps: int) -> tuple[np.ndarray, np.ndarray]:
    rewards = np.zeros(n_steps)
    choices = np.zeros(n_steps, dtype=int)

    for i in range(n_steps):
        arm = agent.select_arm()
        reward = env.pull(arm)
        agent.update(arm, reward)
        rewards[i] = reward
        choices[i] = arm

    return rewards, choices


def trace_episode(env: BanditEnv, agent, n_steps: int) -> None:
    """
    Run one episode and print step-by-step selection info.

    For EpsilonGreedy: shows probability of selecting each arm.
    For UCB1: shows UCB score for each arm.
    Selected arm is highlighted with > brackets.
    """
    k = env.k
    arm_ids = "  ".join(f"{a:>5}" for a in range(k))
    is_eg = isinstance(agent, EpsilonGreedy)
    value_label = "p(select)" if is_eg else "UCB score"

    print(f"  {'step':>4}  {'sel':>3}  {'rwd':>3}   {value_label} per arm")
    print(f"  {'':4}  {'':3}  {'':3}   {arm_ids}")
    print(f"  {'-'*4}  {'-'*3}  {'-'*3}   {'-'*6 * k}")

    for step in range(1, n_steps + 1):
        vals = agent.selection_probs() if is_eg else agent.selection_scores()
        arm = agent.select_arm()
        reward = env.pull(arm)
        agent.update(arm, reward)

        cells = []
        for a, v in enumerate(vals):
            s = "  inf" if np.isinf(v) else f"{v:5.3f}"
            cells.append(f"[{s}]" if a == arm else f" {s} ")
        print(f"  {step:>4}  {arm:>3}  {reward:>3.0f}   {''.join(cells)}")


def compute_cumulative_regret(env: BanditEnv, choices: np.ndarray) -> np.ndarray:
    """Cumulative expected regret: gap between best arm and chosen arm at each step."""
    return np.cumsum(env.best_prob - env.probs[choices])


def run_experiments(
    k: int, n_steps: int, n_runs: int, epsilon: float, c: float, base_seed: int,
    verbose: bool = False,
) -> tuple[np.ndarray, np.ndarray]:
    """
    Run n_runs independent experiments for each agent.

    Each run uses a fresh BanditEnv (same arm probs for both agents per run).
    Returns mean cumulative regret curves across runs for each agent.
    """
    regret_eg = np.zeros((n_runs, n_steps))
    regret_ucb = np.zeros((n_runs, n_steps))

    print(f"Running {n_runs} independent experiments ({n_steps} steps each) ...")
    if verbose:
        print(f"  {'Run':<6}  {'ε-greedy':>10}  {'UCB1':>10}")
        print(f"  {'-'*6}  {'-'*10}  {'-'*10}")
    for i in range(n_runs):
        seed = base_seed + i

        env_eg = BanditEnv(k=k, seed=seed)
        _, choices_eg = simulate(env_eg, EpsilonGreedy(k=k, epsilon=epsilon), n_steps)
        regret_eg[i] = compute_cumulative_regret(env_eg, choices_eg)

        env_ucb = BanditEnv(k=k, seed=seed)
        _, choices_ucb = simulate(env_ucb, UCB1(k=k, c=c), n_steps)
        regret_ucb[i] = compute_cumulative_regret(env_ucb, choices_ucb)

        if not verbose:
            continue
        print(f"  {i+1:<6}  {regret_eg[i, -1]:>10.2f}  {regret_ucb[i, -1]:>10.2f}")

        if (i + 1) % 10 == 0:
            eg_so_far = regret_eg[:i+1, -1]
            ucb_so_far = regret_ucb[:i+1, -1]
            print(f"  {'':6}  {'----------':>10}  {'----------':>10}")
            print(f"  {'mean':6}  {eg_so_far.mean():>10.2f}  {ucb_so_far.mean():>10.2f}")
            print(f"  {'std':6}  {eg_so_far.std():>10.2f}  {ucb_so_far.std():>10.2f}")
            print(f"  {'':6}  {'':>10}  {'':>10}")

    print("All runs complete.\n")
    return regret_eg.mean(axis=0), regret_ucb.mean(axis=0)


# ---------------------------------------------------------------------------
# Plotting
# ---------------------------------------------------------------------------

def plot_regret_curves(
    regret_eg: np.ndarray,
    regret_ucb: np.ndarray,
    epsilon: float,
    c: float,
    n_runs: int,
) -> None:
    plt.figure(figsize=(10, 6))
    plt.plot(regret_eg, label=f"ε-greedy (ε={epsilon})")
    plt.plot(regret_ucb, label=f"UCB1 (c={c})")
    plt.title(f"Mean Cumulative Regret over Time ({n_runs} runs)")
    plt.xlabel("Steps")
    plt.ylabel("Mean Cumulative Regret")
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    out = Path(__file__).parent / "output.png"  # regret_curves.png is the committed reference
    plt.savefig(out)
    print(f"Saved regret curves to {out}")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Multi-armed bandit: epsilon-greedy vs UCB1")
    parser.add_argument("--c", type=float, default=0.5,
                        help="UCB1 exploration constant (default 0.5; textbook UCB1 is sqrt(2)=1.414)")
    parser.add_argument("-v", "--verbose", action="store_true",
                        help="print the arm setup, step-by-step traces and per-run regret")
    args = parser.parse_args()

    K = 10
    N_STEPS = 1000
    N_RUNS = 50
    EPSILON = 0.1
    C = args.c
    SEED = 42

    N_TRACE = 20  # steps shown in the step-by-step trace

    print("=== Multi-Armed Bandit: ε-greedy vs UCB1 ===")
    print(f"Setup: {K} arms, {N_STEPS} steps/run, {N_RUNS} runs, seed={SEED}")
    print(f"Agents: ε-greedy (ε={EPSILON})  |  UCB1 (c={C})\n")

    if args.verbose:
        print_internals(K, EPSILON, C, SEED, N_TRACE)

    regret_eg, regret_ucb = run_experiments(K, N_STEPS, N_RUNS, EPSILON, C, SEED, args.verbose)

    winner = "UCB1" if regret_ucb[-1] < regret_eg[-1] else "ε-greedy"
    print("--- Results (mean cumulative regret after final step) ---")
    print(f"  ε-greedy : {regret_eg[-1]:.2f}")
    print(f"  UCB1     : {regret_ucb[-1]:.2f}")
    print(f"  Winner   : {winner} (lower is better)\n")

    plot_regret_curves(regret_eg, regret_ucb, EPSILON, C, N_RUNS)


def print_internals(K, EPSILON, C, SEED, N_TRACE):
    trace_env = BanditEnv(k=K, seed=SEED)
    best_arm = int(np.argmax(trace_env.probs))
    probs_str = "  ".join(f"{p:.3f}" for p in trace_env.probs)
    print(f"--- Bandit setup ---")
    print(f"  {K} arms")
    print(f"  True reward probs: [{probs_str}]")
    print(f"  Optimal arm: {best_arm}  (p={trace_env.best_prob:.3f})\n")

    print(f"--- Step-by-step trace: ε-greedy ({N_TRACE} steps) ---")
    trace_episode(BanditEnv(k=K, seed=SEED), EpsilonGreedy(k=K, epsilon=EPSILON), N_TRACE)

    print(f"\n--- Step-by-step trace: UCB1 ({N_TRACE} steps) ---")
    trace_episode(BanditEnv(k=K, seed=SEED), UCB1(k=K, c=C), N_TRACE)
    print()


if __name__ == "__main__":
    main()
