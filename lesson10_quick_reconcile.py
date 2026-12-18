"""Optional accelerated runner for Lesson 10 if outputs are not yet available.
Reads the seven SQL-exported CSV files; never edits them.
"""
import argparse
import math
from pathlib import Path
import pandas as pd


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=Path(__file__).resolve().parent.parent / "PowerBI_Data")
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).resolve().parent / "outputs")
    args = parser.parse_args()
    data, output = args.data_dir, args.output_dir
    output.mkdir(parents=True, exist_ok=True)
    spec = {
        "lines": ("fact_order_lines.csv", "order_item_id", 180519),
        "orders": ("fact_orders.csv", "order_id", 65752),
        "products": ("dim_product.csv", "product_id", 118),
        "geo": ("dim_geography.csv", "geography_key", 167),
        "dates": ("dim_date.csv", "date_key", 1133),
        "modes": ("dim_shipping_mode.csv", "shipping_mode", 4),
        "segments": ("dim_customer_segment.csv", "customer_segment", 3)
    }
    tables = {}
    for key, (filename, pk, expected) in spec.items():
        df = pd.read_csv(data / filename, encoding="utf-8-sig", low_memory=False)
        assert len(df) == expected and df[pk].notna().all() and df[pk].is_unique, filename
        tables[key] = df
        print(f"{filename}: {len(df):,} rows, primary key PASSED")
    l, o, products, g, dates, modes, segments = tables.values()
    for f in (l, o):
        for key, dim in (("geography_key", g), ("shipping_mode", modes), ("customer_segment", segments)):
            assert f[key].isin(dim[key]).all(), key
        assert f["order_date_key"].isin(dates["date_key"]).all()
    assert l["product_id"].isin(products["product_id"]).all()
    assert l["shipping_date_key"].isin(dates["date_key"]).all()
    assert l["order_id"].isin(o["order_id"]).all()
    assert l["late_flag"].dropna().isin([0, 1]).all()
    assert o["order_late_flag"].dropna().isin([0, 1]).all()
    assert l["late_flag"].isna().eq(l["delivery_status"].eq("Shipping canceled")).all()
    assert o["order_late_flag"].isna().eq(o["eligible_lines"].eq(0)).all()
    l["order_date_key"] = pd.to_datetime(l["order_date_key"], format="%Y-%m-%d")
    e = l.loc[l["late_flag"].isin([0,1])].copy()
    eo = o.loc[o["eligible_lines"] > 0].copy()
    oi = o.set_index("order_id")
    assert l.groupby("order_id").size().reindex(oi.index, fill_value=0).eq(oi["order_lines"]).all()
    assert e.groupby("order_id").size().reindex(oi.index, fill_value=0).eq(oi["eligible_lines"]).all()
    assert e.groupby("order_id")["late_flag"].max().reindex(eo["order_id"]).eq(
        eo.set_index("order_id")["order_late_flag"]
    ).all()
    nl, no = len(e), len(eo)
    ll, lo = int(e["late_flag"].sum()), int(eo["order_late_flag"].sum())
    sales, profit = e["net_item_total"].sum(), e["reported_profit"].sum()
    sc = eo["estimated_shipping_cost"].sum()
    kpis = {
        "Total Order Lines": len(l), "Total Orders": len(o), "Eligible Order Lines": nl,
        "Late Order Lines": ll, "On-Time Order Lines": nl-ll, "Excluded Order Lines": len(l)-nl,
        "Late Delivery Rate": ll/nl, "On-Time Delivery Rate": (nl-ll)/nl,
        "Average Delay Days": e.loc[e["late_flag"].eq(1),"shipping_variance_days"].mean(),
        "Eligible Orders": no, "Late Orders": lo, "On-Time Orders": no-lo,
        "Order-Level On-Time Rate": (no-lo)/no, "Eligible Net Sales": sales,
        "Reported Profit": profit, "Reported Profit Margin": profit/sales,
        "Estimated Shipping Cost": sc, "Estimated Cost per Order": sc/no,
        "Estimated Shipping Cost to Sales": sc/sales,
    }
    assert (nl, no, ll, lo) == (172765, 62897, 98977, 36048)
    assert math.isclose(sc, 462758)
    pd.DataFrame(kpis.items(), columns=["KPI","Value"]).to_csv(output/"kpi_summary.csv", index=False)
    print(pd.DataFrame(kpis.items(),columns=["KPI","Value"]).to_string(index=False))
    e = e.merge(products[["product_id","category_label"]],on="product_id",validate="many_to_one").merge(
        g[["geography_key","market"]],on="geography_key",validate="many_to_one"
    )
    assert len(e) == nl
    category = e.groupby("category_label").agg(
        eligible_lines=("order_item_id","size"),late_lines=("late_flag","sum")
    ).reset_index().sort_values("late_lines",ascending=False).reset_index(drop=True)
    category["late_rate"] = category["late_lines"]/category["eligible_lines"]
    category.to_csv(output/"category_performance.csv",index=False)
    rate = category.loc[category["eligible_lines"]>=100].sort_values("late_rate",ascending=False)
    assert rate["eligible_lines"].sum() == 172574
    rate.to_csv(output/"category_rate_min100.csv",index=False)
    category["cumulative_late_lines"] = category["late_lines"].cumsum()
    category["cumulative_share"] = category["cumulative_late_lines"]/ll
    assert math.isclose(category["cumulative_share"].iloc[-1],1)
    category.to_csv(output/"category_pareto.csv",index=False)
    days = e.groupby("shipping_mode").agg(
        eligible_lines=("order_item_id","size"),average_actual_days=("actual_days","mean"),
        average_scheduled_days=("scheduled_days","mean"),late_rate=("late_flag","mean")
    ).reset_index()
    days["average_variance_days"]=days["average_actual_days"]-days["average_scheduled_days"]
    days.to_csv(output/"shipping_days.csv",index=False)
    monthly=e.assign(year_month=e["order_date_key"].dt.to_period("M").astype(str)).groupby("year_month").agg(
        eligible_lines=("order_item_id","size"),late_lines=("late_flag","sum"),
        net_sales=("net_item_total","sum"),reported_profit=("reported_profit","sum")
    ).reset_index()
    monthly["late_rate"]=monthly["late_lines"]/monthly["eligible_lines"]
    monthly["profit_margin"]=monthly["reported_profit"]/monthly["net_sales"]
    monthly.to_csv(output/"monthly_performance.csv",index=False)
    mode=eo.groupby("shipping_mode").agg(
        eligible_orders=("order_id","size"),late_orders=("order_late_flag","sum"),
        estimated_shipping_cost=("estimated_shipping_cost","sum")
    ).reset_index()
    mode["on_time_rate"]=1-mode["late_orders"]/mode["eligible_orders"]
    mode["cost_per_order"]=mode["estimated_shipping_cost"]/mode["eligible_orders"]
    mode.to_csv(output/"shipping_mode_performance.csv",index=False)
    service=pd.DataFrame([
        {"recovery_percentage":p,"recovered_orders":round(lo*p/100),
        "projected_on_time_rate":(no-lo+round(lo*p/100))/no,
        "improvement_pp":round(lo*p/100)/no*100,
        "target_status":"Target Achieved" if (no-lo+round(lo*p/100))/no>=.95 else "Below Target"}
        for p in range(0,101,5)
    ])
    service.to_csv(output/"service_scenarios.csv",index=False)
    cost=pd.DataFrame([
        {"reduction_percentage":p,"potential_savings":sc*p/100,
        "projected_shipping_cost":sc*(1-p/100),"projected_cost_per_order":sc*(1-p/100)/no,
        "target_cost_per_order":7,"target_status":"Target Achieved" if sc*(1-p/100)/no<=7 else "Above Target"}
        for p in range(0,51,5)
    ])
    cost.to_csv(output/"cost_scenarios.csv",index=False)
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("Matplotlib unavailable: all nine analysis CSVs created; charts skipped.")
    else:
        navy, blue, amber, gray = "#17324D", "#2563EB", "#F59E0B", "#64748B"
        plt.rcParams.update({"axes.spines.top":False,"axes.spines.right":False,"axes.titleweight":"bold"})
        top=category.head(10).sort_values("late_lines")
        fig, ax=plt.subplots(figsize=(11,6))
        bars=ax.barh(top["category_label"], top["late_lines"],color=blue)
        ax.bar_label(bars, labels=[f"{v:,.0f}" for v in top["late_lines"]],padding=4)
        ax.set_xlim(0,top["late_lines"].max()*1.18)
        ax.set(xlabel="Late order lines",title="Top 10 product categories by late volume")
        ax.grid(axis="x",alpha=.12)
        fig.tight_layout(); fig.savefig(output/"01_category_late_volume.png",dpi=180); plt.close(fig)
        m=mode.sort_values("on_time_rate")
        fig, ax=plt.subplots(figsize=(10,5))
        bars=ax.barh(m["shipping_mode"],m["on_time_rate"]*100,color=blue)
        ax.bar_label(bars,labels=[f"{v:.2%}" for v in m["on_time_rate"]],padding=4)
        ax.axvline(95,color=amber,linestyle="--",label="Illustrative 95% target")
        ax.set(xlim=(0,105),xlabel="On-time shipping rate (%)",title="Order-level service performance")
        ax.legend(loc="lower right"); fig.tight_layout()
        fig.savefig(output/"02_shipping_service.png",dpi=180); plt.close(fig)
        vals=[sc/no,sc*.9/no,7]
        fig, ax=plt.subplots(figsize=(9,5))
        bars=ax.bar(["Current","10% reduction","Illustrative target"],vals,color=[gray,blue,amber])
        ax.bar_label(bars,labels=[f"{v:.2f} CU" for v in vals],padding=4)
        ax.set(ylim=(0,max(vals)*1.2),ylabel="Modeled cost per eligible order (CU)",title="Modeled logistics cost optimization")
        fig.text(.01,.01,"Illustrative shipping costs, not actual expenses.",fontsize=9,color=navy)
        fig.tight_layout(rect=(0,.04,1,1)); fig.savefig(output/"03_cost_optimization.png",dpi=180); plt.close(fig)
    print("Lesson 10 validation complete. Outputs:", output)


if __name__ == "__main__":
    main()
