import streamlit as st
import pandas as pd
import plotly.express as px

from utils.styles import metric_card, section_header, apply_chart_theme


def render(purchases, config):
    st.markdown(section_header("Revenue breakdown"), unsafe_allow_html=True)

    if purchases.empty:
        st.warning("No purchase data. Add purchases.csv to this program folder.")
        return

    currency = config.get("currency", "MYR")

    # ── Filters ──
    with st.expander("Filters", expanded=False):
        fc1, fc2, fc3 = st.columns(3)
        with fc1:
            min_date = purchases["date"].min()
            max_date = purchases["date"].max()
            if pd.notna(min_date) and pd.notna(max_date):
                date_range = st.date_input(
                    "Purchase date range",
                    value=(min_date.date(), max_date.date()),
                    min_value=min_date.date(),
                    max_value=max_date.date(),
                    key="rev_date",
                )
            else:
                date_range = None
        with fc2:
            status_options = sorted(
                purchases["status"].dropna().unique().tolist()
            ) if "status" in purchases.columns else []
            status_filter = st.multiselect(
                "Status", status_options, key="rev_status"
            )
        with fc3:
            method_options = sorted(
                purchases["payment_method"].dropna().unique().tolist()
            ) if "payment_method" in purchases.columns else []
            method_filter = st.multiselect(
                "Payment method", method_options, key="rev_method"
            )

    # Apply filters
    filtered = purchases.copy()
    if date_range and len(date_range) == 2:
        filtered = filtered[
            (filtered["date"].dt.date >= date_range[0])
            & (filtered["date"].dt.date <= date_range[1])
        ]
    if status_filter:
        filtered = filtered[filtered["status"].isin(status_filter)]
    if method_filter:
        filtered = filtered[filtered["payment_method"].isin(method_filter)]

    valid_purchases = filtered[filtered["amount"].notna() & (filtered["amount"] > 0)]
    collected = valid_purchases[valid_purchases["payment_complete"]]["amount"].sum()
    outstanding = valid_purchases[~valid_purchases["payment_complete"]]["amount"].sum()
    paid_count = int(valid_purchases["payment_complete"].sum())
    unpaid_count = len(valid_purchases) - paid_count

    # KPI cards
    col1, col2, col3 = st.columns(3)
    col1.markdown(
        metric_card(
            "Total",
            f"{currency} {valid_purchases['amount'].sum():,.0f}",
            f"{len(valid_purchases)} transactions",
        ),
        unsafe_allow_html=True,
    )
    col2.markdown(
        metric_card("Collected", f"{currency} {collected:,.0f}", f"{paid_count} paid"),
        unsafe_allow_html=True,
    )
    col3.markdown(
        metric_card(
            "Outstanding",
            f"{currency} {outstanding:,.0f}",
            f"{unpaid_count} unpaid",
            "mc-d",
        ),
        unsafe_allow_html=True,
    )

    st.markdown("")

    # Revenue by status + payment method
    left_col, right_col = st.columns(2)
    with left_col:
        if "status" in valid_purchases.columns:
            revenue_by_status = (
                valid_purchases.groupby("status")["amount"].sum().reset_index()
            )
            fig_status = px.bar(
                revenue_by_status, x="status", y="amount",
                color="status",
                color_discrete_sequence=["#1B4332", "#D4A843", "#40916C"],
                title="Revenue by status",
                text=revenue_by_status["amount"].apply(lambda x: f"{currency} {x:,.0f}"),
            )
            fig_status.update_traces(marker_cornerradius=4)
            apply_chart_theme(fig_status, height=360, showlegend=False)
            st.plotly_chart(fig_status, use_container_width=True)

    with right_col:
        if "payment_method" in valid_purchases.columns:
            revenue_by_method = (
                valid_purchases.groupby("payment_method")["amount"].sum().reset_index()
            )
            fig_method = px.pie(
                revenue_by_method, values="amount", names="payment_method",
                title="By payment method",
                color_discrete_sequence=["#1B4332", "#D4A843", "#40916C"],
            )
            apply_chart_theme(fig_method, height=360)
            st.plotly_chart(fig_method, use_container_width=True)

    # Payment completion progress bars
    st.markdown(section_header("Payment completion"), unsafe_allow_html=True)
    for status in filtered["status"].dropna().unique():
        status_df = filtered[filtered["status"] == status]
        if len(status_df) > 0:
            paid = int(status_df["payment_complete"].sum())
            pct = paid / len(status_df) * 100
            st.markdown(f"**{status}**: {paid}/{len(status_df)} ({pct:.0f}%)")
            st.progress(min(pct / 100, 1.0))

    # Monthly revenue
    st.markdown(section_header("Monthly revenue"), unsafe_allow_html=True)
    monthly = (
        valid_purchases.groupby(valid_purchases["date"].dt.to_period("M").astype(str))
        .agg(revenue=("amount", "sum"))
        .reset_index()
    )
    monthly.columns = ["Month", "Revenue"]
    monthly = monthly[monthly["Month"] != "NaT"].sort_values("Month")
    fig_monthly = px.bar(
        monthly, x="Month", y="Revenue",
        color_discrete_sequence=["#1B4332"],
        text=monthly["Revenue"].apply(lambda x: f"{currency} {x:,.0f}"),
    )
    fig_monthly.update_traces(marker_cornerradius=4)
    apply_chart_theme(fig_monthly, height=320)
    st.plotly_chart(fig_monthly, use_container_width=True)
