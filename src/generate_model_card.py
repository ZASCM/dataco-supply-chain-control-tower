"""Render a static HTML model card from held-out aggregate metrics."""
import argparse
from pathlib import Path
from .config import OUTPUT_DIR
import json
from html import escape

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR / "predictive")
    args = parser.parse_args()
    folder = args.output_dir

    s = json.loads(
        (folder / "model_summary.json").read_text(
            encoding="utf-8"
        )
    )

    m = s["selected_test_metrics"]

    model = escape(s["selected_model"].replace("_", " "))

    html = f"""
    <!doctype html>
    <html lang="en">
    <meta charset="utf-8">
    <title>DataCo | Predictive model evaluation</title>

    <style>
    body {{
        font-family: Segoe UI, Arial, sans-serif;
        background: #eef3f8;
        color: #17324d;
        margin: 0;
    }}
    main {{
        max-width: 1000px;
        margin: 30px auto;
        background: white;
        padding: 30px;
        border-radius: 12px;
    }}
    header {{
        background: #17324d;
        color: white;
        padding: 22px;
        border-radius: 8px;
    }}
    h1 {{
        margin: 0 0 5px;
    }}
    .cards {{
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 10px;
        margin: 20px 0;
    }}
    .card {{
        background: #edf4fc;
        padding: 15px;
        border-radius: 8px;
    }}
    .card b {{
        font-size: 26px;
        display: block;
        margin-top: 5px;
    }}
    table {{
        border-collapse: collapse;
        width: 100%;
    }}
    th, td {{
        padding: 14px;
        text-align: center;
        border: 2px solid white;
    }}
    th {{
        background: #17324d;
        color: white;
    }}
    .good {{
        background: #d7efe5;
    }}
    .bad {{
        background: #fde4dd;
    }}
    footer {{
        font-size: 14px;
        color: #475569;
        border-top: 1px solid #cbd5e1;
        padding-top: 12px;
    }}
    </style>

    <main>

    <header>
    <h1>DataCo | Late-Order Risk</h1>
    Historical model: {model} | {s["test_orders"]:,} orders
    </header>

    <div class="cards">
    <div class="card">Accuracy<b>{m["accuracy"]:.2%}</b></div>
    <div class="card">Precision<b>{m["precision"]:.2%}</b></div>
    <div class="card">Recall<b>{m["recall"]:.2%}</b></div>
    <div class="card">ROC AUC<b>{m["roc_auc"]:.4f}</b></div>
    </div>

    <h2>Confusion Matrix</h2>

    <table>
    <tr>
    <th>Actual / Predicted</th>
    <th>On Time</th>
    <th>Late</th>
    </tr>

    <tr>
    <th>On Time</th>
    <td class="good">{m["tn"]:,}</td>
    <td class="bad">{m["fp"]:,}</td>
    </tr>

    <tr>
    <th>Late</th>
    <td class="bad">{m["fn"]:,}</td>
    <td class="good">{m["tp"]:,}</td>
    </tr>
    </table>

    <h2>Management Interpretation</h2>

    <p>
    The model was selected using chronological validation.
    It was evaluated on an unseen historical test period
    from July 2017 to January 2018.
    The simple shipping-mode baseline remains competitive.
    </p>

    <footer>
    Independent learning project | Zouhair AKOURKS |
    DataCo Supply Chain Analytics.
    Historical analysis, not a deployed prediction system.
    </footer>

    </main>
    </html>
    """

    (folder / "model_card.html").write_text(
        html,
        encoding="utf-8"
    )

    print("Model card generated:", folder / "model_card.html")


if __name__ == "__main__":
    main()
