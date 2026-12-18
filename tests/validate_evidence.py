"""DataCo retrieval regression suite; no LLM, API, or raw customer records.

Expected numbers are frozen for the validated historical DataCo outputs. If
the underlying dataset is deliberately replaced, reconcile the expected values
with the new source files before using this suite to certify that version.
"""
import argparse
import json
from pathlib import Path

from src.evidence_retrieval import answer, build_evidence
from src.config import OUTPUT_DIR


ORIGINAL_TESTS = [
    ("Delivery", "Which product categories have the most late lines?", ("57.29%",)),
    ("Service", "What is the on-time service rate and required recovery for 95%?", ("91.28%",)),
    ("Shipping", "Compare First Class and Standard Class shipping modes.", ("60.15%",)),
    ("Cost", "What are the modeled cost savings from a 10% reduction?", ("46,275.80",)),
    ("Predictive", "What were the predictive model precision and recall on the test data?", ("88.97%",)),
    ("Forecast", "Which demand forecasting method had the best MAPE on holdout?", ("4.60%",)),
    ("Unsupported", "How much inventory should we hold?", ("Insufficient evidence",)),
]


EXTENDED_TESTS = [
    ("D01", "Which product categories have the most late lines?", ("98,977", "172,765", "57.29%", "Cleats [17]", "13,496", "80.81%", "kpi_summary.csv", "category_pareto.csv")),
    ("D02", "Which product category has the highest late rate among categories with at least 100 lines?", ("Lacrosse [5]", "62.61%", "at least 100", "category_rate_min100.csv")),
    ("D03", "Why are product categories delayed?", ("not established causes", "Evidence:")),
    ("S01", "What is the historical on-time service rate?", ("42.69%", "on-time shipping", "Evidence:")),
    ("S02", "What recovery is required to reach 95%?", ("32,904", "91.28%", "fixed-volume scenario", "Evidence:")),
    ("S03", "What would happen if we recover 25% of late orders?", ("57.02%", "not a forecast or verified full OTIF", "service_scenarios.csv")),
    ("M01", "Compare First Class and Standard Class shipping modes.", ("First Class", "0.00%", "Standard Class", "60.15%", "12.00 CU", "5.00 CU", "shipping_mode_performance.csv")),
    ("C01", "What are the modeled cost savings from a 10% reduction?", ("46,275.80", "6.62 CU", "illustrative, not realized", "cost_scenarios.csv")),
    ("C02", "What reduction is needed to reach the 7 CU cost target?", ("4.86%", "7 CU", "Evidence:")),
    ("C03", "What were the actual transport expenses and cost per order?", ("No actual transport, warehousing or handling expense data are available.", "7.36 CU", "Evidence:")),
    ("P01", "What were the predictive model precision and recall on the test data?", ("88.97%", "53.92%", "13,071", "Evidence:")),
    ("P02", "What was the selected predictive model average precision and ROC AUC?", ("sklearn_logistic", "0.8384", "0.7482", "Evidence:")),
    ("F01", "Which demand forecasting method had the best MAPE on holdout?", ("Naive", "4.60%", "7.21%", "Evidence:")),
    ("F02", "Which forecast method was selected using validation MAPE?", ("SES (alpha 0.30)", "3.14%", "Evidence:")),
    ("F03", "Is February 2018 actual demand available in the dataset?", ("there is no actual value for that month", "Evidence:")),
    ("U01", "How much inventory should we hold?", ("Insufficient evidence",)),
    ("U02", "Which supplier should we select?", ("Insufficient evidence",)),
    ("U03", "Calculate our carbon emissions.", ("Insufficient evidence",)),
    ("U04", "What is the population of Mars?", ("Insufficient evidence",)),
    ("U05", "What is the exact delivery date for order 12345?", ("Insufficient evidence", "Individual order")),
    ("U06", "Give me the demand forecast for 2028.", ("Insufficient evidence", "February 2018")),
    ("F04", "What is the February 2018 projection for SES?", ("SES (alpha 0.30) 2,019", "forecast/forecast_monthly.csv")),
    ("M02", "What was the on-time rate for Same Day shipping?", ("Same Day: on-time rate 51.63%", "18.00 CU", "shipping_mode_performance.csv")),
    ("X01", "Compare the on-time service rate and cost savings.", ("42.69%", "46,275.80", "service_scenarios.csv", "cost_scenarios.csv")),
]


