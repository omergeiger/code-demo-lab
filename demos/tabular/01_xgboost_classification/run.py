"""XGBoost vs logistic regression on tabular data with real missing values.

Default data: Titanic (891 passengers). XGBoost gets the raw NaNs and learns a
default branch per split; logistic regression gets the standard imputation
pipeline. Prints hold-out and 5-fold CV metrics, a side-by-side feature
importance table, and saves ROC curves to output.png.

    python run.py                          # Titanic, downloaded once
    python run.py --csv my.csv --target y  # your own binary-target CSV
    python run.py -v                       # show the internals
"""

import argparse
import os
import urllib.request

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, log_loss, roc_auc_score, roc_curve
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

HERE = os.path.dirname(os.path.abspath(__file__))
TITANIC_URL = "https://raw.githubusercontent.com/mwaskom/seaborn-data/master/titanic.csv"
TITANIC_CACHE = os.path.join(HERE, "titanic.csv")
TITANIC_FEATURES = ["pclass", "sex", "age", "sibsp", "parch", "fare", "embarked", "deck"]
SEED = 42


def load_data(csv_path, target):
    if csv_path is None:
        if not os.path.exists(TITANIC_CACHE):
            print(f"Downloading Titanic (~57 KB) from {TITANIC_URL}")
            urllib.request.urlretrieve(TITANIC_URL, TITANIC_CACHE)
        df = pd.read_csv(TITANIC_CACHE)
        return df[TITANIC_FEATURES], df["survived"]
    df = pd.read_csv(csv_path)
    return df.drop(columns=[target]), df[target]


def encode(X):
    """One-hot the categoricals; numerics keep their NaNs.

    A missing categorical becomes all-zeros across its dummies, which both
    models can read as "none of the known levels".
    """
    cats = X.select_dtypes(exclude="number").columns.tolist()
    return pd.get_dummies(X, columns=cats, dtype=float), cats


def build_models():
    xgb = XGBClassifier(
        n_estimators=300, max_depth=4, learning_rate=0.05,
        subsample=0.8, colsample_bytree=0.8,
        tree_method="hist", eval_metric="logloss", random_state=SEED,
    )
    # Imputation + "was missing" indicator columns + scaling: the usual
    # price of admission for a linear model on data with gaps.
    lr = make_pipeline(
        SimpleImputer(strategy="median", add_indicator=True),
        StandardScaler(),
        LogisticRegression(max_iter=1000),
    )
    return {"XGBoost": xgb, "LogReg": lr}


def show_missing_directions(xgb, nan_cols):
    """Summarize where XGBoost sends missing values at each split."""
    trees = xgb.get_booster().trees_to_dataframe()
    splits = trees[trees["Feature"] != "Leaf"].copy()
    splits["missing_goes"] = np.where(splits["Missing"] == splits["Yes"], "left (<)", "right (>=)")
    print(f"\n[verbose] default direction for NaN at splits on columns that contain NaN "
          f"({nan_cols}), all trees:")
    summary = (splits[splits["Feature"].isin(nan_cols)]
               .groupby(["Feature", "missing_goes"]).size().unstack(fill_value=0))
    print(summary.to_string())
    print("\n[verbose] tree 0 splits (Missing = node a NaN is routed to):")
    t0 = trees[(trees["Tree"] == 0) & (trees["Feature"] != "Leaf")]
    print(t0[["ID", "Feature", "Split", "Yes", "No", "Missing", "Gain"]].to_string(index=False))


