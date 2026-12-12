# Skill test scorecard — 2026-12-12

- **Branch:** `skill-test-2026-12-12`, cut from `main` at `26662cd`.
- **Method:** a separate agent played a terse senior ML practitioner. It knew only its persona and a few scenario beats, and never saw the skill instructions. I ran each skill exactly as its `SKILL.md` says. Transcripts: [create-demo](02a_create-demo_transcript.md), [discuss-demo](02b_discuss-demo_transcript.md).
- **Result:** both skills work end to end and produced good output. One demo was built and runs: `demos/tabular/01_xgboost_classification/`, ~5 s on CPU. Its discussion log is in the same folder.

**Bias warning:** the same assistant ran the skills, wrote the demo and graded it, and the "user" is a model with a scripted scenario. Treat the passes as "the instructions can be followed", not as proof that a real user would be happy. One real session by you would catch what this test can't.

---

## /create-demo

| Check (from SKILL.md) | Result |
|---|---|
| No demo named → shows backlog, asks, doesn't pick silently | ✅ |
| Confirms domain, number, name and model before writing files | ✅ |
| Asks about ambiguity (dataset, evaluation) | ✅ Asked hold-out vs CV |
| Mid-course scope change recorded in `demo_ideas.md` before building | ✅ The instructions only say this for *new* ideas; I applied it to a changed one too |
| Folder `demos/<domain>/<NN>_<short_name>/` | ✅ `demos/tabular/01_xgboost_classification/` |
| Script: self-contained, default input, CLI override, `-v`, clean default output | ✅ `--csv/--target` tested |
| `requirements.txt` with direct deps only, `>=` versions | ✅ |
| Two-part README | ✅ |
| venv + end-to-end run, output shown to the user | ✅ Rebuilt from scratch with the cache deleted |
| Backlog row → ✅ Done | ✅ |

### Gaps in the skill (suggested fixes)

1. **The README index isn't updated (most important).** The skill never says to add the demo to the main README's index. CONTRIBUTING requires that for demos added by hand. Result: a whole new **Tabular** domain now exists and is invisible from the README, its "Domains:" line and the structure section. I left it that way on purpose, to test the skill as written. **Fix:** add a step 8: update the README index, and for a new domain also the Domains line.
2. **No guidance for a new domain:** whether to add `<domain>_overview.md`, or where the domain goes in the README.
3. **Nothing about git hygiene for downloaded data.** `.gitignore` covers `output.png` but not cached datasets; I added `demos/tabular/*/titanic.csv` myself. **Fix:** "anything downloaded at runtime goes in `.gitignore`".
4. **"Default input bundled" vs "sample download fallback" is ambiguous,** and nothing covers a download host that's unreachable. Here openml.org was blocked, which ruled out the natural Adult/Census choice. **Fix:** say which is preferred, and allow bundling a file under ~100 KB.
5. **The README template assumes a pretrained model** ("model name, size, and what it was trained on"). That's awkward for models trained from scratch, like this one. **Fix:** "pretrained model or training setup".
6. **The hardware note says "MPS / CPU" only,** with no CUDA. This matches finding 4 in the earlier test report.
7. **No self-review step.** The first run printed `embarked 0%` for 2 missing rows, and a verbose table listed directions for columns that never contain NaN. I caught both, but the skill doesn't ask for it. **Fix:** "read the output as a learner: is any number misleading?"
8. **Ending with a narrowed request.** "Show the proposed ideas per domain" assumes no hint was given; the user said "tabular". I showed Tabular in full and the other domains in one line, which worked fine. **Fix:** "if the user names a domain, focus on it".

## /discuss-demo

| Check (from SKILL.md) | Result |
|---|---|
| No `profile.md` → reads `profile.example.md`; profile never mentioned | ✅ |
| Resolves "the xgboost one" to the right demo; reads script, README, existing log | ✅ |
| Opens with the exact "Where would you like to start…" question | ✅ |
| One topic at a time, pausing after each | ✅ 4 pauses |
| Wrong mental model corrected precisely, not deferred to | ✅ Corrected using the demo's own split thresholds |
| Short answer ("next") read as "move on" | ✅ |
| `discussions.md` created with header and date entry; append-only format | ✅ |
| `profile.md` created as a copy of the example and refined; example untouched | ✅ Gitignored, contents below |

### Gaps in the skill (suggested fixes)

1. **The skill contradicts itself on menus.** Phase 2 says to ask after each topic whether to "go deeper, move on, revisit, or jump" (a 4-way menu). The tone section says "don't present a menu of five options". I asked "go deeper or move on?", and offering one concrete next topic worked best. **Fix:** "after each topic, offer the single most useful next step".
2. **The learner profile lives in one place only.** `profile.md` is gitignored, so it exists only in that one clone. For you that clashes with keeping everything traceable from the Mac. **Fix:** document where it lives, or let `PROFILE_PATH` point outside the repo.
3. **Nothing asks for evidence.** The skill doesn't encourage checking answers against the demo itself. The strongest moment, correcting the mean-imputation model, came from running the fitted model. **Fix:** "when correcting or claiming behavior, prefer evidence from the demo's code or a quick run".
4. **Logging can repeat.** "Thanks" is listed as a trigger to save, so "save it" followed by "thanks" could log twice. **Fix:** "log once per session unless asked again".
5. **The profile has no place for corrections.** I added a "Corrections log" section. Since the skill asks it to track "corrections the user pushed back on or accepted", give that section a home in `profile.example.md`.

### `profile.md` as written (gitignored, so not in the commit)

Lines added to the starter profile:

- *Interaction style:* answers a single proposed next topic with "next", meaning "yes, go on"; offering one concrete next topic works better than a menu.
- *Recurring interests:* asks for the mechanism, "not the docs answer", step by step, then checks it against numbers from the demo. Treats a surprising number as a possible bug first (asked whether the CV vs hold-out gap meant leakage) before accepting noise.
- *Open threads:* Tabular 01: try `enable_categorical=True` for `deck` NaN routing; ablate `age__missing`.
- *Corrections log:* Tabular 01: held "XGBoost imputes NaN with the feature mean and stores it"; corrected to a per-split learned default branch using the demo's split thresholds; accepted at once.

## What's on the branch

- `demos/tabular/01_xgboost_classification/`: `run.py`, `requirements.txt`, `README.md`, `discussions.md`
- `docs/demo_ideas.md`: Tabular 01 rescoped and marked ✅ Done
- `.gitignore`: cached Titanic CSV
- `docs/skill_tests/`: this scorecard and both transcripts
- The README index is **not** updated (gap 1). Add it if you merge the demo.
