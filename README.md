# DataCo Supply Chain Control Tower

**Historical delivery, service, logistics cost and demand analytics for supply chain decision-makers.**

Independent portfolio project by **Zouhair AKOURKS**, MSc Supply Chain & Operations Management, emlyon business school.

[Interactive Tableau dashboard](https://public.tableau.com/app/profile/zouhair.akourks/viz/DataCoSupplyChainAnalytics-ZouhairAKOURKS/ProductDeliveryRiskOperationalPriorities) | [Power BI report (4 pages)](docs/PowerBI_Supply_Chain_Control_Tower.pdf) | [Detailed methodology and results](docs/analysis_results.md) | [Validation](docs/rag_validation.txt)

![Product category delivery risk and operational priorities](screenshots/05_tableau_risk_dashboard.png)

## Business context

Delivery reliability, cost-to-serve and demand planning compete for operational attention. This independent historical analysis investigates where late shipments are concentrated, what recovery and cost scenarios imply, and how simple forecasting and risk models can inform priorities. It is an educational case, not a company deployment.

## What I did

| Component | Method and deliverable |
|---|---|
| SQL / SQLite | Audited the source snapshot; created two fact grains and five dimension views; reconciled independent counts and eligibility rules. [SQL views](sql/analytics_views.sql) |
| Power BI / DAX | Four analytical pages with delivery diagnostics, service scenarios, modeled shipping cost, and monthly booked-order forecasting. [Report](docs/PowerBI_Supply_Chain_Control_Tower.pdf) |
| Tableau | Interactive category-risk matrix, late-volume ranking and four KPI cards. [Dashboard PDF](docs/Tableau_Risk_Dashboard.pdf) |
| Python / pandas | Independently reconciled eligible order lines, unique orders and historical KPIs; generated aggregate CSV outputs. |
| NumPy / scikit-learn | Compared five shipment-risk models and baselines with chronological train, validation and test periods. |
| Forecasting | Compared naive, 3-month moving average and simple exponential smoothing using one-step historical forecasts; assessed MAPE, MAE and signed bias. |
| Evidence retrieval | Built a deterministic, source-linked question-answering component, inspired by retrieval-augmented generation (RAG). It is not a generative AI application. |

Source: Fabian Constante, Fernando Silva and António Pereira (2019), [DataCo SMART SUPPLY CHAIN FOR BIG DATA ANALYSIS, Mendeley Data, V5](https://data.mendeley.com/datasets/8gx2fvg2k6/5), DOI 10.17632/8gx2fvg2k6.5 (CC BY 4.0). The local copy was reconciled against project counts, but its original download version was not independently fingerprinted. Raw records and the Power BI model are not redistributed.

## Key results

| Measure | Verified result | Interpretation |
|---|---:|---|
| Historical scope | 180,519 order lines; 65,752 orders | Line-level and order-level indicators are measured separately. |
| Eligible late order lines | 98,977 / 172,765 (57.29%) | Delivery reliability is a priority in this dataset. |
| Late-volume concentration | 80.81% from eight categories | Focus investigations on high-volume categories. |
| Order-level on-time shipping | 42.69% | Shipping punctuality proxy, not verified complete OTIF. |
| 25% recovery scenario | 57.02% projected on-time shipping | Illustrative fixed-volume scenario; not an actual improvement. |
| Modeled shipping costs | 462,758 CU; 7.36 CU/order | A modeled 10% reduction implies 46,275.80 CU savings, not realized financial savings. |
| Selected shipment-risk model | Logistic regression: AP 0.8384, ROC AUC 0.7482 on 13,071 held-out orders | Improves ranking over the shipping-mode baseline; classification metrics at the chosen threshold are identical to the baseline. |
| Forecast holdout | Naive MAPE 4.60%; SES MAPE 7.21% | The simpler method performed best on the seven-month holdout. |
| Evidence retrieval | 41/41 regression checks, 6 evidence cards, 13 source references | Checks include unsupported-question refusals; not a production accuracy estimate. |

CU = illustrative currency units. Historical relationships do not establish causality. [Full results, model comparison, forecasting evaluation and scenarios](docs/analysis_results.md).

### Power BI report previews

<details>
<summary><strong>Page 1 — Delivery performance and operational diagnostics</strong></summary>

![Delivery performance and operational diagnostics](screenshots/01_delivery_performance.jpg)

</details>

<details>
<summary><strong>Page 2 — Service-level optimization (OTIF proxy)</strong></summary>

![Service-level optimization](screenshots/02_service_level_optimization.jpg)

</details>

<details>
<summary><strong>Page 3 — Cost-to-serve and profitability analysis</strong></summary>

![Cost-to-serve and profitability](screenshots/03_cost_to_serve.jpg)

</details>

<details>
<summary><strong>Page 4 — Demand planning and forecast accuracy</strong></summary>

![Demand planning and forecast accuracy](screenshots/04_demand_forecasting.jpg)

</details>

## How to run it

The reference environment is Python 3.14.3. The included aggregate outputs support the retrieval demo and checks without the raw dataset.

```powershell
git clone https://github.com/zaks-cpu/dataco-supply-chain-control-tower.git
cd dataco-supply-chain-control-tower
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m src.evidence_retrieval --question "Which product categories have the most late lines?"
python -m tests.validate_evidence --check-evidence-json
python -m tests.validate_portfolio
```

Generate a local static model card from the saved model metrics:

```powershell
python -m src.generate_model_card
```

For the upstream analysis, use your own compatible cleaned SQL exports in the ignored local `data/` folder, or set explicit paths:

```powershell
python -m src.reconcile_kpis --data-dir "PATH_TO_YOUR_SQL_EXPORTS"
python -m src.predict_shipment_risk --data-dir "PATH_TO_YOUR_SQL_EXPORTS"
python -m src.forecast_booked_orders --db "PATH_TO_YOUR_SQLITE_DATABASE" --orders-csv "PATH_TO_YOUR_SQL_EXPORTS/fact_orders.csv"
```

The [detailed report](docs/analysis_results.md) describes the seven required fact/dimension CSVs and the analysis assumptions. The supplied SQL definitions rebuild the analytical views from a compatible cleaned table. The original raw-to-clean script is not included; there is no one-command raw-to-final pipeline. The NumPy-only prediction option is an alternative experiment, not the selected reference result.

## Repository structure

```text
dataco-supply-chain-control-tower/
├── src/                  # KPI reconciliation, risk modelling, forecast, retrieval
│   ├── config.py
│   ├── reconcile_kpis.py
│   ├── predict_shipment_risk.py
│   ├── forecast_booked_orders.py
│   ├── evidence_retrieval.py
│   └── generate_model_card.py
├── sql/                  # Actual SQLite analytics views and monthly demand SQL
├── tests/                # Evidence regression and portfolio integrity checks
├── outputs/              # Aggregate tables, figures, model and forecast metrics
├── screenshots/          # Four Power BI pages and one Tableau dashboard
├── docs/                 # PDF reports, technical results and validation transcript
├── .github/workflows/    # Automated portfolio validation
├── requirements.txt
├── .gitignore
├── COPYRIGHT.md
├── SECURITY.md
└── README.md
```

Private inputs belong in the local, ignored `data/` folder, not in Git.

## Limitations and next steps

- Shipment punctuality is an OTIF proxy; fulfillment completeness and actual customer receipt times are unavailable.
- The underlying transportation costs are illustrative; actual cost-to-serve requires transport, warehousing and handling expenses.
- Historical associations do not demonstrate causal factors. Investigate shipping practices and order composition before operational decisions.
- The prediction exercise was retrospective, and the forecast holdout comprised seven months. Further validation on recent data is needed before deployment.
- The original raw-to-clean transformation is not included; the published SQL begins at the compatible cleaned-table layer.
- Next: investigate data provenance and October 2017 order-composition changes; test suitable operational thresholds and evaluate on a later dataset with documented shipment outcomes.

## Contact

**Zouhair AKOURKS** | MSc Supply Chain & Operations Management, emlyon business school

[LinkedIn](https://www.linkedin.com/in/zouhairakourks/) · [GitHub profile](https://github.com/zaks-cpu)

Independent learning project developed with AI-assisted guidance and review. For permitted reuse, see the [copyright notice](COPYRIGHT.md). Security reports: see [SECURITY.md](SECURITY.md).
