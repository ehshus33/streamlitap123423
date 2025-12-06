"""Bike & Accessories Revenue Dashboard

Run with:
  python -m streamlit run dashboard.py

This Streamlit app loads `bike_sales_dataset.csv` from the same folder.
"""
from __future__ import annotations

import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime
from typing import Optional, Tuple
import warnings


try:
    st.set_page_config(title="Bike & Accessories Revenue Dashboard", layout="wide")
except Exception:
    # If Streamlit has already set page config (possible when the script
    # is imported/reloaded by the Streamlit runner), ignore the error and
    # continue. This prevents the common "set_page_config must be the
    # first Streamlit command" runtime error.
    warnings.warn("st.set_page_config() skipped or already called")


@st.cache_data
def load_data(path: str) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["order_date"])
    # Ensure column types
    if "bike_sold" in df.columns:
        df["bike_sold"] = df["bike_sold"].astype(str)
    if "bike_model" in df.columns:
        df["bike_model"] = df["bike_model"].where(df["bike_model"].notna(), None)
    return df


def filter_data(df: pd.DataFrame,
                date_range: Tuple[Optional[datetime], Optional[datetime]],
                models: list[str],
                bike_only: bool) -> pd.DataFrame:
    start_date, end_date = date_range
    filtered = df.copy()
    if start_date:
        filtered = filtered[filtered["order_date"] >= pd.to_datetime(start_date)]
    if end_date:
        filtered = filtered[filtered["order_date"] <= pd.to_datetime(end_date)]
    if models:
        filtered = filtered[filtered["bike_model"].isin(models)]
    if bike_only:
        filtered = filtered[filtered["bike_sold"].str.lower() == "yes"]
    return filtered


def compute_kpis(df: pd.DataFrame) -> dict:
    """Compute primary KPIs for the dashboard."""
    total_orders = len(df)
    bike_orders = len(df[df["bike_sold"].str.lower() == "yes"]) if "bike_sold" in df.columns else 0
    bike_revenue = float(df["bike_price"].sum()) if "bike_price" in df.columns else 0.0
    accessory_revenue = float(df["accessory_value"].sum()) if "accessory_value" in df.columns else 0.0

    bike_only_df = df[df["bike_sold"].str.lower() == "yes"] if "bike_sold" in df.columns else df
    attachments = bike_only_df[bike_only_df.get("accessory_count", 0) > 0]
    attachment_pct = (len(attachments) / len(bike_only_df) * 100.0) if len(bike_only_df) > 0 else 0.0
    avg_attachment_value = float(attachments["accessory_value"].mean()) if not attachments.empty else 0.0

    return {
        "total_orders": total_orders,
        "bike_orders": bike_orders,
        "bike_revenue": bike_revenue,
        "accessory_revenue": accessory_revenue,
        "attachment_pct": attachment_pct,
        "avg_attachment_value": avg_attachment_value,
    }




