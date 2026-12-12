# Testing record

The evidence behind the "How this repo is tested" section of the [main README](../../README.md): one independent test of the repo, one test of the two Claude Code skills, and two rounds of the test-and-fix loop. All of it ran on 2026-12-12.

An agent did the testing and fixing. A human set up the framework and made every decision about what to do. **[Human]** marks each such step.

## Timeline

| Step | What happened | Record |
|---|---|---|
| 1 | **[Human]** Asked for an independent test of the repo. Required that it run only on the GitHub copy, not the local one, and gave the agent access to the repo. Approved the test plan and limited how many demos would be run. | — |
| 2 | Independent repo test: README walkthrough, static checks on all 51 demos, a limited set of runs. 9 findings | [01_repo_test_report.md](01_repo_test_report.md) |
| 3 | **[Human]** Asked for the two skills to be tested with a simulated user, and approved the test plan. | — |
| 4 | Skill test: `/create-demo` built Tabular 01 and `/discuss-demo` discussed it, with a separate agent playing the user. 13 gaps in the skills | [02_skill_test_scorecard.md](02_skill_test_scorecard.md), [02a](02a_create-demo_transcript.md), [02b](02b_discuss-demo_transcript.md) |
| 5 | **[Human]** Designed the test-and-fix loop (below), decided that Tabular 01 should be added to `fix`, and approved the 10 round 1 fixes. Kept "make the repo public" for themselves. | — |
| 6 | Round 1: 10 commits on `fix` (Tabular 01 as `r1-00`, then fixes `r1-01` to `r1-10`); re-test on `retest-r1`, including a simulated-user re-run of both skills | [03_retest_r1_report.md](03_retest_r1_report.md), [03a](03a_retest_r1_skill_transcript.md) |
| 7 | **[Human]** Dropped one proposed item (adding `--verbose` to 12 older demos) and approved the other four. | — |
| 8 | Round 2: 4 items (3 commits) on `fix`; re-test on `retest-r2`. Nothing new found; no round 3 proposed | [04_retest_r2_report.md](04_retest_r2_report.md) |
| 9 | **[Human]** Asked for this write-up, chose to include these records and the simulated discussion log, and reviews the pull request. The agent doesn't merge. | — |

## The loop

1. **[Human, once]** Sets the rules: `fix` (cut from `main`) is the only merge candidate. The agent never merges, makes minimal fixes, re-tests on a new branch and stops after every round.
2. **[Human, every round]** Approves, edits or drops the proposed fixes.
3. Agent: applies one commit per approved item, tagged `rN-xx`.
4. Agent: cuts `retest-rN` from `fix` and re-tests from a fresh clone.
   - A fixed baseline every round: compile, links, secrets, requirements vs imports, the design-pattern scripts, and the CPU demos.
   - Targeted checks for each fix.
   - New simulated-user sessions whenever a skill changed.
5. Agent: writes the report (each fix verified or not, new issues, proposed next round) and **stops**.
6. **[Human]** Decides on the next round, or when to stop. Merge review is the human's.

## Notes

- **Branches.** Some records refer to two demos built only to test the skills: Time series 05 (on branch `retest-r1`) and RL 01 Q-learning (on branch `retest-r2`). They are not part of `main`.
- **Paths.** In these records, file paths and commit hashes refer to the branch each record was written on at the time.
- **Limits.**
  - The same model ran the skills, played the user and graded the results. A pass means "the instructions can be followed", not "a real user was happy".
  - Testing ran on a CPU-only machine without API keys or Ollama. CUDA and MPS paths, and demos needing a GPU, a key or Ollama, were checked statically only.
