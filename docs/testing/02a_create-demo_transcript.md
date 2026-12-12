# /create-demo — simulated-user transcript (2026-12-12)

- **User:** a separate agent playing a terse, senior ML practitioner. It knew only its persona and a few scenario beats (open vaguely, pick the XGBoost idea, add a feature-importance twist partway through, question one number). It never saw the skill's instructions.
- **Assistant:** ran `/create-demo` from `.claude/skills/create-demo/SKILL.md`.
- **Tool work between turns** is summarized in *[brackets]*.

---

**User:** /create-demo — want something tabular, not sure what yet

*[Read `docs/demo_ideas.md`: there are 5 proposed Tabular ideas and nothing built in that domain.]*

**Assistant:** Nothing in tabular is built yet — these are the proposed ideas from docs/demo_ideas.md:
- 01 XGBoost Classification — XGBoost on a structured dataset vs a logistic regression baseline
- 02 SHAP Feature Importance — explain a tree model with SHAP waterfall + beeswarm plots
- 03 AutoML with AutoGluon — one fit() call finds model + features
- 04 Anomaly Detection with Isolation Forest — flag anomalous rows, visualize isolation scores
- 05 LightGBM + Optuna — Bayesian hyperparameter search on LightGBM

(Other domains have open ideas too — vision, NLP, audio, image gen, multimodal, serving, RL — if none of these fit.) Which one, or something new?

**User:** 01. xgboost vs LR baseline. want a dataset with real missing values though, small, cpu-only

*[Checked which data sources this sandbox can reach: openml.org is blocked, and the seaborn-data repo on GitHub is reachable.]*

**Assistant:** Proposal — confirm before I write anything:
- Path: demos/tabular/01_xgboost_classification/ (first tabular demo)
- Data: Titanic (891 rows, 8 features used). Real missingness: age ~20%, deck ~77%, embarked 2 rows. Downloaded once from the seaborn-data GitHub repo (~57 KB) and cached; `--csv PATH` to use your own (with `--target` column name).
- Models: XGBoost (hist trees) fed raw NaNs — learns a default direction per split; logistic regression behind median/mode imputation + missing-indicator columns, one-hot, scaling
- Eval: stratified 80/20 split, ROC-AUC + accuracy + log loss; ROC curves to output.png
- `-v`: shapes and missing counts, encoded matrix, tree count/depth, per-split default directions, LR coefficients

One open choice: hold-out only, or 5-fold CV too? With 891 rows a single split is noisy (AUC can move ±0.02). I'd default to 5-fold CV alongside the hold-out numbers.

**User:** 5-fold CV yes. also add feature importance side by side — xgb gain-based vs LR coefficients, same table.

*[Updated the backlog row's description to the new scope before writing any demo files.]*

**Assistant:** Added — and I've updated the backlog row to the new scope before building. To make the table honest, both models get the same encoded columns, so rows line up 1:1. Columns: XGB gain share, LR coefficient on standardized features (signed), LR |coef| share. Caveat printed under the table: gain and coefficients answer different questions, so rank disagreement is expected. Building and running it now.

**User:** ok go

*[Wrote `run.py`, `requirements.txt` and `README.md`; built a fresh venv and ran it.]*

*[Self-review of the output found two problems, both fixed: (1) `embarked 0%` rounded 2 missing rows away, so the output now shows counts plus percentages; (2) the verbose "NaN direction" table listed columns that never contain NaN, which is meaningless, so it now covers only the NaN-bearing columns.]*

*[Rebuilt the venv from scratch and deleted the cached CSV to simulate a true first run; also tested `--csv/--target` with a custom CSV. Added the cached CSV to `.gitignore` and marked the backlog row ✅ Done.]*

**Assistant:** Done — demos/tabular/01_xgboost_classification/. Ran end to end from a fresh venv, ~5 s on CPU:
```
Data: 891 rows, 8 raw features -> 17 encoded, positive rate 0.38
Missing: deck 688 (77.2%), age 177 (19.9%), embarked 2 (0.2%)

model    hold-out AUC    acc  logloss     5-fold AUC
XGBoost         0.816  0.799    0.503    0.879 ± 0.022
LogReg          0.836  0.793    0.477    0.853 ± 0.025
...
```
ROC curves saved to output.png; `-v` shows NaN routing (age: 347 splits left, 578 right). Backlog row marked ✅ Done.

**User:** xgb loses on hold-out (0.816 vs 0.836) but wins 5-fold by 0.026 — is that just the one split being unlucky, or is CV using different params / leaking something? if it's noise fine, I'm done with it.

*[Checked: per-fold AUCs, and the hold-out repeated over 20 random seeds.]*

**Assistant:** Noise — checked rather than assumed: same estimators (cloned); no leak (imputer/scaler refit per fold inside the pipeline; only get_dummies sees all rows, no target or statistics); XGB wins all 5 folds; over 20 hold-out seeds XGB wins 17/20, mean +0.021, range −0.016 to +0.078. Seed 42 is one of the 3 losing splits.

**User:** fine, unlucky seed. done with it.
