# Re-test, round 2 — `fix` @ 5336fcc

- **Date:** 2026-12-12
- **Branch:** `retest-r2`, cut from `fix`. Fresh clone from GitHub; Linux, Python 3.13, CPU only, no keys, no Ollama.
- **Scope:** round 2 fixes r2-1, r2-2, r2-4 and r2-5. Item 3 (`--verbose` in 12 older demos) was dropped by decision.
- **On this branch only:** this report and the skill-test demo `demos/rl/01_q_learning_frozenlake/` (with its README row and backlog status). Neither is proposed for `fix`.

## Round 2 fixes: verification

| # | Commit | Fix | Result |
|---|---|---|---|
| r2-1 | e643f76 | `scikit-learn>=1.3` on its package line | ✅ Every requirement line in every demo has a `>=` version (or a git URL); the comment is restored |
| r2-2 | 9e94821 | `/create-demo`: report any difference from the confirmed spec | ✅ Exercised in the simulated session below |
| r2-4 | 5336fcc | The bandit writes a gitignored `output.png`; the committed `regret_curves.png` is kept | ✅ After a default run and a `--c 2.0` run, `git status` is clean |
| r2-5 | 9e94821 | New-domain README sections follow the order of the `Domains:` line | ✅ The rule is clear in `SKILL.md`, and the current README already follows that order. ⚠️ Not exercised in a run: this round's demo went into an existing domain |

Baseline, unchanged from round 1:
- Python compiles.
- No broken links.
- No secrets.
- 46/46 design-pattern scripts pass.
- Bandit: UCB1 35.3 vs ε-greedy 73.8.
- Tabular 01: same numbers as before.
- 02 SDK basics, 03 and 03a exit cleanly without a key.

## Simulated `/create-demo` session (fresh agent)

**Request:** RL 01 Q-learning on FrozenLake, 8×8, slippery, with at least **90% success over 1,000 eval episodes**.

**The spec needed changing.** Value iteration on the true transition model showed that, with gymnasium's default 100-step limit for 8×8, the best possible success rate is **64.1%**. So the target was impossible as stated. The assistant raised this *before* building and proposed a 1,000-step limit, under which the optimum is 100%. The user agreed and asked for the non-default limit to be loud in the output.

**Built:** `demos/rl/01_q_learning_frozenlake/`.
- 10,000 episodes, ~12 s.
- 100.0% greedy success, with the optimum (100.0%) printed next to it.
- The policy printed as arrows.
- The 64.1% default-limit figure printed in a `***` banner.

**Differences reported unprompted when the demo was done**, as the r2-2 rule requires:
1. `-v` now shows the first updates that carry reward, not "the first episodes", which were all zero updates.
2. The heatmap also shows the arrows.
3. γ = 0.999 (it hadn't been specified).

The user accepted all three: "you flagged them".

## Issues found this round

| ID | Severity | Where | Issue |
|---|---|---|---|
| — | Low | the test demo only (not on `fix`) | Its README says γ = 0.99 reaches ~97.6%. That figure came from a 20,000-episode trial, not the demo's 10,000-episode default. It would need re-measuring if that demo is ever adopted |

Nothing new was found on `fix`.

## Proposed round 3

**None required.** Every item from the original test report and the skill scorecard is either fixed and verified on `fix`, or closed by your decision:
- `--verbose` in older demos: dropped
- making the repo public: yours, at launch

What still can't be verified here: the CUDA and MPS device paths, and demos needing a GPU, keys, Ollama or downloads over 1 GB.

**Recommendation:** `fix` (5336fcc) is ready for your merge review.
