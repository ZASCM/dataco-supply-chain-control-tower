"""Local evidence retrieval prototype (no LLM/API or raw customer records).

Run after the KPI, predictive-risk and forecast modules. This is the retrieval component of
a RAG architecture, NOT a complete generative RAG system.
"""
import argparse
import json
import math
import re
from pathlib import Path
from .config import OUTPUT_DIR
import pandas as pd


def build_evidence(output):
    kpi_file = output / "kpi_summary.csv"
    pareto_file = output / "category_pareto.csv"
    rate_file = output / "category_rate_min100.csv"
    service_file = output / "service_scenarios.csv"
    cost_file = output / "cost_scenarios.csv"
    mode_file = output / "shipping_mode_performance.csv"
    required = [kpi_file, pareto_file, rate_file, service_file, cost_file, mode_file]
    missing = [str(p) for p in required if not p.exists()]
    if missing:
        raise FileNotFoundError("Run src.reconcile_kpis first. Missing: " + ", ".join(missing))

    k = pd.read_csv(kpi_file).set_index("KPI")["Value"]
    pareto = pd.read_csv(pareto_file)
    category_rate = pd.read_csv(rate_file).sort_values("late_rate", ascending=False)
    service = pd.read_csv(service_file)
    cost = pd.read_csv(cost_file)
    mode = pd.read_csv(mode_file)
    count = int((pareto["cumulative_share"] < .80).sum() + 1)
    top = pareto.iloc[0]
    rate_top = category_rate.iloc[0]
    chosen_service = service.loc[service["recovery_percentage"].eq(25)].iloc[0]
    chosen_cost = cost.loc[cost["reduction_percentage"].eq(10)].iloc[0]
    required_recovery = max(0, math.ceil(.95 * k["Eligible Orders"]) - k["On-Time Orders"])
    min_recovery = required_recovery / k["Late Orders"]
    min_cost = max(0, 1 - 7 / k["Estimated Cost per Order"])
    # Include every shipping mode in the evidence instead of a fixed two-mode
    # comparison. Costs are modeled, not actual carrier invoices.
    shipping_comparison = " ".join(
        f"{row.shipping_mode}: on-time rate {row.on_time_rate:.2%}, "
        f"modeled cost per order {row.cost_per_order:.2f} CU."
        for row in mode.itertuples(index=False)
    )
    cards = [
        {
            "id": "delivery",
            "tags": "delivery product categories category late lateness cleats lacrosse pareto volume rate delay most delayed why",
            "answer": (
                f"Historically {k['Late Order Lines']:,.0f} of {k['Eligible Order Lines']:,.0f} eligible order lines "
                f"were late ({k['Late Delivery Rate']:.2%}). {top['category_label']} led late volume "
                f"({top['late_lines']:,.0f} lines). The top {count} categories accounted for "
                f"{pareto.iloc[count-1]['cumulative_share']:.2%} of late lines. "
                f"Among categories with at least 100 eligible lines, {rate_top['category_label']} "
                f"had the highest late rate ({rate_top['late_rate']:.2%}). "
                f"The line-level on-time delivery rate was {k['On-Time Delivery Rate']:.2%}; "
                "it is distinct from the order-level on-time shipping rate. "
                "These are associations and prioritization signals, not established causes."
            ),
            "sources": ["kpi_summary.csv", "category_pareto.csv", "category_rate_min100.csv"]
        },
        {
            "id": "service",
            "tags": "otif service punctuality target optimize on time order recovery 95 25 shipping recover improvement",
            "answer": (
                f"The historical order-level on-time shipping rate was {k['Order-Level On-Time Rate']:.2%}, "
                f"against an illustrative 95% target. Recovering {int(chosen_service['recovery_percentage'])}% "
                f"of late orders projects {chosen_service['projected_on_time_rate']:.2%} on-time performance. "
                f"Reaching 95% requires at least {required_recovery:,.0f} recovered late orders ({min_recovery:.2%}). "
                "This is a fixed-volume scenario, not a forecast or verified full OTIF."
            ),
            "sources": ["kpi_summary.csv", "service_scenarios.csv"]
        },
        {
            "id": "shipping",
            "tags": "first class second class standard same day shipping mode service carrier reliability tradeoff",
            "answer": (
                shipping_comparison + " "
                "Investigate the feasibility of promised shipping lead times; these comparisons do not prove causation "
                "or the financial impact of changing modes."
            ),
            "sources": ["shipping_mode_performance.csv"]
        },
        {
            "id": "cost",
            "tags": "cost deliver serve shipping savings saving financial money logistics reduction target 7 10 margin profitability profit",
            "answer": (
                f"Modeled shipping cost was {k['Estimated Shipping Cost']:,.2f} CU, "
                f"or {k['Estimated Cost per Order']:.2f} CU per eligible order. "
                f"A 10% reduction yields modeled savings of {chosen_cost['potential_savings']:,.2f} CU "
                f"and projected cost of {chosen_cost['projected_cost_per_order']:.2f} CU per order. "
                f"The minimum modeled reduction for the 7 CU target is {min_cost:.2%}. "
                f"Reported profit margin was {k['Reported Profit Margin']:.2%}. "
                "No actual transport, warehousing or handling expense data are available. Savings are illustrative, not realized."
            ),
            "sources": ["kpi_summary.csv", "cost_scenarios.csv"]
        }
    ]
    summary_path = output / "predictive" / "model_summary.json"
    if summary_path.exists():
        s = json.loads(summary_path.read_text(encoding="utf-8"))
        m = s["selected_test_metrics"]
        cards.append({
            "id": "predictive",
            "tags": "predict model machine learning risk accuracy precision recall average precision confusion test validation logistic random forest score",
            "answer": (
                f"The model selected on validation was {s['selected_model']}. On {s['test_orders']:,} "
                f"held-out historical orders, accuracy was {m['accuracy']:.2%}, precision {m['precision']:.2%}, "
                f"recall {m['recall']:.2%}, average precision {m['average_precision']:.4f}, and ROC AUC "
                f"{m['roc_auc']:.4f}. The experiment is retrospective and only uses shipment-eligible orders. "
                "It is not a deployed forecasting or fulfillment system."
            ),
            "sources": ["predictive/model_summary.json", "predictive/model_metrics.csv"]
        })
    forecast_path = output / "forecast" / "forecast_accuracy_reference.csv"
    selection_path = output / "forecast" / "forecast_method_selection.json"
    timeline_path = output / "forecast" / "forecast_monthly.csv"
    if all(p.exists() for p in (forecast_path, selection_path, timeline_path)):
        accuracy = pd.read_csv(forecast_path)
        selection = json.loads(selection_path.read_text(encoding="utf-8"))
        selected = selection["selected_method"]
        val = accuracy.loc[(accuracy.phase == "Validation") & (accuracy.method == selected)].iloc[0]
        hold = accuracy.loc[(accuracy.phase == "Holdout") & (accuracy.method == selected)].iloc[0]
        best = accuracy.loc[accuracy.phase == "Holdout"].sort_values("mape").iloc[0]
        # Use the same historical February projection as Power BI; never treat
        # these values as actual orders or as a forecast made today.
        timeline = pd.read_csv(timeline_path)
        future = timeline.loc[
            timeline["phase"].eq("Future")
            & timeline["month_start"].eq(selection["next_month"])
        ]
        if len(future) != 1:
            raise ValueError("Expected exactly one next-month projection row.")
        projection = future.iloc[0]
        if projection[["naive_orders", "sma3_orders", "ses_orders"]].isna().any():
            raise ValueError("Forecast projection is missing a method value.")
        cards.append({
            "id": "forecast",
            "tags": "forecast forecasting demand mape bias moving average smoothing naive ses sma booked volume planning forecast accuracy",
            "answer": (
                f"The target is monthly booked order count, not fulfilled units or SKU demand. "
                f"{selected} was selected using validation MAPE ({val.mape:.2%}). On the seven-month holdout, "
                f"its MAPE was {hold.mape:.2%}, and forecast bias was {hold.bias_pct:+.2%} (negative means underforecasting). "
                f"{best.method} was the strongest holdout benchmark (MAPE {best.mape:.2%}). "
                f"February 2018 projected booked orders (rounded): "
                f"Naive {projection['naive_orders']:,.0f}; SMA (3 months) {projection['sma3_orders']:,.0f}; "
                f"SES (alpha 0.30) {projection['ses_orders']:,.0f}. "
                "Do not retune on holdout. February 2018 is a historical projection, not a current forecast; "
                "there is no actual value for that month in the dataset."
            ),
            "sources": ["forecast/forecast_accuracy_reference.csv", "forecast/forecast_method_selection.json", "forecast/forecast_monthly.csv"]
        })
    return cards


