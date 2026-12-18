"""Lessons 11-12: chronological, leakage-aware DataCo order-risk experiment.

Run: python lesson11_12_predictive.py --data-dir ../PowerBI_Data
The NumPy logistic model and baselines require only pandas and numpy.
If scikit-learn is installed, also evaluate sklearn logistic and random forest.
No raw data are written; output tables are aggregated.
"""
from pathlib import Path
import argparse
import json
import numpy as np
import pandas as pd


def metrics(y, p, threshold=0.5):
    """Binary classification metrics; positive class = late order."""
    y = np.asarray(y, dtype=int)
    p = np.asarray(p, dtype=float)
    pred = (p >= threshold).astype(int)
    tp = int(((y == 1) & (pred == 1)).sum())
    fp = int(((y == 0) & (pred == 1)).sum())
    tn = int(((y == 0) & (pred == 0)).sum())
    fn = int(((y == 1) & (pred == 0)).sum())
    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0
    # Average precision groups tied scores rather than arbitrarily breaking ties.
    ranked = pd.DataFrame({"p": p, "y": y}).groupby("p", sort=True)["y"].agg(["sum", "size"])
    ranked = ranked.sort_index(ascending=False)
    cumulative_tp = ranked["sum"].cumsum()
    cumulative_n = ranked["size"].cumsum()
    ap = float(((cumulative_tp / cumulative_n) * ranked["sum"] / y.sum()).sum())
    # AUC via average ranks (ties get the same average rank).
    ranks = pd.Series(p).rank(method="average").to_numpy()
    n_pos = int(y.sum())
    n_neg = len(y) - n_pos
    auc = (ranks[y == 1].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg)
    k = max(1, int(np.ceil(len(y) * 0.20)))
    # Stable ties use the chronological/order-ID input order.
    top = np.argsort(-p, kind="stable")[:k]
    return {
        "threshold": threshold, "orders": len(y), "accuracy": (tp+tn)/len(y),
        "precision": precision, "recall": recall, "f1": f1,
        "average_precision": ap, "roc_auc": float(auc),
        "brier_score": float(np.mean((p-y)**2)),
        "top20_orders": k, "top20_late_rate": float(y[top].mean()),
        "top20_late_capture": float(y[top].sum()/y.sum()),
        "tp": tp, "fp": fp, "tn": tn, "fn": fn,
    }


def load_data(data):
    orders = pd.read_csv(data / "fact_orders.csv", parse_dates=["order_date_key"])
    geo = pd.read_csv(data / "dim_geography.csv")
    lines = pd.read_csv(data / "fact_order_lines.csv", usecols=["order_id", "quantity"])
    assert len(orders) == 65752 and orders["order_id"].is_unique
    assert lines.groupby("order_id")["quantity"].sum().reindex(orders["order_id"]).eq(
        orders.set_index("order_id")["ordered_units"]
    ).all(), "Ordered units are inconsistent with the order lines."
    # Use historical shipment-eligible orders. Eligibility is not an input feature.
    orders = orders.loc[orders["eligible_lines"] > 0].copy()
    assert len(orders) == 62897
    assert orders["order_late_flag"].isin([0, 1]).all()
    orders = orders.merge(
        geo[["geography_key", "market"]], on="geography_key",
        how="left", validate="many_to_one"
    )
    assert orders["market"].notna().all()
    orders["order_month"] = orders["order_date_key"].dt.month.astype(str)
    orders["order_weekday"] = orders["order_date_key"].dt.day_of_week.astype(str)
    return orders.sort_values(["order_date_key", "order_id"]).reset_index(drop=True)


CAT = ["shipping_mode", "customer_segment", "market", "order_month", "order_weekday"]
NUM = ["order_lines", "ordered_units"]
FEATURES = CAT + NUM
TARGET = "order_late_flag"


def encode_numpy(train, validation, test):
    """Fit category vocabulary and numeric scaling only on training rows."""
    all_matrices = []
    train_cat = pd.get_dummies(train[CAT], dtype=float)
    mean = train[NUM].mean()
    std = train[NUM].std(ddof=0).replace(0, 1)
    columns = ["intercept"] + train_cat.columns.tolist() + NUM
    for frame in (train, validation, test):
        dummy = pd.get_dummies(frame[CAT], dtype=float).reindex(
            columns=train_cat.columns, fill_value=0
        )
        scaled = (frame[NUM] - mean) / std
        x = np.column_stack([np.ones(len(frame)), dummy.to_numpy(), scaled.to_numpy()])
        all_matrices.append(x.astype(float))
    return all_matrices, columns


