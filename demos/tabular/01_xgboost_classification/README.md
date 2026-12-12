# 01 XGBoost vs logistic regression (Titanic)

Gradient-boosted trees against a linear baseline on tabular data with real missing values: XGBoost reads the NaNs directly, logistic regression gets the usual imputation pipeline. Prints hold-out and 5-fold CV metrics and a side-by-side feature importance table, and saves ROC curves to `output.png`.

- **Models:** XGBoost (300 trees, depth 4, `hist` split finding) and scikit-learn `LogisticRegression`. Both train from scratch in a few seconds; no pretrained weights.
- **Data:** Titanic passenger list, 891 rows, 8 features (`pclass, sex, age, sibsp, parch, fare, embarked, deck`), target `survived`. Real missingness: `deck` 77%, `age` 20%, `embarked` 2 rows.
- **Hardware:** CPU only.

## Run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python run.py                               # Titanic
python run.py --csv my_data.csv --target y  # any CSV with a binary 0/1 target
python run.py -v                            # internals: encoding, NaN routing per split, imputer stats
```

On first run it downloads the Titanic CSV (~57 KB, from the seaborn-data repo on GitHub) into this folder. A full run takes about 5 seconds.

Expected output, roughly:

```
model    hold-out AUC    acc  logloss     5-fold AUC
XGBoost         0.816  0.799    0.503    0.879 ± 0.022
LogReg          0.836  0.793    0.477    0.853 ± 0.025
```

The two evaluations disagree on which model wins. That's the point of printing both: on 891 rows, one 179-row hold-out set is noisy (fold AUCs spread by about ±0.02), so trust the CV column.

## Background

### The problem

Most business data is tabular: mixed numeric and categorical columns, gaps, skewed distributions, a few thousand to a few million rows. On this kind of data, gradient-boosted decision trees (XGBoost, LightGBM, CatBoost) are still the default strong model and usually beat deep nets. Logistic regression is the baseline you always run first: fast, calibrated, explainable, and hard to beat when the signal is roughly linear and additive.

### How XGBoost works

- **Boosting:** trees are added one at a time; each new tree fits the gradient of the loss with respect to the current predictions (for log loss, roughly the residual `y − p`). The learning rate shrinks each tree's contribution.
- **Second-order objective:** each split is scored with both the gradient and the Hessian of the loss, plus L2 (`lambda`) and per-leaf (`gamma`) penalties. "Gain" is that regularized loss reduction.
- **Histogram split finding (`tree_method="hist"`):** numeric features are bucketed into at most 256 bins once up front, so finding a split costs O(bins), not O(rows). This is what makes it fast on CPU.
- **Sparsity-aware splits, i.e. how missing values are handled:** at every split, XGBoost tries sending all rows with a NaN in that feature left, then right, and keeps whichever direction gives more gain. That **default direction** is stored in the node, and at inference a NaN simply follows it. Nothing is imputed: the same feature can send NaNs left in one tree and right in another, depending on what helped there. `-v` prints the count per direction for `age` across all trees.

### How the logistic regression baseline sees the same data

A linear model can't take NaN, so the pipeline does three things:

1. Median imputation.
2. A binary `age__missing` indicator column, so the model can still learn whether "age unknown" carries signal.
3. Standardization, so the coefficients are comparable and regularization treats features evenly.

Categoricals are one-hot encoded for both models. A missing `deck` or `embarked` becomes all-zero dummies, so neither model sees a NaN for those. This matches how most pipelines encode them.

### Reading the importance table

| Column | Meaning |
|---|---|
| `xgb_gain_share` | Share of the total split gain contributed by the feature, summed over all trees. |
| `lr_coef` | Change in log-odds per 1 standard deviation of the feature, others held fixed. Signed. |
| `lr_abs_share` | `abs(lr_coef)` normalized to sum to 1, so it lines up with the gain share. |

These answer different questions, so the ranks are expected to disagree:

- **Gain is unsigned and depends on the model.** Correlated features split the credit between them (for example `sex_female` and `sex_male` are perfectly anti-correlated), and features the trees used early collect most of the gain.
- **Coefficients assume linearity and share credit with correlated features.** `fare` ranks first by gain but near the bottom by coefficient. It is continuous and skewed, so the trees split on it at many thresholds and collect gain at each one. In the linear model, most of what `fare` says is already carried by `pclass`, which leaves `fare` a small slope.

For per-prediction, model-agnostic attributions, use SHAP (backlog item Tabular 02).

### Variants

| Library | Distinctive choice | When to pick it |
|---|---|---|
| XGBoost | Level-wise trees, sparsity-aware splits, mature GPU support | Solid default; widest ecosystem |
| LightGBM | Leaf-wise growth, GOSS sampling, native categorical splits | Larger data, faster training |
| CatBoost | Ordered boosting, target statistics for categoricals | Many high-cardinality categoricals, little tuning |
| Logistic regression | Linear in log-odds, convex | Baseline, calibration, regulated settings |

### Practical knobs

- **Model capacity:** `max_depth` (3–8) and `n_estimators` × `learning_rate` trade bias for variance. Lower the learning rate and add trees for the last bit of accuracy, using early stopping on a validation set.
- **Row and column sampling:** `subsample` and `colsample_bytree` (0.6–0.9) decorrelate trees, which matters on small data like this.
- **Regularization:** `min_child_weight`, `lambda` and `gamma` matter when trees overfit noise.
- **Missing values:** leave NaN as NaN. Impute only when missingness carries no signal and you need the same features in a linear model.
- **Export:** `model.save_model("model.json")` gives a portable model. XGBoost models also convert to ONNX via `onnxmltools` (see `demos/serving/02_onnx_runtime`).
