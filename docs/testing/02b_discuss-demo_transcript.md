# /discuss-demo — simulated-user transcript (2026-12-12)

Same simulated user as the `/create-demo` test, in a new session. The assistant followed `.claude/skills/discuss-demo/SKILL.md`. Tool work between turns is summarized in *[brackets]*.

---

**User:** /discuss-demo the xgboost one

*[Phase 0: there was no `profile.md`, so the assistant read `profile.example.md`. Phase 1: "xgboost" matched only `demos/tabular/01_xgboost_classification`. Read `run.py` and `README.md`; there was no `discussions.md` yet.]*

**Assistant:** **Tabular 01 — XGBoost vs logistic regression (Titanic)**: boosted trees reading raw NaNs vs an imputed linear baseline, compared on hold-out + 5-fold CV with a side-by-side importance table. Where would you like to start — a quick overview, a code walkthrough, or a specific aspect?

**User:** code walkthrough

**Assistant:** run.py top to bottom, ~170 lines:
1. `load_data` — cached CSV or `--csv/--target`; keeps 8 columns, drops leaky seaborn extras (`alive`, `who`, `class`).
2. `encode` — get_dummies on non-numerics; a NaN categorical becomes all-zero dummies, so XGBoost only sees NaN in numeric columns (just `age`); `deck`'s 77% missingness reaches both models as "no deck dummy set".
3. `build_models` — XGB 300 trees/depth 4/lr 0.05/subsample+colsample 0.8/hist; LR = median imputer with `add_indicator` → scaler → LR (`age__missing`).
4. Main loop — stratified 80/20 + ROC, then 5-fold `cross_val_score` (clones + refits per fold, imputer included).
5. `importance_table` — gain aligned to encoded columns, LR coef with indicator names, both normalized.
6. `show_missing_directions` (`-v`) — `trees_to_dataframe()`; NaN direction = `Missing` child equals `Yes` child.

Knobs: `max_depth`, `n_estimators`×`learning_rate`, `SEED`. Go deeper on any of these, or move on?

**User:** how does xgboost actually handle missing values? not the docs answer

**Assistant:** With `hist`: (1) per-node histograms of G and H over non-missing rows; the missing rows' G and H = node total − histogram sum. (2) Each threshold is scored twice, with missing stats on the left and then on the right (gain formula with λ and γ); the best (threshold, direction) pair wins and is stored as a `default_left` bit. (3) At inference, NaN follows the bit, with no substitution. Consequences: missingness is routed, not valued, and decided per node (347 age splits go left, 578 right); tree 0 at `age < 7` sends NaN to `>= 7` ("unknown age" behaves like "adult"); failure mode: nodes with no NaN in training get an arbitrary bit; gotcha: CSR absent entries count as missing, not zero. Want to go further on this, or move on?

**User:** so it basically imputes NaN with the feature mean at train time and stores that for inference. is that right?

*[Checked this against the fitted model: the threshold at every `age` split, and which side NaN goes to.]*

**Assistant:** No. Nothing is imputed and no value is stored — one direction bit per split, chosen by gain. Test: imputing a value v would put NaN rows on the same side as real age = v at every split. Here (train mean 29.8), 30 splits send NaN down the `age < 10` side, 62 down the `age >= 50` side, extremes `< 2` and `>= 80`. No single number fits. NaN is effectively its own category, routed per node. Closest correct one-liner: "a learned, per-split default branch for missing." Mean imputation is what the LR pipeline does (with the median); its `age__missing` indicator is the linear model's crude version of the same idea.

**User:** right, per-split routing not a value. got it.

**Assistant:** Next up would be the design decisions — why Titanic, why one-hot for both models, and why gain over SHAP. Want that?

**User:** next

**Assistant:** Design decisions: Titanic (CPU, real NaNs, reachable; cost: 891 rows make comparisons noisy; Adult/Census as the larger alternative); same one-hot for both (keeps the table aligned; cost: no native categorical splits, and `deck` NaN never gets a learned branch); gain over SHAP (free; cost: splits credit across `sex_female`/`sex_male`, no sign; SHAP is Tabular 02); no early stopping (fixed 300 trees on 891 rows; first thing to add on real data). Go deeper on one of these, or move on?

**User:** ok save it

*[Phase 3: created `discussions.md` with its header and a 2026-12-12 entry. Created `profile.md` as a copy of `profile.example.md` and added the patterns observed this session; the example file was left unchanged.]*

**Assistant:** Logged to demos/tabular/01_xgboost_classification/discussions.md (new file, 2026-12-12 entry): walkthrough, the hist/default-direction mechanics, the mean-imputation correction with the split-threshold evidence, design decisions, and three follow-ups.

**User:** thanks