def sigmoid(z):
    return 1 / (1 + np.exp(-np.clip(z, -35, 35)))


def fit_logistic_numpy(x, y, steps=450, learning_rate=0.35, l2=0.001):
    """Educational, deterministic gradient-descent logistic regression."""
    weights = np.zeros(x.shape[1])
    for _ in range(steps):
        p = sigmoid(x @ weights)
        penalty = l2 * weights.copy()
        penalty[0] = 0  # Do not penalize the intercept.
        gradient = (x.T @ (p-y)) / len(y) + penalty
        weights -= learning_rate * gradient
    return weights


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=Path(__file__).resolve().parent.parent / "PowerBI_Data")
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).resolve().parent / "outputs" / "predictive")
    parser.add_argument("--numpy-only", action="store_true", help="Skip optional scikit-learn models.")
    args = parser.parse_args()
    output = args.output_dir
    output.mkdir(parents=True, exist_ok=True)
    data = load_data(args.data_dir)

    # 2015-16 training; Jan-Jun 2017 validation; Jul 2017-Jan 2018 untouched test.
    train = data.loc[data["order_date_key"] < "2017-01-01"].copy()
    validation = data.loc[(data["order_date_key"] >= "2017-01-01") & (data["order_date_key"] < "2017-07-01")].copy()
    test = data.loc[data["order_date_key"] >= "2017-07-01"].copy()
    assert [len(train), len(validation), len(test)] == [39950, 9876, 13071]
    assert train["order_date_key"].max() < validation["order_date_key"].min()
    assert validation["order_date_key"].max() < test["order_date_key"].min()
    splits = pd.DataFrame([
        {"split": name, "orders": len(frame), "late_orders": int(frame[TARGET].sum()),
         "start_date": frame["order_date_key"].min().date(), "end_date": frame["order_date_key"].max().date()}
        for name, frame in [("train", train), ("validation", validation), ("test", test)]
    ])
    splits.to_csv(output / "data_splits.csv", index=False)
    print("\nCHRONOLOGICAL DATA SPLITS\n", splits.to_string(index=False))
    print("\nPRE-SHIPMENT FEATURES:", ", ".join(FEATURES))

    y_train = train[TARGET].to_numpy(dtype=int)
    y_val = validation[TARGET].to_numpy(dtype=int)
    y_test = test[TARGET].to_numpy(dtype=int)
    prevalence = float(y_train.mean())
    mode_risk = train.groupby("shipping_mode")[TARGET].mean()
    # Store only validation scores until the winner is selected.
    validation_scores = {
        "constant_training_rate": np.full(len(validation), prevalence),
        "shipping_mode_baseline": validation["shipping_mode"].map(mode_risk).fillna(prevalence).to_numpy(),
    }
    test_predictors = {
        "constant_training_rate": lambda: np.full(len(test), prevalence),
        "shipping_mode_baseline": lambda: test["shipping_mode"].map(mode_risk).fillna(prevalence).to_numpy(),
    }
    (x_train, x_val, x_test), columns = encode_numpy(train, validation, test)
    weights = fit_logistic_numpy(x_train, y_train)
    validation_scores["numpy_logistic"] = sigmoid(x_val @ weights)
    test_predictors["numpy_logistic"] = lambda: sigmoid(x_test @ weights)
    pd.DataFrame({"feature": columns[1:], "coefficient": weights[1:]}).to_csv(
        output / "numpy_logistic_coefficients.csv", index=False
    )
    optional_status = "sklearn not requested"
    if not args.numpy_only:
        try:
            from sklearn.compose import ColumnTransformer
            from sklearn.preprocessing import OneHotEncoder, StandardScaler
            from sklearn.pipeline import Pipeline
            from sklearn.linear_model import LogisticRegression
            from sklearn.ensemble import RandomForestClassifier
        except ImportError:
            optional_status = "scikit-learn unavailable; NumPy logistic and baselines completed"
            print("\n", optional_status)
        else:
            def preprocessor():
                return ColumnTransformer([
                    ("cat", OneHotEncoder(handle_unknown="ignore"), CAT),
                    ("num", StandardScaler(), NUM)
                ])
            estimators = {
                "sklearn_logistic": LogisticRegression(max_iter=1000, random_state=42),
                "random_forest": RandomForestClassifier(
                    n_estimators=100, max_depth=8, min_samples_leaf=40,
                    random_state=42, n_jobs=2
                )
            }
            for name, estimator in estimators.items():
                pipeline = Pipeline([("preprocess", preprocessor()), ("model", estimator)])
                pipeline.fit(train[FEATURES], y_train)
                validation_scores[name] = pipeline.predict_proba(validation[FEATURES])[:, 1]
                test_predictors[name] = lambda model=pipeline: model.predict_proba(test[FEATURES])[:, 1]
            optional_status = "sklearn logistic and random forest completed"

    val_results = pd.DataFrame([
        {"model": name, "split": "validation", **metrics(y_val, p)}
        for name, p in validation_scores.items()
    ]).sort_values(["average_precision", "brier_score"], ascending=[False, True])
    winner = str(val_results.iloc[0]["model"])
    print("\nVALIDATION MODEL SELECTION (average precision, then Brier score)\n",
          val_results[["model","average_precision","brier_score","precision","recall","f1"]].round(4).to_string(index=False))
    # Only now calculate test scores; no test-based threshold or model tuning.
    test_scores = {name: predictor() for name, predictor in test_predictors.items()}
    test_results = pd.DataFrame([
        {"model": name, "split": "test", **metrics(y_test, p)}
        for name, p in test_scores.items()
    ])
    results = pd.concat([val_results, test_results], ignore_index=True)
    results["selected_on_validation"] = results["model"].eq(winner)
    results.to_csv(output / "model_metrics.csv", index=False)
    selected = test_results.loc[test_results["model"].eq(winner)].iloc[0]
    confusion = pd.DataFrame(
        [[int(selected["tn"]), int(selected["fp"])], [int(selected["fn"]), int(selected["tp"])]],
        index=["Actual on time", "Actual late"],
        columns=["Predicted on time", "Predicted late"],
    )
    confusion.to_csv(output / "selected_confusion_matrix.csv")
    print("\nHELD-OUT TEST METRICS\n",
          test_results[["model","accuracy","precision","recall","f1","average_precision","roc_auc","brier_score","top20_late_rate"]].round(4).to_string(index=False))
    print("\nSELECTED MODEL:", winner, "\n", confusion.to_string())
    risk = test.assign(predicted_risk=test_scores[winner]).groupby("shipping_mode").agg(
        orders=("order_id", "size"), observed_late_rate=(TARGET, "mean"),
        average_predicted_risk=("predicted_risk", "mean")
    ).reset_index()
    risk.to_csv(output / "test_risk_by_mode.csv", index=False)
    summary = {
        "selected_model": winner, "selection_metric": "validation average precision; lower Brier score breaks ties",
        "test_threshold": 0.5, "test_orders": len(test),
        "test_late_orders": int(y_test.sum()), "test_late_prevalence": float(y_test.mean()),
        "selected_test_metrics": {k: (int(v) if k in ["orders","tp","fp","tn","fn","top20_orders"] else float(v))
                                  for k,v in selected.items() if k not in ["model","split"]},
        "optional_models": optional_status,
        "features": FEATURES,
        "limitations": [
            "Historical shipment-eligible orders only; cancellation is not predicted.",
            "Shipping mode and ordered quantities are assumed available when an order is placed.",
            "The historical relationship with First Class is exceptionally strong and may not generalize.",
            "No actual customer receipt or fulfillment-completeness information; not genuine OTIF.",
            "Historical association, not causal inference or production deployment."
        ],
    }
    (output / "model_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("Matplotlib unavailable: CSV metrics created, chart skipped.")
    else:
        fig, ax = plt.subplots(figsize=(6.6, 5))
        matrix = confusion.to_numpy()
        ax.imshow(matrix, cmap="Blues")
        for i in range(2):
            for j in range(2):
                ax.text(j, i, f"{matrix[i,j]:,}", ha="center", va="center",
                        fontsize=14, color="white" if matrix[i,j] > matrix.max() * .6 else "#17324D")
        ax.set_xticks([0,1], ["On time", "Late"])
        ax.set_yticks([0,1], ["On time", "Late"])
        ax.set(xlabel="Predicted", ylabel="Actual", title=f"Late-order risk: held-out test\n{winner.replace('_',' ')} | {len(test):,} orders | threshold 0.50")
        fig.tight_layout()
        fig.savefig(output / "04_predictive_confusion_matrix.png", dpi=180, bbox_inches="tight")
        plt.close(fig)
    print("\nSaved aggregate outputs to:", output)


if __name__ == "__main__":
    main()
