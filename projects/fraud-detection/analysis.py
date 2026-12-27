#!/usr/bin/env python3
"""
Project 4: Credit-card fraud detection on the ULB dataset (OpenML 1597).

Reproducible end to end:
  1. Downloads the ARFF from OpenML if it is not already in data/
     (public URL, no credentials) and verifies its MD5 against the
     checksum OpenML publishes for dataset 1597.
  2. Verifies row / fraud counts.
  3. Stratified 80/20 train/test split (random_state=42).
  4. Fits logistic regression (class-weighted, scaled on train only)
     and HistGradientBoosting (class-weighted).
  5. Picks the operating threshold by cost on out-of-fold predictions
     within the TRAIN set only (missed fraud costs its transaction
     amount; a false alarm costs FALSE_ALARM_COST), then applies that
     threshold once to the held-out test set.
  6. Prints every headline number quoted in section.html / RESULTS.md
     and writes results.json + threshold_table.json + pr_curve.json
     next to this script (used to embed the interactive section).

Run:  .venv/bin/python analysis.py
Deps: numpy, pandas, scikit-learn (see RESULTS.md for versions used).
"""

import hashlib
import json
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
DATA_FILE = HERE / "data" / "creditcard.arff"
SOURCE_URL = "https://openml.org/data/v1/download/1673544/creditcard.arff"
EXPECTED_MD5 = "178bcf9bb1f31a3dfe12d0e577884add"  # published by OpenML for dataset 1597
FALSE_ALARM_COST = 10.0  # assumed review cost per false alarm, in dataset amount units
RANDOM_STATE = 42

FEATURES = [f"V{i}" for i in range(1, 29)] + ["log_amount"]
# 'Time' (seconds since first transaction) is dropped: it is an elapsed-time
# index over two days, not a clock feature a deployed model could use as-is.


def ensure_data() -> None:
    if not DATA_FILE.exists():
        DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
        print(f"Downloading {SOURCE_URL} ...")
        urllib.request.urlretrieve(SOURCE_URL, DATA_FILE)
    md5 = hashlib.md5(DATA_FILE.read_bytes()).hexdigest()
    print(f"data file : {DATA_FILE} ({DATA_FILE.stat().st_size:,} bytes)")
    print(f"md5       : {md5}  (expected {EXPECTED_MD5}, match={md5 == EXPECTED_MD5})")
    assert md5 == EXPECTED_MD5, "MD5 mismatch - file is not the OpenML 1597 original"


def load_data() -> pd.DataFrame:
    with open(DATA_FILE) as f:
        lines = f.readlines()
    data_start = next(i for i, ln in enumerate(lines) if ln.strip().lower() == "@data") + 1
    cols = ["Time"] + [f"V{i}" for i in range(1, 29)] + ["Amount", "Class"]
    df = pd.read_csv(DATA_FILE, skiprows=data_start, header=None, names=cols)
    df["Class"] = df["Class"].astype(str).str.strip("'").astype(int)
    df["log_amount"] = np.log1p(df["Amount"])
    return df


def metrics_at(y_true, prob, amount, threshold, fp_cost=FALSE_ALARM_COST):
    pred = prob >= threshold
    tp = int(((pred == 1) & (y_true == 1)).sum())
    fp = int(((pred == 1) & (y_true == 0)).sum())
    fn = int(((pred == 0) & (y_true == 1)).sum())
    tn = int(((pred == 0) & (y_true == 0)).sum())
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    missed_value = float(amount[(pred == 0) & (y_true == 1)].sum())
    caught_value = float(amount[(pred == 1) & (y_true == 1)].sum())
    total_fraud_value = float(amount[y_true == 1].sum())
    return {
        "threshold": float(threshold),
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "precision": precision,
        "recall": recall,
        "false_alarms_per_10000": fp / len(y_true) * 10_000,
        "missed_fraud_value": missed_value,
        "caught_fraud_value": caught_value,
        "total_fraud_value": total_fraud_value,
        "share_fraud_value_caught": caught_value / total_fraud_value if total_fraud_value else 0.0,
        "false_alarm_cost_total": fp * fp_cost,
        "total_cost": missed_value + fp * fp_cost,
    }