def main() -> None:
    st.title("Bike & Accessories Revenue Dashboard")

    # Load data
    try:
        df = load_data("bike_sales_dataset.csv")
    except FileNotFoundError:
        st.error("File `bike_sales_dataset.csv` not found in the current folder.")
        return
    except Exception as e:
        st.error(f"Error loading data: {e}")
        return

    # Sidebar filters
    st.sidebar.header("Filters")
    min_date = df["order_date"].min() if not df.empty else None
    max_date = df["order_date"].max() if not df.empty else None

    if min_date is None or max_date is None:
        st.info("Dataset appears empty. Nothing to show.")
        return

    date_range = st.sidebar.date_input(
        "Order date range",
        value=(min_date.date(), max_date.date()),
        min_value=min_date.date(),
        max_value=max_date.date(),
    )

    # Models multiselect
    models = sorted([m for m in df["bike_model"].dropna().unique()]) if "bike_model" in df.columns else []
    selected_models = st.sidebar.multiselect("Bike model", options=models, default=models)

    order_mode = st.sidebar.radio("Order type", options=["All orders", "Bike orders only"], index=0)
    bike_only = order_mode == "Bike orders only"

    # Convert date_range into datetimes (it may be (start, end))
    try:
        start_date = pd.to_datetime(date_range[0])
        end_date = pd.to_datetime(date_range[1])
    except Exception:
        start_date = min_date
        end_date = max_date

    filtered = filter_data(df, (start_date, end_date), selected_models, bike_only)

    if filtered.empty:
        st.info("No rows match the selected filters. Adjust filters to view charts and data.")
        # still show empty dataframe for clarity
        st.dataframe(filtered)
        return

    # KPIs
    kpis = compute_kpis(filtered)
    # Use wider columns and Markdown-based numbers to avoid Streamlit metric truncation
    c1, c2, c3, c4, c5 = st.columns([1.6, 1, 1.6, 1.6, 1])

    c1.markdown("**Total orders**")
    c1.markdown(f"<div style='font-size:28px'>{kpis['total_orders']}</div>", unsafe_allow_html=True)

    c2.markdown("**Bike orders**")
    c2.markdown(f"<div style='font-size:28px'>{kpis['bike_orders']}</div>", unsafe_allow_html=True)

    c3.markdown("**Bike revenue**")
    c3.markdown(f"<div style='font-size:28px'>£{kpis['bike_revenue']:,.2f}</div>", unsafe_allow_html=True)

    c4.markdown("**Accessory revenue**")
    c4.markdown(f"<div style='font-size:28px'>£{kpis['accessory_revenue']:,.2f}</div>", unsafe_allow_html=True)

    c5.markdown("**Attachment %**")
    c5.markdown(f"<div style='font-size:28px'>{kpis['attachment_pct']:.1f}%</div><div style='color:gray;font-size:12px'>Avg attachment value: £{kpis['avg_attachment_value']:,.2f}</div>", unsafe_allow_html=True)

    # Tabs / sections - comprehensive layout including advanced analytics & methodology
    tabs = st.tabs([
        "About",
        "Overview",
        "Bike Performance",
        "Accessories & Attachment",
        "Advanced Analytics",
        "Methodology",
        "Recommendations",
        "Data",
    ])

    # --- About / Introduction tab ---
    with tabs[0]:
        st.header("About / Introduction")
        st.markdown(
            "This dashboard provides a concise view of bike and accessories revenue,\n"
            "attachment (cross‑sell) behaviour, and model-level performance. It's designed for retail managers,\n"
            "merchandisers and sales leads to make data-driven decisions about bundling, pricing and promotions."
        )
        st.subheader("Aims & Objectives")
        st.write("- Understand revenue split between bikes and accessories.\n- Identify high-performing bike models.\n- Measure attachment rates and accessory value to improve cross-sell strategies.\n- Provide actionable recommendations to increase revenue and attachment.")

        with st.expander("Data preparation & assumptions (click to expand)"):
            st.subheader("Dataset columns")
            st.markdown(
                "- `order_id`: unique order identifier.\n"
                "- `order_date`: date of the order.\n"
                "- `bike_sold`: 'Yes'/'No' indicator whether a bike was sold.\n"
                "- `bike_model`: model name when a bike was sold.\n"
                "- `bike_price`: revenue from the bike (0 if no bike).\n"
                "- `accessory_count`: number of accessories sold in the order.\n"
                "- `accessory_items`: accessory names (free-text/list).\n"
                "- `accessory_value`: total accessory revenue for the order.\n"
                "- `total_revenue`: bike_price + accessory_value."
            )
            st.subheader("Cleaning & transformations applied")
            st.write(
                "- Parsed `order_date` as datetime.\n- Normalised `bike_sold` to string 'Yes'/'No'.\n- Treated missing `bike_model` as None.\n- Aggregations are performed on filtered data; charts respect the selected date range, models, and order type."
            )
            st.subheader("Key assumptions")
            st.write(
                "- `bike_price` and `accessory_value` are accurate and already reflect net revenue.\n- Orders are independent; attachment metrics are computed per bike order.\n- Accessory items free-text parsing is not performed in this dashboard."
            )
            st.subheader("Why these KPIs?")
            st.write(
                "Total orders and bike orders show demand; bike and accessory revenue reveal contribution mix;\n"
                "attachment % and average attachment value indicate cross-sell effectiveness and opportunity to increase basket size."
            )

    # Overview
    with tabs[1]:
        st.subheader("Revenue Over Time")
        revenue_ts = (
            filtered.set_index("order_date").resample("D").agg({"total_revenue": "sum"}).fillna(0)
        )
        revenue_ts = revenue_ts.reset_index()
        revenue_spec = {
            "mark": "line",
            "encoding": {
                "x": {"field": "order_date", "type": "temporal", "title": "Date", "axis": {"labelAngle": 0}},
                "y": {"field": "total_revenue", "type": "quantitative", "title": "Value (GBP)", "axis": {"format": ",.2f"}},
                "tooltip": [
                    {"field": "order_date", "type": "temporal"},
                    {"field": "total_revenue", "type": "quantitative", "title": "Revenue (GBP)"},
                ],
            },
        }
        st.vega_lite_chart(revenue_ts, revenue_spec, use_container_width=True)

        st.subheader("Bike vs Accessory Revenue")
        rev_summary = pd.DataFrame({
            "Category": ["Bike", "Accessory"],
            "Revenue": [filtered.get("bike_price", pd.Series()).sum(), filtered.get("accessory_value", pd.Series()).sum()],
        })
        rev_spec = {
            "mark": "bar",
            "encoding": {
                "x": {"field": "Category", "type": "nominal", "title": "Category", "axis": {"labelLimit": 200}},
                "y": {"field": "Revenue", "type": "quantitative", "title": "Value (GBP)", "axis": {"format": ",.2f"}},
                "color": {"field": "Category", "type": "nominal"},
            },
        }
        st.vega_lite_chart(rev_summary, rev_spec, use_container_width=True)

        # Insights for Overview
        with st.expander("Insights — Overview"):
            # Simple trend: compare recent 30 days to previous 30 days
            insight_lines = []
            try:
                ts = filtered.set_index("order_date").resample("D").agg({"total_revenue": "sum"}).fillna(0)
                last_30 = ts.last("30D")["total_revenue"].sum()
                prev_30 = ts.iloc[:-30].last("30D")["total_revenue"].sum() if len(ts) > 60 else None
                if prev_30 is None or prev_30 == 0:
                    trend = "insufficient historical data to show trend"
                else:
                    pct_change = (last_30 - prev_30) / prev_30 * 100.0
                    trend = f"Recent 30-day revenue is {pct_change:+.1f}% vs previous 30-day period."
                insight_lines.append(f"Revenue trend: {trend}")
            except Exception:
                insight_lines.append("Revenue trend: could not compute trend (insufficient data)")

            # Share of accessory revenue
            try:
                total_rev = filtered["total_revenue"].sum()
                bike_rev = filtered["bike_price"].sum()
                acc_rev = filtered["accessory_value"].sum()
                if total_rev > 0:
                    acc_share = acc_rev / total_rev * 100.0
                    insight_lines.append(f"Accessories contribute {acc_share:.1f}% of total revenue.")
                else:
                    insight_lines.append("Accessories contribute: no revenue in selected range.")
            except Exception:
                pass

            # Top model
            try:
                top_model = (
                    filtered[filtered["bike_sold"].str.lower() == "yes"].groupby("bike_model")["bike_price"].sum().idxmax()
                )
                insight_lines.append(f"Top bike model by revenue: {top_model}")
            except Exception:
                pass

            for ln in insight_lines:
                st.write("- "+ln)

            st.write("**Business implications:**")
            st.write(
                "- If accessory share is low, consider bundling or promotions to increase attachment.\n"
                "- If revenue trend is falling, review pricing, promotions, and supply constraints.\n"
                "- Monitor top models for stocking and targeted cross-sell campaigns."
            )

        st.markdown("---")

    # Bike Performance
    with tabs[2]:
        st.subheader("Bike Revenue by Model")
        bike_orders_df = filtered[filtered["bike_sold"].str.lower() == "yes"]
        revenue_by_model = (
            bike_orders_df.groupby("bike_model", dropna=False, observed=True)["bike_price"].sum().sort_values(ascending=False)
        )
        if not revenue_by_model.empty:
            rev_model_df = revenue_by_model.reset_index().rename(columns={"bike_model": "Model", "bike_price": "Revenue"})
            rev_model_spec = {
                "mark": "bar",
                "encoding": {
                    "x": {"field": "Model", "type": "nominal", "title": "Model (name)", "axis": {"labelAngle": -45, "labelLimit": 400}},
                    "y": {"field": "Revenue", "type": "quantitative", "title": "Value (GBP)", "axis": {"format": ",.2f"}},
                    "tooltip": [{"field": "Model", "type": "nominal"}, {"field": "Revenue", "type": "quantitative"}],
                },
            }
            st.vega_lite_chart(rev_model_df, rev_model_spec, use_container_width=True)
        else:
            st.info("No bike revenue to display for selected filters.")

        st.subheader("Average Bike Price by Model")
        avg_price_by_model = (
            bike_orders_df.groupby("bike_model", dropna=False, observed=True)["bike_price"].mean().sort_values(ascending=False)
        )
        if not avg_price_by_model.empty:
            avg_price_df = avg_price_by_model.reset_index().rename(columns={"bike_model": "Model", "bike_price": "AvgPrice"})
            avg_price_spec = {
                "mark": "bar",
                "encoding": {
                    "x": {"field": "Model", "type": "nominal", "title": "Model (name)", "axis": {"labelAngle": -45, "labelLimit": 400}},
                    "y": {"field": "AvgPrice", "type": "quantitative", "title": "Avg Bike Price (GBP)", "axis": {"format": ",.2f"}},
                    "tooltip": [{"field": "Model", "type": "nominal"}, {"field": "AvgPrice", "type": "quantitative"}],
                },
            }
            st.vega_lite_chart(avg_price_df, avg_price_spec, use_container_width=True)
        else:
            st.info("No bike price data to display for selected filters.")

        # Insights for Bike Performance
        with st.expander("Insights — Bike Performance"):
            try:
                top3 = rev_model_df.head(3)
                st.write("Top 3 models by revenue:")
                for _, row in top3.iterrows():
                    st.write(f"- {row['Model']}: £{row['Revenue']:,.0f}")
            except Exception:
                st.write("Insufficient data to list top models.")

            try:
                attach_by_model = (
                    bike_orders_df.groupby("bike_model")["accessory_count"].apply(lambda x: (x>0).mean() * 100).rename("attachment_pct")
                ).sort_values(ascending=False)
                top_attach = attach_by_model.head(3)
                st.write("Models with highest attachment %:")
                for model, pct in top_attach.items():
                    st.write(f"- {model}: {pct:.1f}% attachment")
                st.write("**Implication:** High-attachment models are ideal targets for promoted bundles and staff upsell scripts.")
            except Exception:
                pass


    # Bike Performance
    with tabs[2]:
        st.subheader("Bike Revenue by Model")
        bike_orders_df = filtered[filtered["bike_sold"].str.lower() == "yes"]
        revenue_by_model = (
            bike_orders_df.groupby("bike_model", dropna=False, observed=True)["bike_price"].sum().sort_values(ascending=False)
        )
        if not revenue_by_model.empty:
            rev_model_df = revenue_by_model.reset_index().rename(columns={"bike_model": "Model", "bike_price": "Revenue"})
            rev_model_spec = {
                "mark": "bar",
                "encoding": {
                    "x": {"field": "Model", "type": "nominal", "title": "Model (name)", "axis": {"labelAngle": -45, "labelLimit": 400}},
                    "y": {"field": "Revenue", "type": "quantitative", "title": "Value (GBP)", "axis": {"format": ",.2f"}},
                    "tooltip": [{"field": "Model", "type": "nominal"}, {"field": "Revenue", "type": "quantitative"}],
                },
            }
            st.vega_lite_chart(rev_model_df, rev_model_spec, use_container_width=True)
        else:
            st.info("No bike revenue to display for selected filters.")

        st.subheader("Average Bike Price by Model")
        avg_price_by_model = (
            bike_orders_df.groupby("bike_model", dropna=False, observed=True)["bike_price"].mean().sort_values(ascending=False)
        )
        if not avg_price_by_model.empty:
            avg_price_df = avg_price_by_model.reset_index().rename(columns={"bike_model": "Model", "bike_price": "AvgPrice"})
            avg_price_spec = {
                "mark": "bar",
                "encoding": {
                    "x": {"field": "Model", "type": "nominal", "title": "Model (name)", "axis": {"labelAngle": -45, "labelLimit": 400}},
                    "y": {"field": "AvgPrice", "type": "quantitative", "title": "Avg Bike Price (GBP)", "axis": {"format": ",.2f"}},
                    "tooltip": [{"field": "Model", "type": "nominal"}, {"field": "AvgPrice", "type": "quantitative"}],
                },
            }
            st.vega_lite_chart(avg_price_df, avg_price_spec, use_container_width=True)
        else:
            st.info("No bike price data to display for selected filters.")

    # Accessories & Attachment
    with tabs[3]:
        st.subheader("Accessory vs Bike Price (Bike Orders)")
        bike_scatter = bike_orders_df.copy()
        # Use Vega-Lite chart via st.vega_lite_chart for scatter coloured by model
        if not bike_scatter.empty:
            scatter_spec = {
                "mark": "point",
                "encoding": {
                    "x": {"field": "bike_price", "type": "quantitative", "title": "Bike Price (GBP)", "axis": {"format": ",.2f"}},
                    "y": {"field": "accessory_value", "type": "quantitative", "title": "Accessory Value (GBP)", "axis": {"format": ",.2f"}},
                    "color": {"field": "bike_model", "type": "nominal", "title": "Model"},
                    "tooltip": [
                        {"field": "order_id", "type": "nominal"},
                        {"field": "bike_model", "type": "nominal"},
                        {"field": "bike_price", "type": "quantitative"},
                        {"field": "accessory_value", "type": "quantitative"},
                    ],
                },
            }
            st.vega_lite_chart(bike_scatter, scatter_spec, use_container_width=True)
        else:
            st.info("No bike orders for scatter plot.")

        st.subheader("Attachment Rate and Avg Accessory Value by Model")
        # Compute per-model attachment rate and avg accessory value
        if not bike_orders_df.empty:
            attach_stats = (
                bike_orders_df.groupby("bike_model", dropna=False, observed=True)
                .agg(
                    orders=("order_id", "count"),
                    attached_orders=("accessory_count", lambda x: (x > 0).sum()),
                    avg_accessory_value=("accessory_value", "mean"),
                )
                .reset_index()
            )
            attach_stats["attachment_rate_pct"] = attach_stats["attached_orders"] / attach_stats["orders"] * 100.0

            # Show bar chart of attachment rate
            rate_df = attach_stats.rename(columns={"bike_model": "Model", "attachment_rate_pct": "AttachmentRate"})[
                ["Model", "AttachmentRate"]
            ].sort_values(by="AttachmentRate", ascending=False)
            rate_spec = {
                "mark": "bar",
                "encoding": {
                    "x": {"field": "Model", "type": "nominal", "title": "Model (name)", "axis": {"labelAngle": -45, "labelLimit": 400}},
                    "y": {"field": "AttachmentRate", "type": "quantitative", "title": "Attachment Rate (%)"},
                    "tooltip": [{"field": "Model", "type": "nominal"}, {"field": "AttachmentRate", "type": "quantitative"}],
                },
            }
            st.vega_lite_chart(rate_df, rate_spec, use_container_width=True)

            st.subheader("Average Accessory Value by Model")
            avg_chart_df = attach_stats.rename(columns={"bike_model": "Model", "avg_accessory_value": "AvgAccessoryValue"})[
                ["Model", "AvgAccessoryValue"]
            ].sort_values(by="AvgAccessoryValue", ascending=False)
            avg_spec = {
                "mark": "bar",
                "encoding": {
                    "x": {"field": "Model", "type": "nominal", "title": "Model (name)", "axis": {"labelAngle": -45, "labelLimit": 400}},
                    "y": {"field": "AvgAccessoryValue", "type": "quantitative", "title": "Avg Accessory Value (GBP)", "axis": {"format": ",.2f"}},
                    "tooltip": [{"field": "Model", "type": "nominal"}, {"field": "AvgAccessoryValue", "type": "quantitative"}],
                },
            }
            st.vega_lite_chart(avg_chart_df.fillna(0), avg_spec, use_container_width=True)
        else:
            st.info("No bike orders to compute attachment metrics.")

        # Insights for Accessories & Attachment
        with st.expander("Insights — Accessories & Attachment"):
            try:
                # Top models by avg accessory value
                top_acc = avg_chart_df.head(5)
                st.write("Top models by average accessory value:")
                for _, r in top_acc.iterrows():
                    st.write(f"- {r['Model']}: £{r['AvgAccessoryValue']:,.2f} avg accessory value")
                st.write("**Implication:** Consider targeted accessory bundles for these models to capture existing accessory spend.")
            except Exception:
                st.write("Insufficient accessory data for insights.")

    # Advanced Analytics tab (regression: bike price vs accessory value)
    with tabs[4]:
        st.header("Advanced Analytics — Price vs Accessory Spend")
        st.markdown("Analyses correlation and linear relationship between bike price and accessory value for bike orders.")

        def regression_analysis(df: pd.DataFrame):
            # Use only bike orders with numeric prices
            d = df[df["bike_sold"].str.lower() == "yes"].copy()
            d = d.dropna(subset=["bike_price", "accessory_value"]) 
            d = d.astype({"bike_price": float, "accessory_value": float})
            d = d[(~d["bike_price"].isna()) & (~d["accessory_value"].isna())]
            if len(d) < 8:
                return None
            x = d["bike_price"].to_numpy()
            y = d["accessory_value"].to_numpy()
            slope, intercept = np.polyfit(x, y, 1)
            r = np.corrcoef(x, y)[0, 1]
            r2 = r * r
            # Prepare line for plotting
            xs = np.linspace(x.min(), x.max(), 50)
            ys = slope * xs + intercept
            line_df = pd.DataFrame({"bike_price": xs, "accessory_value": ys})
            return {"data": d, "slope": slope, "intercept": intercept, "r": r, "r2": r2, "line_df": line_df}

        reg = regression_analysis(filtered)
        if reg is None:
            st.info("Not enough bike-order data points for regression analysis (need >=8).")
        else:
            # Scatter + regression line
            scatter = reg["data"].copy()
            # Build a layered Vega-Lite spec with top-level axis encoding so axis titles
            # and formats are applied consistently across layers.
            top_encoding = {
                "x": {"field": "bike_price", "type": "quantitative", "title": "Bike Price (GBP)", "axis": {"format": ",.0f"}},
                "y": {"field": "accessory_value", "type": "quantitative", "title": "Accessory Value (GBP)", "axis": {"format": ",.0f"}},
            }

            point_layer = {
                "mark": "point",
                "encoding": {
                    "color": {"field": "bike_model", "type": "nominal", "title": "Model"},
                    "tooltip": [
                        {"field": "order_id", "type": "nominal"},
                        {"field": "bike_model", "type": "nominal"},
                        {"field": "bike_price", "type": "quantitative"},
                        {"field": "accessory_value", "type": "quantitative"},
                    ],
                },
            }

            line_layer = {
                "data": reg["line_df"].to_dict(orient="records"),
                "mark": {"type": "line", "color": "firebrick"},
            }

            spec = {
                "data": scatter.to_dict(orient="records"),
                "encoding": top_encoding,
                "layer": [point_layer, line_layer],
            }

            st.vega_lite_chart(spec, use_container_width=True)

            # Regression stats and interpretation
            slope = reg["slope"]
            intercept = reg["intercept"]
            r = reg["r"]
            r2 = reg["r2"]
            st.subheader("Regression summary")
            st.write(f"Observations: {len(reg['data'])} bike orders used in regression.")
            st.write(f"Pearson r: {r:.3f} (r² = {r2:.3f}) — {'positive' if r>0 else 'negative' if r<0 else 'no'} correlation.")
            st.write(f"Slope: {slope:.4f} (expected additional accessory value per £1 increase in bike price)")
            st.write("Interpretation: ")
            if abs(r) < 0.1:
                st.write("There is little linear relationship between bike price and accessory spend in the selected data.")
            else:
                st.write(
                    f"Accessory spend tends to {'increase' if slope>0 else 'decrease'} as bike price {'increases' if slope>0 else 'decreases'}.\n"
                    f"On average, a £100 increase in bike price is associated with a £{slope*100:.2f} change in accessory spend (based on this dataset)."
                )
            st.write("Business implications:")
            if r > 0.15:
                st.write("- Higher-priced bikes are associated with higher accessory spend. Prioritise premium model bundling and premium accessory placement.")
            elif r < -0.15:
                st.write("- Higher-priced bikes are associated with lower accessory spend; investigate whether premium buyers prefer fewer but higher-priced accessories or buy later.")
            else:
                st.write("- Little correlation; accessory strategies should target product-fit and customer segments rather than price alone.")

    # Methodology tab
    with tabs[5]:
        st.header("Methodology & Data Preparation")
        st.write("This section documents the data structure, transformations, KPI definitions and assumptions used in the analysis.")
        st.subheader("Data structure")
        st.write(
            "- One row per order. Aggregations and visualisations are performed on filtered orders.\n"
            "- Monetary columns are assumed to be GBP and numeric. Dates are parsed to timestamps."
        )
        st.subheader("Transformations & calculations")
        st.write(
            "- `total_revenue` = `bike_price` + `accessory_value`.\n"
            "- `attachment %` = (# bike orders with accessories) / (# bike orders) * 100.\n"
            "- `avg_attachment_value` = mean accessory_value among attached bike orders.\n"
            "- Regression uses ordinary least squares fit (numpy.polyfit) on accessory_value ~ bike_price."
        )
        st.subheader("KPI definitions")
        st.write(
            "- **Total orders**: count of orders in the filtered dataset.\n"
            "- **Bike orders**: orders where `bike_sold` == 'Yes'.\n"
            "- **Bike/Accessory revenue**: sums of `bike_price` and `accessory_value`.\n"
            "- **Attachment %**: share of bike orders with accessory_count > 0.\n"
            "- **Avg attachment value**: average `accessory_value` for attached bike orders."
        )
        st.subheader("Limitations & assumptions")
        st.write(
            "- Free-text accessory item names are not parsed; SKU-level analysis is out-of-scope.\n"
            "- Regression is exploratory and not causal; results can be sensitive to outliers and sample size.\n"
            "- Assumes reported prices reflect revenue (no further discounts/returns adjustments)."
        )

    # Recommendations tab
    with tabs[6]:
        st.header("Recommendations")
        st.markdown("These recommendations are derived from the insights in the previous tabs. Use them as a starting point for experiments and A/B tests.")
        # Quantified uplift example: increase attachment to 70%
        try:
            days = (pd.to_datetime(end_date) - pd.to_datetime(start_date)).days + 1
            bike_orders_count = kpis["bike_orders"]
            current_attach_pct = kpis["attachment_pct"] / 100.0
            target_pct = 0.70
            delta_pct = max(0.0, target_pct - current_attach_pct)
            additional_attached = delta_pct * bike_orders_count
            uplift = additional_attached * kpis["avg_attachment_value"]
            monthly_uplift = uplift * (30.0 / days) if days > 0 else uplift
            st.subheader("Quantified example: increase attachment to 70%")
            st.write(f"Current attachment: {kpis['attachment_pct']:.1f}% ({bike_orders_count} bike orders)")
            st.write(f"Estimated additional accessory-attached orders: {additional_attached:,.0f}")
            st.write(f"Estimated revenue uplift (filtered period): £{uplift:,.2f}")
            st.write(f"Estimated monthly uplift (approx): £{monthly_uplift:,.2f}")
            priority = "High" if monthly_uplift > 2000 else "Medium" if monthly_uplift > 500 else "Low"
            st.write(f"Priority: **{priority}**")
        except Exception:
            st.write("Could not compute uplift (insufficient data)")

        st.write("**Short-term (next 30 days)**")
        st.write(
            "- Run targeted accessory bundling promotions for top-selling models (High priority if uplift significant).\n"
            "- Train floor staff to suggest high-margin accessories at point-of-sale.\n"
            "- Add prominent accessory bundles on the product detail page for top models."
        )
        st.write("**Medium-term (30–90 days)**")
        st.write(
            "- Test price incentives (discounts on accessory bundles) and measure attachment lift.\n"
            "- Adjust inventory levels for top models and fast-moving accessory SKUs.\n"
            "- Create model-specific cross-sell kits (e.g., helmet + lock) with clear merchandising."
        )
        st.write("**Long-term (90+ days)**")
        st.write(
            "- Introduce dynamic recommendations on checkout based on bike model purchased.\n"
            "- Use attachment-rate signals to inform supplier negotiations and margin optimization.\n"
            "- Embed accessory suggestions into post-purchase marketing (email) to increase lifetime value."
        )

    # Data tab: show filtered data and allow download
    with tabs[7]:
        st.subheader("Filtered Data")
        st.write("You can download the currently filtered dataset (CSV) for further analysis.")
        csv = filtered.reset_index(drop=True).to_csv(index=False)
        st.download_button("Download filtered data as CSV", csv, file_name="filtered_bike_sales.csv", mime="text/csv")
        st.dataframe(filtered.reset_index(drop=True))


if __name__ == "__main__":
    main()


#This assignment used generative AI in the following ways for the purposes of completing the assignment: brainstorming, research, planning, feedback, editing.