def words(text):
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def answer(question, cards):
    """Route questions to aggregate evidence using explicit topic rules.

    Unlike a highest-token-overlap match, a recognized shipping mode takes
    precedence over generic service terms, and independent topics may retrieve
    multiple cards. This remains deterministic, not a generative language model.
    """
    normalized = " ".join(re.findall(r"[a-z0-9]+", question.lower()))
    q = set(normalized.split())
    available = {card["id"]: card for card in cards}
    insufficient = "Insufficient evidence in the current DataCo project for that question."

    def phrase(value):
        return f" {value} " in f" {normalized} "

    def render(ids):
        supported = [available[topic] for topic in ids if topic in available]
        if not supported:
            return insufficient
        return "\n\n".join(
            f"{card['answer']}\nEvidence: " + "; ".join(card["sources"])
            for card in supported
        )

    # Reject individual-record requests and known unsupported operational data.
    # Only aggregate outputs are exposed by this prototype.
    if re.search(r"\b(?:order|customer|shipment|tracking)\s*(?:(?:id|number|no)\s*)?#?\s*\d+\b", question.lower()) or q & {"tracking", "track", "trackingnumber"}:
        return insufficient + " Individual order or customer tracking is not available in the aggregate evidence."

    cost_intent = bool(q & {"cost", "costs", "savings", "saving", "expenses", "expense", "profit", "profitability", "margin"})
    actual_expense = bool(q & {"actual", "real", "realized", "invoiced"}) and cost_intent and bool(q & {"transport", "shipping", "transportation", "warehousing", "handling", "logistics", "carrier", "freight", "expenses", "expense"})
    if actual_expense:
        return render(["cost"])

    unsupported = {"inventory", "inventories", "stockout", "stockouts", "emissions", "carbon", "warehouse", "warehouses", "warehousing", "supplier", "suppliers", "fuel", "weather"}
    if q & unsupported:
        return insufficient

    forecast_intent = bool(q & {"forecast", "forecasts", "forecasting", "mape", "mae", "ses", "sma", "naive", "demand", "projection", "projections"}) or phrase("moving average") or phrase("exponential smoothing") or phrase("forecast bias")
    if forecast_intent:
        years = [int(y) for y in re.findall(r"\b(?:19|20)\d{2}\b", normalized)]
        beyond_february_2018 = re.search(r"\b(?:march|april|may|june|july|august|september|october|november|december|mar|apr|jun|jul|aug|sep|oct|nov|dec)\s+2018\b", normalized)
        current_request = bool(q & {"current", "latest", "today", "live", "upcoming"}) or any(phrase(term) for term in ("next year", "next month", "real time", "as of now"))
        # "next month" can refer to the documented historical February 2018
        # projection if that reference is explicit; otherwise avoid guessing.
        if any(year < 2015 or year > 2018 for year in years) or beyond_february_2018 or (current_request and not phrase("february 2018")):
            return insufficient + " The historical dataset ends in January 2018; the only next-month projection is February 2018, with no observed actual."
        if phrase("sku demand") or phrase("fulfilled demand") or phrase("fulfilled units"):
            return insufficient + " The forecast target is monthly booked order count, not SKU-level or fulfilled demand."

    mode_intent = any(phrase(term) for term in ("first class", "second class", "standard class", "same day", "shipping mode", "shipping modes")) or bool(q & {"carrier", "carriers"})
    service_intent = bool(q & {"otif", "service", "punctuality", "recovery", "recover", "recovered"}) or phrase("on time")
    delivery_specific = bool(q & {"category", "categories", "pareto", "cleats", "lacrosse", "lateness"}) or phrase("late lines") or phrase("order lines") or phrase("late volume")
    delivery_intent = delivery_specific or bool(q & {"delivery", "delay", "delays", "delayed", "late"})
    predictive_intent = bool(q & {"predictive", "predict", "prediction", "precision", "recall", "logistic", "classifier", "auc", "roc"}) or phrase("machine learning") or phrase("random forest") or phrase("confusion matrix") or (phrase("model accuracy") and not forecast_intent)

    # Explicit shipping-mode questions are answered by the mode-level table;
    # incidental words like "on-time rate" or "cost per order" do not force
    # unrelated overall service/cost evidence.
    if mode_intent:
        topics = ["shipping"]
        if service_intent and any(phrase(term) for term in ("overall service", "overall on time", "95 target", "required recovery")):
            topics.append("service")
        if cost_intent and (q & {"savings", "reduction", "margin", "profit"}):
            topics.append("cost")
        return render(topics)

    topics = []
    if delivery_specific and not forecast_intent:
        topics.append("delivery")
    if service_intent and not (delivery_specific and phrase("order lines")) and not forecast_intent:
        topics.append("service")
    if cost_intent:
        topics.append("cost")
    if predictive_intent:
        topics.append("predictive")
    if forecast_intent:
        topics.append("forecast")
    if not topics and delivery_intent:
        topics.append("delivery")
    if not topics:
        return insufficient
    return render(topics)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR)
    parser.add_argument("--question", help="Ask one question and exit; otherwise use interactive mode.")
    args = parser.parse_args()
    cards = build_evidence(args.output_dir)
    (args.output_dir / "evidence_cards.json").write_text(json.dumps(cards, indent=2), encoding="utf-8")
    print("DataCo evidence retrieval | deterministic answers; no LLM or external API.")
    if args.question:
        print(answer(args.question, cards))
    else:
        print("Type a question, or exit to finish.")
        while True:
            question = input("\nQuestion: ").strip()
            if question.lower() in {"exit", "quit"}:
                break
            print(answer(question, cards))


if __name__ == "__main__":
    main()
