# Discussion Log — Tabular 01: XGBoost vs logistic regression (Titanic)

> **Simulated session.** The "user" in the 2026-12-12 entry was an agent playing a learner persona, as part of testing `/discuss-demo`. See [docs/testing/](../../../docs/testing/).

## 2026-12-12

### Topics covered
- Code walkthrough (2b)
- Deep dive: how XGBoost handles missing values, at the mechanism level
- Correction: per-split routing vs mean imputation
- Design decisions (2c)

### Key points

**Code walkthrough**

- `encode` one-hot encodes the categoricals, and a NaN categorical becomes an all-zero dummy row. So XGBoost only ever sees NaN in numeric columns: here only `age`. `deck`'s 77% missingness reaches both models as "no deck dummy set".
- The LR pipeline is `SimpleImputer(median, add_indicator=True)` → `StandardScaler` → `LogisticRegression`. The `age__missing` indicator is how the linear model can still use "age unknown".
- `cross_val_score` clones and refits the whole pipeline per fold, so there's no imputer leak.
- `-v` reads `trees_to_dataframe()`. A split's NaN direction is whether its `Missing` child equals its `Yes` child.

**Missing values in XGBoost (`hist`)**

- At each node, per-feature gradient and Hessian histograms are built over the non-missing rows. The missing rows' (G, H) is the node total minus the histogram sum.
- Each threshold is scored twice, with the missing rows on the left and then on the right. The best (threshold, direction) pair is kept, and the direction is stored as one `default_left` bit per node.
- At inference, a NaN follows that bit.
- **Failure mode:** a node that saw no NaNs in training scores both directions the same, so its bit is effectively arbitrary. NaNs that only appear in production get routed arbitrarily.
- **Gotcha:** in sparse (CSR) input, absent entries count as missing, not zero.

**Correction (user's model: "imputes NaN with the feature mean and stores it")**

The model was wrong, and the demo shows it. With a train mean age of 29.8:
- 30 splits treat NaN as `age < 10`
- 62 splits treat NaN as `age >= 50`
- the extremes are `< 2` and `>= 80`

No single imputed value fits all of those. NaN acts as its own category, routed per split by gain. The user accepted "a learned, per-split default branch for missing".

**Design decisions**

- **Titanic:** small, CPU-only, real missing values, reachable source. The cost is noise: 891 rows, and the hold-out winner flips with the seed (XGBoost wins 17/20 seeds, mean +0.021 AUC). Adult/Census was named as the larger alternative.
- **Shared one-hot encoding** keeps the importance table aligned. The cost: XGBoost loses `enable_categorical` set splits, and a NaN `deck` never gets its own learned branch.
- **Gain rather than SHAP:** gain is free, but it splits credit across correlated dummies (`sex_female` and `sex_male`) and has no sign. SHAP is Tabular 02.
- **No early stopping:** a fixed 300 trees, with no validation split on 891 rows. It's the first thing to add on real data.

### Open questions / follow-ups
- Variant: `enable_categorical=True` with raw categoricals, to see how `deck` NaN routing compares with the all-zero dummies.
- Measure how much `age__missing` contributes to LR (ablation).
- Tabular 02 (SHAP) as the follow-up to the gain-vs-coefficient comparison.
