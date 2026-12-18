"""Page 4: monthly booked order volume forecast, not fulfilled/SKU demand.

Run in Python_Analytics: python lesson12b_forecast.py
Reads SQLite in read-only mode; reconciles monthly counts and quantities with
fact_orders.csv. Trains on 2015–16, selects by Jan–Jun 2017 validation MAPE,
reports untouched Jul 2017–Jan 2018 holdout. One-step rolling actual updates.
Models: naïve, 3-month SMA, simple exponential smoothing (fixed alpha 0.30).
No optional packages or individual records exported.
"""
import argparse
import json
import sqlite3
from pathlib import Path
import pandas as pd

SQL = """
SELECT date(order_date_key, 'start of month') AS month_start,
       COUNT(*) AS actual_orders,
       SUM(ordered_units) AS ordered_units,
       1.0 * SUM(ordered_units) / COUNT(*) AS units_per_order,
       COUNT(DISTINCT order_date_key) AS observed_days
FROM fact_orders
GROUP BY date(order_date_key, 'start of month')
ORDER BY month_start
"""
MODELS = {
    "Naive": "naive_orders",
    "SMA (3 months)": "sma3_orders",
    "SES (alpha 0.30)": "ses_orders",
}


def main():
    here = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", type=Path, default=here.parent / "DataCo_Practice.sqlite")
    parser.add_argument("--orders-csv", type=Path, default=here.parent / "PowerBI_Data" / "fact_orders.csv")
    parser.add_argument("--out", type=Path, default=here / "outputs" / "forecast")
    args = parser.parse_args()
    if not args.db.is_file() or not args.orders_csv.is_file():
        raise FileNotFoundError("Set --db and --orders-csv to your existing project input paths.")
    uri = args.db.resolve().as_uri() + "?mode=ro"
    with sqlite3.connect(uri, uri=True) as conn:
        counts = conn.execute("SELECT COUNT(*), COUNT(DISTINCT order_id), SUM(ordered_units) FROM fact_orders").fetchone()
        assert counts == (65752, 65752, 384079), counts
        monthly = pd.read_sql_query(SQL, conn, parse_dates=["month_start"])
    monthly = monthly.sort_values("month_start").reset_index(drop=True)
    assert len(monthly) == 37 and monthly["actual_orders"].sum() == 65752
    assert (monthly["month_start"] == pd.date_range("2015-01-01", "2018-01-01", freq="MS")).all()
    assert (monthly["observed_days"] == monthly["month_start"].dt.days_in_month).all()
    assert monthly["actual_orders"].gt(0).all()
    # Independent reconciliation against exported order-level fact.
    csv = pd.read_csv(args.orders_csv, parse_dates=["order_date_key"])
    assert csv["order_id"].is_unique and len(csv) == 65752
    csv["month_start"] = csv["order_date_key"].dt.to_period("M").dt.to_timestamp()
    check = csv.groupby("month_start").agg(actual_orders=("order_id", "size"),
                                           ordered_units=("ordered_units", "sum")).reset_index()
    pd.testing.assert_frame_equal(monthly[["month_start","actual_orders","ordered_units"]], check,
                                  check_dtype=False)
    print("SQL/CSV monthly reconciliation PASSED: 37 months, 65,752 orders, 384,079 units")
    print("Units per order Sep 2017–Jan 2018 (data representativeness warning):")
    print(monthly.loc[monthly.month_start >= "2017-09-01", ["month_start","actual_orders","ordered_units","units_per_order"]].round({"units_per_order":2}).to_string(index=False))

    y = monthly["actual_orders"]
    # shift(1) means forecast for month t is built using observations up to t-1.
    monthly["naive_orders"] = y.shift(1)
    monthly["sma3_orders"] = y.shift(1).rolling(3, min_periods=3).mean()
    monthly["ses_orders"] = y.ewm(alpha=0.30, adjust=False).mean().shift(1)
    monthly["phase"] = "Training"
    monthly.loc[(monthly.month_start >= "2017-01-01") & (monthly.month_start < "2017-07-01"),"phase"] = "Validation"
    monthly.loc[monthly.month_start >= "2017-07-01","phase"] = "Holdout"
    assert monthly.phase.value_counts().to_dict() == {"Training":24,"Holdout":7,"Validation":6}
    evaluation = monthly.loc[monthly.phase.isin(["Validation","Holdout"]),
                             ["month_start","phase","actual_orders",*MODELS.values()]].melt(
        id_vars=["month_start","phase","actual_orders"], var_name="method", value_name="forecast_orders")
    evaluation["method"] = evaluation["method"].map({v:k for k,v in MODELS.items()})
    assert len(evaluation) == 39 and evaluation["forecast_orders"].notna().all()
    evaluation["signed_error"] = evaluation["forecast_orders"] - evaluation["actual_orders"]
    evaluation["absolute_error"] = evaluation["signed_error"].abs()
    # MAPE skips zero actual months; this particular dataset has no zero actuals.
    evaluation["abs_pct_error"] = evaluation["absolute_error"] / evaluation["actual_orders"].where(evaluation["actual_orders"] != 0)
    summary = evaluation.groupby(["phase","method"]).agg(
        months=("month_start","size"), actual_orders=("actual_orders","sum"),
        forecast_orders=("forecast_orders","sum"), mape=("abs_pct_error","mean"),
        mae=("absolute_error","mean"), signed_error=("signed_error","sum")
    ).reset_index()
    summary["bias_pct"] = summary["signed_error"] / summary["actual_orders"]
    selected = summary.loc[summary.phase.eq("Validation")].sort_values(["mape","method"]).iloc[0].method
    evaluation["selected_on_validation"] = evaluation.method.eq(selected).astype(int)
    summary["selected_on_validation"] = summary.method.eq(selected).astype(int)
    # A retrospective next-period projection: actual February 2018 is unavailable.
    next_month = monthly.month_start.max() + pd.offsets.MonthBegin(1)
    future = pd.DataFrame([{
        "month_start":next_month, "phase":"Future", "actual_orders":None, "ordered_units":None,
        "units_per_order":None, "observed_days":None, "naive_orders":float(y.iloc[-1]),
        "sma3_orders":float(y.tail(3).mean()),
        "ses_orders":float(y.ewm(alpha=0.30, adjust=False).mean().iloc[-1]),
    }])
    monthly = pd.concat([monthly,future],ignore_index=True)
    assert len(monthly)==38 and monthly.iloc[-1].month_start == pd.Timestamp("2018-02-01")
    # Preserve full precision in CSVs; use display formatting in Power BI.
    args.out.mkdir(parents=True,exist_ok=True)
    monthly.to_csv(args.out/"forecast_monthly.csv", index=False, date_format="%Y-%m-%d")
    evaluation.sort_values(["phase","method","month_start"]).to_csv(args.out/"forecast_evaluation.csv",index=False,date_format="%Y-%m-%d")
    summary.to_csv(args.out/"forecast_accuracy_reference.csv",index=False)
    (args.out/"forecast_method_selection.json").write_text(json.dumps({
        "target":"Monthly booked order count (all unique orders, including canceled)",
        "selection_policy":"lowest validation MAPE (Jan–Jun 2017); not retuned on holdout",
        "selected_method":selected, "holdout":"Jul 2017–Jan 2018",
        "next_month":"2018-02-01", "future_actual_available":False,
        "bias_definition":"sum(forecast - actual) / sum(actual)",
        "limitations":["37 observed months; seven holdout months only",
                       "Order volume is a proxy for booked demand, not SKU/fulfilled demand",
                       "Units per order changes sharply in Oct 2017; investigate provenance",
                       "One-step rolling forecasts use previous actuals, not future data",
                       "February 2018 projection is historical, not a 2026 forecast"]
    },indent=2),encoding="utf-8")
    display=summary.copy()
    display["mape"]=display.mape.map(lambda x:f"{x:.2%}")
    display["bias_pct"]=display.bias_pct.map(lambda x:f"{x:.2%}")
    display["mae"]=display.mae.round(2)
    print("\nAccuracy by phase and method:\n",display[["phase","method","months","mape","bias_pct","mae","selected_on_validation"]].to_string(index=False))
    print("\nSelected on validation:",selected)
    print("Next month (Feb 2018; no observed actual):",future[["naive_orders","sma3_orders","ses_orders"]].round(2).to_string(index=False))
    print("Output:",args.out)


if __name__ == "__main__":
    main()