def importance_table(xgb, lr, columns):
    # "total_gain" sums gain over every split on a feature; "gain" is the
    # per-split average, which overstates features used in only a few splits.
    gain = xgb.get_booster().get_score(importance_type="total_gain")
    gain = pd.Series({c: gain.get(c, 0.0) for c in columns})
    # Label coefficients from what the imputer actually output: it drops
    # columns that were all-NaN in training and appends indicator columns.
    imputer = lr.named_steps["simpleimputer"]
    lr_cols = [c.replace("missingindicator_", "") + "__missing"
               if c.startswith("missingindicator_") else c
               for c in imputer.get_feature_names_out()]
    coef = pd.Series(lr.named_steps["logisticregression"].coef_[0], index=lr_cols)
    table = pd.DataFrame({
        "xgb_gain_share": gain / gain.sum(),
        "lr_coef": coef,
        "lr_abs_share": coef.abs() / coef.abs().sum(),
    })
    return table.sort_values("xgb_gain_share", ascending=False, na_position="last")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--csv", help="CSV with a binary target column (default: Titanic)")
    parser.add_argument("--target", default="survived", help="target column for --csv")
    parser.add_argument("-v", "--verbose", action="store_true", help="print pipeline internals")
    args = parser.parse_args()

    X_raw, y = load_data(args.csv, args.target)
    X, cats = encode(X_raw)
    columns = X.columns.tolist()
    print(f"Data: {len(X)} rows, {X_raw.shape[1]} raw features -> {X.shape[1]} encoded, "
          f"positive rate {y.mean():.2f}")
    missing = X_raw.isna().sum()
    missing = missing[missing > 0].sort_values(ascending=False)
    print("Missing: " + ", ".join(f"{c} {n} ({n / len(X_raw):.1%})" for c, n in missing.items()))
    if args.verbose:
        print(f"\n[verbose] categoricals one-hot encoded: {cats}")
        print(f"[verbose] encoded columns ({len(columns)}): {columns}")
        print("[verbose] first 3 encoded rows (NaN kept for XGBoost):")
        print(X.head(3).to_string())

    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, stratify=y, random_state=SEED)
    models = build_models()
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)

    print(f"\n{'model':<8} {'hold-out AUC':>12} {'acc':>6} {'logloss':>8} {'5-fold AUC':>14}")
    probs = {}
    for name, model in models.items():
        model.fit(X_tr, y_tr)
        p = model.predict_proba(X_te)[:, 1]
        probs[name] = p
        cv_auc = cross_val_score(model, X, y, cv=cv, scoring="roc_auc")
        print(f"{name:<8} {roc_auc_score(y_te, p):>12.3f} {accuracy_score(y_te, p > 0.5):>6.3f} "
              f"{log_loss(y_te, p):>8.3f} {cv_auc.mean():>8.3f} ± {cv_auc.std():.3f}")

    xgb, lr = models["XGBoost"], models["LogReg"]
    if args.verbose:
        print(f"\n[verbose] XGBoost: {xgb.n_estimators} trees, max_depth {xgb.max_depth}, "
              f"lr {xgb.learning_rate}, hist split finding")
        show_missing_directions(xgb, X.columns[X.isna().any()].tolist())
        imp = lr.named_steps["simpleimputer"]
        print(f"\n[verbose] LogReg imputer medians: "
              f"{ {c: round(float(v), 2) for c, v in zip(columns, imp.statistics_)} }")
        print(f"[verbose] LogReg added missing-indicator columns for: "
              f"{[columns[i] for i in imp.indicator_.features_]}")
        print(f"[verbose] LogReg intercept {lr.named_steps['logisticregression'].intercept_[0]:.3f}")

    print("\nFeature importance (hold-out fit)")
    table = importance_table(xgb, lr, columns)
    print(table.to_string(float_format=lambda v: f"{v:.3f}", na_rep="-"))
    print("Note: gain = loss reduction when a tree splits on the feature; lr_coef = change in "
          "log-odds per 1 std of the feature, holding others fixed. Different questions, so "
          "ranks can disagree. '__missing' rows exist only for LogReg.")

    plt.figure(figsize=(5, 5))
    for name, p in probs.items():
        fpr, tpr, _ = roc_curve(y_te, p)
        plt.plot(fpr, tpr, label=f"{name} (AUC {roc_auc_score(y_te, p):.3f})")
    plt.plot([0, 1], [0, 1], "k--", lw=0.8)
    plt.xlabel("False positive rate")
    plt.ylabel("True positive rate")
    plt.title("Hold-out ROC")
    plt.legend(loc="lower right")
    plt.tight_layout()
    out = os.path.join(HERE, "output.png")
    plt.savefig(out, dpi=120)
    print(f"\nSaved ROC curves to {out}")


if __name__ == "__main__":
    main()