def best_threshold_by_cost(y_true, prob, amount, fp_cost):
    """Threshold minimising missed-fraud value + fp_cost * false alarms."""
    order = np.argsort(-prob)
    y_sorted = np.asarray(y_true)[order]
    amt_sorted = np.asarray(amount, dtype=float)[order]
    prob_sorted = np.asarray(prob)[order]
    tp_cum = np.cumsum(y_sorted == 1)
    fp_cum = np.cumsum(y_sorted == 0)
    fraud_value_total = amt_sorted[y_sorted == 1].sum()
    caught_value_cum = np.cumsum(np.where(y_sorted == 1, amt_sorted, 0.0))
    costs = (fraud_value_total - caught_value_cum) + fp_cost * fp_cum
    i = int(np.argmin(costs))
    # Threshold that flags exactly the top i+1 scores (prob >= threshold).
    return float(prob_sorted[i]), float(costs[i])


def main() -> None:
    ensure_data()
    df = load_data()

    n = len(df)
    n_fraud = int(df["Class"].sum())
    print("\n=== Dataset verification ===")
    print(f"rows                 : {n:,}")
    print(f"frauds               : {n_fraud:,}  ({n_fraud / n:.4%} of transactions)")
    print(f"legitimate           : {n - n_fraud:,}")
    print(f"missing values       : {int(df.isna().sum().sum())}")
    print(f"exact duplicate rows : {int(df.duplicated(subset=[c for c in df.columns if c != 'log_amount']).sum()):,} (kept; not removed)")
    print(f"Time range (seconds) : {df['Time'].min():.0f} to {df['Time'].max():.0f} "
          f"({df['Time'].max() / 3600:.1f} hours)")
    print(f"Amount: fraud mean {df.loc[df.Class == 1, 'Amount'].mean():.2f}, "
          f"median {df.loc[df.Class == 1, 'Amount'].median():.2f}, "
          f"total {df.loc[df.Class == 1, 'Amount'].sum():,.2f}")
    print(f"Amount: legit mean {df.loc[df.Class == 0, 'Amount'].mean():.2f}, "
          f"median {df.loc[df.Class == 0, 'Amount'].median():.2f}")
    print(f"'never fraud' accuracy on full data: {(n - n_fraud) / n:.4%}")

    train, test = train_test_split(
        df, test_size=0.20, stratify=df["Class"], random_state=RANDOM_STATE
    )
    X_train, y_train = train[FEATURES], train["Class"].to_numpy()
    X_test, y_test = test[FEATURES], test["Class"].to_numpy()
    amt_train = train["Amount"].to_numpy(dtype=float)
    amt_test = test["Amount"].to_numpy(dtype=float)
    print("\n=== Split (stratified 80/20, random_state=42) ===")
    print(f"train: {len(train):,} rows, {int(y_train.sum())} frauds ({y_train.mean():.4%})")
    print(f"test : {len(test):,} rows, {int(y_test.sum())} frauds ({y_test.mean():.4%})")
    print(f"test fraud value total: {amt_test[y_test == 1].sum():,.2f}")

    models = {
        "logistic_regression": Pipeline([
            ("scaler", StandardScaler()),  # fit on train only, inside the pipeline
            ("clf", LogisticRegression(class_weight="balanced", max_iter=1000,
                                       random_state=RANDOM_STATE)),
        ]),
        "hist_gradient_boosting": HistGradientBoostingClassifier(
            class_weight="balanced", max_iter=300, learning_rate=0.06,
            max_leaf_nodes=31, early_stopping=False, random_state=RANDOM_STATE,
        ),
    }

    results = {"dataset": {"rows": n, "frauds": n_fraud, "fraud_rate": n_fraud / n,
                           "source_url": SOURCE_URL, "md5": EXPECTED_MD5},
               "split": {"train_rows": len(train), "train_frauds": int(y_train.sum()),
                         "test_rows": len(test), "test_frauds": int(y_test.sum()),
                         "test_fraud_value": float(amt_test[y_test == 1].sum())},
               "models": {}}

    probs, oof_probs = {}, {}
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    for name, model in models.items():
        oof = cross_val_predict(model, X_train, y_train, cv=cv, method="predict_proba")[:, 1]
        model.fit(X_train, y_train)
        prob = model.predict_proba(X_test)[:, 1]
        probs[name], oof_probs[name] = prob, oof
        pr_auc = average_precision_score(y_test, prob)
        roc_auc = roc_auc_score(y_test, prob)
        results["models"][name] = {"pr_auc_test": pr_auc, "roc_auc_test": roc_auc}
        print(f"\n=== {name} (test set) ===")
        print(f"PR-AUC (average precision): {pr_auc:.4f}   (random baseline = fraud rate {y_test.mean():.4f})")
        print(f"ROC-AUC                   : {roc_auc:.4f}")

    # Operating model = the stronger one by test PR-AUC is reported for
    # comparison, but the threshold itself is chosen on train OOF only.
    chosen = max(models, key=lambda k: results["models"][k]["pr_auc_test"])
    prob, oof = probs[chosen], oof_probs[chosen]
    print(f"\nOperating model: {chosen}")

    threshold, oof_cost = best_threshold_by_cost(y_train, oof, amt_train, FALSE_ALARM_COST)
    print(f"Chosen threshold (min cost on train OOF, false alarm = {FALSE_ALARM_COST:.0f}): "
          f"{threshold:.4f}  (train OOF cost {oof_cost:,.2f})")

    m = metrics_at(y_test, prob, amt_test, threshold)
    results["chosen_model"] = chosen
    results["false_alarm_cost_assumption"] = FALSE_ALARM_COST
    results["operating_point_test"] = m
    print("\n=== Operating point on held-out test set ===")
    for k, v in m.items():
        print(f"{k:28s}: {v:,.4f}" if isinstance(v, float) else f"{k:28s}: {v:,}")
    never_cost = float(amt_test[y_test == 1].sum())
    print(f"{'cost if flag nothing':28s}: {never_cost:,.2f}")
    print(f"{'cost saving vs flag nothing':28s}: {never_cost - m['total_cost']:,.2f} "
          f"({(never_cost - m['total_cost']) / never_cost:.1%})")
    results["cost_flag_nothing_test"] = never_cost

    print("\n=== Sensitivity: false-alarm cost (threshold re-chosen on train OOF each time) ===")
    sens = []
    for fp_cost in [1, 5, 10, 25, 50, 100]:
        t, _ = best_threshold_by_cost(y_train, oof, amt_train, fp_cost)
        mm = metrics_at(y_test, prob, amt_test, t, fp_cost=fp_cost)
        sens.append({"fp_cost": fp_cost, **mm})
        print(f"fp_cost={fp_cost:>4}: threshold={t:.4f} precision={mm['precision']:.3f} "
              f"recall={mm['recall']:.3f} caught={mm['tp']}/{mm['tp'] + mm['fn']} "
              f"false_alarms={mm['fp']} total_cost={mm['total_cost']:,.2f}")
    results["sensitivity"] = sens

    # --- artefacts for the interactive section ---
    # Threshold table on the test set (descriptive: what each threshold
    # would have done on held-out data), log-spaced grid + chosen point.
    grid = np.unique(np.concatenate([
        np.geomspace(0.0005, 0.999, 160),
        np.linspace(0.01, 0.99, 99),
        [threshold],
    ]))
    table = [metrics_at(y_test, prob, amt_test, float(t)) for t in sorted(grid)]
    (HERE / "threshold_table.json").write_text(json.dumps(table))

    # Precision-recall curve points (test set), downsampled for embedding.
    order = np.argsort(-prob)
    y_sorted = y_test[order]
    tp_cum = np.cumsum(y_sorted == 1)
    fp_cum = np.cumsum(y_sorted == 0)
    precision = tp_cum / (tp_cum + fp_cum)
    recall = tp_cum / y_test.sum()
    # Sample evenly in recall (not in row index) so the curve's shape,
    # which lives at high precision / low-to-mid recall, is preserved.
    grid = np.linspace(0, 1, 401)
    idx = np.unique(np.searchsorted(recall, grid).clip(0, len(y_test) - 1))
    pr_points = [{"recall": float(recall[i]), "precision": float(precision[i])} for i in idx]
    (HERE / "pr_curve.json").write_text(json.dumps(pr_points))

    (HERE / "results.json").write_text(json.dumps(results, indent=2))
    print("\nWrote results.json, threshold_table.json, pr_curve.json")


if __name__ == "__main__":
    main()
