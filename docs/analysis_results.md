# DataCo | Detailed analytical findings

**Independent supply chain analytics portfolio project by Zouhair AKOURKS**

MSc Supply Chain & Operations Management, emlyon business school

An end-to-end historical analysis of delivery reliability, shipping service, logistics cost scenarios and booked-order forecasting. SQL and Python reconcile the underlying measures, Power BI and Tableau make the results accessible to operational decision-makers, and a local evidence-retrieval prototype provides source-linked answers.

[Interactive Tableau dashboard](https://public.tableau.com/app/profile/zouhair.akourks/viz/DataCoSupplyChainAnalytics-ZouhairAKOURKS/ProductDeliveryRiskOperationalPriorities) | [Power BI report (PDF, 4 pages)](../docs/PowerBI_Supply_Chain_Control_Tower.pdf) | [Tableau dashboard (PDF)](../docs/Tableau_Risk_Dashboard.pdf) | [Retrieval validation](../docs/rag_validation.txt)

![Tableau product category risk dashboard](../screenshots/05_tableau_risk_dashboard.png)

## Business questions and findings

| Business question | Historical finding | Operational implication |
|---|---|---|
| Which product categories contribute most to late orders? | Eight categories account for 80.81% of late order lines; Cleats leads with 13,496. | Prioritize high-volume categories and investigate the reasons for delays. |
| Is the service level meeting its target? | Order-level on-time shipping is 42.69% against an illustrative 95% target. | Investigate service commitments and shipment execution before selecting recovery actions. |
| What is the modeled logistics cost exposure? | 462,758 currency units (CU), or 7.36 CU per eligible order. | Test cost-reduction scenarios while protecting service. |
| How reliable is the order-volume forecast? | The naive baseline achieves 4.60% MAPE on holdout, compared with 7.21% for validation-selected SES. | Keep the simple benchmark and investigate the change in volume and order composition in October 2017. |

## Analytical workflow

```text
DataCo historical source dataset (local only)
        |
SQLite: audited clean_orders table, dimensional model, order-level views
        |
Seven fact/dimension CSV exports (local only)
        +-- Power BI + DAX: four-page report and scenario simulators
        +-- Tableau: category delivery-risk dashboard
        +-- Python / pandas: reconciliation and aggregate analysis
        +-- NumPy / scikit-learn: chronological shipment-risk experiment
        +-- Python: booked-order forecasting and out-of-sample evaluation
        +-- Local evidence retrieval: source-linked answers from aggregate results
```

The [SQL modelling views](../sql/analytics_views.sql) are extracted from the actual SQLite schema and operate on the existing typed and cleaned `clean_orders` table. Two facts represent different grains: one row per order line and one row per order. Five dimensions cover product, date, shipping mode, geography and customer segment. Shipment-canceled records are excluded from service-rate denominators. Modeled shipping costs are allocated once per eligible order, not once per order line.

## Power BI report

Four report pages cover the business questions, with filters, operational insights and scenario comparisons. The previews below are static exports; the report's interactive Power BI model is not redistributed.

<details>
<summary><strong>Page 1 — Delivery performance and operational diagnostics</strong></summary>

![Delivery performance and operational diagnostics](../screenshots/01_delivery_performance.jpg)

</details>

<details>
<summary><strong>Page 2 — Service-level optimization (OTIF proxy)</strong></summary>

![Service-level optimization](../screenshots/02_service_level_optimization.jpg)

</details>

<details>
<summary><strong>Page 3 — Cost-to-serve and profitability analysis</strong></summary>

![Cost-to-serve and profitability analysis](../screenshots/03_cost_to_serve.jpg)

</details>

<details>
<summary><strong>Page 4 — Demand planning and forecast accuracy</strong></summary>

![Demand planning and forecast accuracy](../screenshots/04_demand_forecasting.jpg)

</details>

The [four-page PDF](../docs/PowerBI_Supply_Chain_Control_Tower.pdf) provides a complete static report. Page 4's exported view shows the SES validation selection; its management recommendations also report the separate holdout results.

## Tableau dashboard

The [interactive published dashboard](https://public.tableau.com/app/profile/zouhair.akourks/viz/DataCoSupplyChainAnalytics-ZouhairAKOURKS/ProductDeliveryRiskOperationalPriorities) combines four KPIs, the ten highest late-volume product categories, and a product-category volume-versus-rate risk matrix. The matrix uses a minimum of 100 eligible lines per category, a 10,000-line high-volume threshold and the overall 57.29% weighted late-rate benchmark. The dashboard PDF contains the complete dashboard on one page, including its legends and key finding.

## Verified historical KPIs

| Metric | Value |
|---|---:|
| Total order lines | 180,519 |
| Unique orders | 65,752 |
| Eligible order lines | 172,765 |
| Late order lines | 98,977 (57.29%) |
| Eligible orders | 62,897 |
| Order-level on-time shipping | 42.69% |
| Top eight categories' share of late order lines | 80.81% |
| Modeled shipping costs | 462,758 CU |
| Modeled cost per eligible order | 7.36 CU |
| Reported profit margin | 12.03% |

Source: [KPI reconciliation](../outputs/kpi_summary.csv), [category Pareto](../outputs/category_pareto.csv), [eligible category late rates](../outputs/category_rate_min100.csv). Lacrosse records the highest late rate among categories with at least 100 eligible lines (62.61%). First Class shows particularly weak historical shipping punctuality. The results identify priorities for investigation; they do not establish causes.

## Scenario simulations

| Scenario | Modeled outcome |
|---|---|
| Recover 25% of late orders | 57.02% projected on-time shipping |
| Reach illustrative 95% service target | 32,904 recovered late orders (91.28% recovery) |
| Reduce illustrative shipping costs by 10% | 46,275.80 CU modeled savings; 6.62 CU projected cost/order |
| Reach illustrative 7 CU cost/order target | Approximately 4.86% modeled reduction required |

CU means currency units; no specific currency is asserted. These calculations use fixed historical volumes and assumed rates. They are scenarios, not realized savings or forecasts.

[Service scenarios](../outputs/service_scenarios.csv) · [Cost scenarios](../outputs/cost_scenarios.csv)

## Predictive shipment-risk experiment

Target: late shipment at order level among shipment-eligible historical orders. Only features assumed available at order placement are used: shipping mode, market, customer segment, month, weekday, order lines and ordered units. Post-outcome fields are excluded.

The chronological split is 2015–2016 for training, January–June 2017 for validation, and July 2017–January 2018 for the held-out test. Model selection uses validation average precision (AP), with lower Brier score as a tie-breaker; the classification threshold is 0.50.

| Model | Test accuracy | Precision | Recall | AP | ROC AUC |
|---|---:|---:|---:|---:|---:|
| Constant training rate | 57.56% | 57.56% | 100.00% | 0.5756 | 0.5000 |
| Shipping-mode baseline | 69.63% | 88.97% | 53.92% | 0.7878 | 0.7460 |
| NumPy logistic | 70.08% | 84.19% | 59.12% | 0.8379 | 0.7474 |
| **scikit-learn logistic (selected)** | **69.63%** | **88.97%** | **53.92%** | **0.8384** | **0.7482** |
| Random forest | 69.48% | 86.95% | 55.28% | 0.8378 | 0.7457 |

The final run selected scikit-learn logistic regression on validation (AP 0.82943). The 13,071-order holdout includes 7,524 late orders. The selected model correctly identifies 4,057 late orders and misses 3,467 at the fixed threshold. Compared with the shipping-mode baseline, it improves average precision but yields the same binary classification metrics and nearly the same ROC AUC. The simple baseline remains operationally competitive; threshold selection and further validation would be necessary before any deployment.

[Full model metrics](../outputs/predictive/model_metrics.csv) · [Selected model evaluation](../outputs/predictive/model_summary.json) · [Chronological split](../outputs/predictive/data_splits.csv)

## Monthly booked-order forecasting

The target is the count of unique booked orders per month, including canceled orders, used as an order-volume planning proxy. Data covers January 2015–January 2018 (37 observations). A sharp change in units per order in October 2017 requires investigation before forecasting product unit demand.

One-step forecasts use earlier actuals only. Validation is January–June 2017; an untouched chronological holdout is July 2017–January 2018.

| Method | Validation MAPE | Holdout MAPE | Holdout bias |
|---|---:|---:|---:|
| Naive (previous month) | 4.60% | 4.60% | -3.27% |
| SMA (3 months) | 3.69% | 5.76% | -5.80% |
| SES (alpha 0.30) | 3.14% | 7.21% | -7.24% |

SES is the validation-selected model; naive performs best on holdout. Negative bias indicates underforecasting, calculated as sum(forecast minus actual) / sum(actual). Projected February 2018 booked orders (rounded): naive 2,123; SMA 2,101; SES 2,019. This is a historical future-month demonstration, not a live forecast; February actuals are unavailable and the holdout contains only seven months.

[Forecast metrics](../outputs/forecast/forecast_accuracy_reference.csv) · [Method selection](../outputs/forecast/forecast_method_selection.json) · [Monthly forecast series](../outputs/forecast/forecast_monthly.csv) · [SQL monthly order volume](../sql/monthly_order_volume.sql)

## Local evidence retrieval prototype

The Python assistant retrieves structured evidence from aggregate CSV/JSON outputs and lists the underlying source files in its answers. Unsupported questions are explicitly refused. This is a deterministic retrieval component inspired by RAG (retrieval-augmented generation), not an LLM-powered or vector-database RAG application.

The final regression test suite passed **41/41 checks** (7 original, 24 extended and 10 additional; some question intents overlap). All six evidence cards, 13 source references and the saved evidence JSON passed validation.

```powershell
python -m src.evidence_retrieval --question "What is the forecast MAPE and bias?"
python -m src.evidence_retrieval --question "What is the cost reduction and savings?"
python -m tests.validate_evidence --check-evidence-json
```

[Validation transcript](../docs/rag_validation.txt) · [Evidence cards](../outputs/evidence_cards.json)

## Reproduce the analysis

The reference environment is Python 3.14.3. Exact installed package versions are recorded in [requirements.txt](../requirements.txt).

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

The included aggregate outputs allow the retrieval demo to run and the saved model evaluation to be inspected without the raw dataset. To reproduce the upstream analyses, obtain the source data independently, recreate the typed, eligibility-aware `clean_orders` table, execute [the supplied analytical views](../sql/analytics_views.sql) and export the seven CSVs locally:

```text
fact_order_lines.csv, fact_orders.csv, dim_product.csv, dim_geography.csv,
dim_date.csv, dim_shipping_mode.csv, dim_customer_segment.csv
```

From the repository directory, replace the local input paths:

```powershell
python -m src.reconcile_kpis --data-dir "PATH_TO_YOUR_SQL_EXPORTS"
python -m src.predict_shipment_risk --data-dir "PATH_TO_YOUR_SQL_EXPORTS"
python -m src.forecast_booked_orders --db "PATH_TO_YOUR_SQLITE_DATABASE" --orders-csv "PATH_TO_YOUR_SQL_EXPORTS/fact_orders.csv"
python -m src.evidence_retrieval --question "Which product categories have the most late lines?"
python -m tests.validate_evidence --check-evidence-json
```

The retrieval script refreshes the evidence JSON when a question is asked. The predictive script also accepts `--numpy-only` for an alternative run without scikit-learn; that option may change the selected model and reference results. The reconciliation scripts check snapshot-specific row counts, primary keys, key relationships and fact-level consistency.

The original raw-to-clean transformation script is not included; the published SQL reconstructs the analytical views from a compatible cleaned table. As a result, reproducibility starts at the cleaned data/export layer, not with a one-command raw-to-final pipeline.

## Limitations and responsible interpretation

- Historical shipment punctuality is an **OTIF proxy** only; complete fulfillment and actual customer receipt timestamps are absent.
- Historical associations do not demonstrate causality; the unusual First Class pattern may not generalize.
- Shipping costs use illustrative per-order rates (Standard Class 5 CU, Second Class 8 CU, First Class 12 CU, Same Day 18 CU). Actual transport, warehouse and handling expenses are unavailable. This is not a full cost-to-serve accounting model.
- The model is a retrospective educational risk experiment, not a production deployment. Shipment eligibility is used for sample selection.
- The source dataset, cleaned records, database and Power BI model are deliberately not distributed. Only aggregate outputs, visuals, SQL definitions and analysis code are included.

## Data source and acknowledgement

Constante, Fabian; Silva, Fernando; Pereira, António (2019), *DataCo SMART SUPPLY CHAIN FOR BIG DATA ANALYSIS*, Mendeley Data, V5, [doi:10.17632/8gx2fvg2k6.5](https://data.mendeley.com/datasets/8gx2fvg2k6/5). The source is published under CC BY 4.0. The project's local copy matches the expected project counts; its original download version was not independently fingerprinted. No raw records are redistributed.

This is an independently pursued learning project built with step-by-step AI-assisted guidance and review. It does not represent live performance or savings achieved by a company.