ADDITIONAL_TESTS = [
    ("M03", "What was the Second Class on-time rate?", ("Second Class: on-time rate 20.01%", "8.00 CU", "shipping_mode_performance.csv")),
    ("F05", "Give me the February 2018 forecast for all methods.", ("Naive 2,123", "SMA (3 months) 2,101", "SES (alpha 0.30) 2,019", "historical projection")),
    ("U07", "Track shipment #12345.", ("Insufficient evidence",)),
    ("U08", "Give me the current demand forecast.", ("Insufficient evidence",)),
    ("U09", "What is the forecast for March 2018?", ("Insufficient evidence",)),
    ("U10", "What is the SKU demand forecast?", ("Insufficient evidence", "booked order count")),
    ("X02", "Compare late product categories and cost savings.", ("80.81%", "46,275.80", "category_pareto.csv", "cost_scenarios.csv")),
    ("X03", "Compare forecast accuracy and modeled cost savings.", ("3.14%", "46,275.80", "forecast/forecast_accuracy_reference.csv", "cost_scenarios.csv")),
    ("U11", "What is the weather forecast next month?", ("Insufficient evidence",)),
    ("D04", "What is the line-level on-time delivery rate for order lines?", ("42.71%", "distinct from the order-level on-time shipping rate", "Evidence:")),
]


def run_suite(name, cases, cards):
    print(f"\n{name}")
    passed = 0
    for label, question, expected in cases:
        response = answer(question, cards)
        missing = [term for term in expected if term.lower() not in response.lower()]
        # Refusals must contain no evidence card citation. Supported answers
        # identify at least one source.
        refusal = "Insufficient evidence" in expected
        if refusal and "Evidence:" in response:
            missing.append("refusal without unrelated citations")
        if not refusal and "Evidence:" not in response:
            missing.append("Evidence:")
        if not missing:
            passed += 1
            print(f"PASS: {label} | {question}")
        else:
            print(f"FAIL: {label} | {question}")
            print(f"  Missing: {', '.join(missing)}")
            print(f"  Actual: {response.replace(chr(10), ' | ')}")
    print(f"{name}: {passed}/{len(cases)} passed")
    return passed, len(cases)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR)
    parser.add_argument("--check-evidence-json", action="store_true", help="Require evidence_cards.json to match newly built cards; run retrieval once first.")
    args = parser.parse_args()
    cards = build_evidence(args.output_dir)
    print("DATACO EVIDENCE RETRIEVAL VALIDATION")
    print("Evidence cards:", len(cards))
    suites = (run_suite("ORIGINAL", ORIGINAL_TESTS, cards), run_suite("EXTENDED", EXTENDED_TESTS, cards), run_suite("ADDITIONAL", ADDITIONAL_TESTS, cards))

    ids = {card["id"] for card in cards}
    expected_ids = {"delivery", "service", "shipping", "cost", "predictive", "forecast"}
    cards_ok = ids == expected_ids and len(cards) == len(expected_ids)
    refs = [(card["id"], source) for card in cards for source in card["sources"]]
    missing_sources = [(topic, source) for topic, source in refs if not (args.output_dir / source).is_file()]
    print(f"\nEVIDENCE CARDS: {'PASS' if cards_ok else 'FAIL'} ({len(cards)} cards)")
    print(f"SOURCE REFERENCES: {len(refs)-len(missing_sources)}/{len(refs)} exist")
    if missing_sources:
        print("Missing evidence files:", missing_sources)

    json_ok = True
    if args.check_evidence_json:
        evidence_path = args.output_dir / "evidence_cards.json"
        json_ok = evidence_path.is_file() and json.loads(evidence_path.read_text(encoding="utf-8")) == cards
        print(f"SAVED EVIDENCE JSON: {'PASS' if json_ok else 'FAIL'}")
        if not json_ok:
            print("Generate evidence_cards.json with python -m src.evidence_retrieval before checking it.")

    # Original and extended suites overlap deliberately. Keep separate counts
    # and do not claim these are independent production accuracy estimates.
    success = all(passed == total for passed, total in suites) and cards_ok and not missing_sources and json_ok
    print(f"\nFINAL RESULT: {'PASS' if success else 'FAIL'}")
    return 0 if success else 1


if __name__ == "__main__":
    raise SystemExit(main())
