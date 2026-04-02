import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from utils.styles import metric_card, section_header, apply_chart_theme


def render(leads, purchases, config):
    st.markdown(section_header("Funnel overview"), unsafe_allow_html=True)

    if leads.empty:
        st.warning("No leads data. Add leads.csv to this program folder.")
        return

    currency = config.get("currency", "MYR")

    # ── Filters ──
    with st.expander("Filters", expanded=False):
        fc1, fc2, fc3 = st.columns(3)
        with fc1:
            min_date = leads["date"].min()
            max_date = leads["date"].max()
            if pd.notna(min_date) and pd.notna(max_date):
                date_range = st.date_input(
                    "Lead date range",
                    value=(min_date.date(), max_date.date()),
                    min_value=min_date.date(),
                    max_value=max_date.date(),
                    key="funnel_date",
                )
            else:
                date_range = None
        with fc2:
            utm_options = sorted(
                leads["utm_content"].dropna().unique().tolist()
            ) if "utm_content" in leads.columns else []
            utm_filter = st.multiselect(
                "Ad creative (utm_content)", utm_options, key="funnel_utm"
            )
        with fc3:
            campaign_options = sorted(
                leads["utm_campaign"].dropna().unique().tolist()
            ) if "utm_campaign" in leads.columns else []
            campaign_filter = st.multiselect(
                "Campaign (utm_campaign)", campaign_options, key="funnel_campaign"
            )

    # Apply filters
    filtered_leads = leads.copy()
    if date_range and len(date_range) == 2:
        filtered_leads = filtered_leads[
            (filtered_leads["date"].dt.date >= date_range[0])
            & (filtered_leads["date"].dt.date <= date_range[1])
        ]
    if utm_filter:
        filtered_leads = filtered_leads[
            filtered_leads["utm_content"].isin(utm_filter)
        ]
    if campaign_filter:
        filtered_leads = filtered_leads[
            filtered_leads["utm_campaign"].isin(campaign_filter)
        ]

    # Filter purchases to match date range
    filtered_purchases = purchases.copy() if not purchases.empty else pd.DataFrame()
    if not filtered_purchases.empty and date_range and len(date_range) == 2:
        filtered_purchases = filtered_purchases[
            (filtered_purchases["date"].dt.date >= date_range[0])
            & (filtered_purchases["date"].dt.date <= date_range[1])
        ]

    valid_purchases = (
        filtered_purchases[
            filtered_purchases["amount"].notna() & (filtered_purchases["amount"] > 0)
        ]
        if not filtered_purchases.empty
        else pd.DataFrame()
    )

    total_leads = len(filtered_leads)
    total_buyers = len(filtered_purchases)
    total_revenue = valid_purchases["amount"].sum() if not valid_purchases.empty else 0
    total_paid = (
        filtered_purchases["payment_complete"].sum()
        if not filtered_purchases.empty
        else 0
    )
    confirmed_count = (
        (filtered_purchases["status"] == "Confirmed").sum()
        if not filtered_purchases.empty
        else 0
    )

    # KPI cards
    col1, col2, col3, col4, col5 = st.columns(5)
    col1.markdown(metric_card("Total leads", f"{total_leads:,}"), unsafe_allow_html=True)
    col2.markdown(
        metric_card("Buyers", f"{total_buyers}", f"{confirmed_count} confirmed"),
        unsafe_allow_html=True,
    )
    conversion_pct = (
        f"{total_buyers / total_leads * 100:.1f}%" if total_leads > 0 else "0%"
    )
    col3.markdown(metric_card("Conversion", conversion_pct), unsafe_allow_html=True)
    col4.markdown(
        metric_card("Revenue", f"{currency} {total_revenue:,.0f}"),
        unsafe_allow_html=True,
    )
    paid_card_type = (
        "mc-w" if total_buyers > 0 and total_paid / total_buyers < 0.6 else ""
    )
    col5.markdown(
        metric_card("Paid", f"{int(total_paid)}/{total_buyers}", "", paid_card_type),
        unsafe_allow_html=True,
    )

    st.markdown("")

    # Funnel chart + status pie
    left_col, right_col = st.columns([3, 2])
    with left_col:
        stages = ["All leads", "Purchased", "Paid"]
        values = [total_leads, total_buyers, int(total_paid)]
        fig_funnel = go.Figure(
            go.Funnel(
                y=stages,
                x=values,
                textinfo="value+percent initial",
                textfont=dict(size=14),
                marker=dict(color=["#1B4332", "#2D6A4F", "#D4A843"]),
                connector=dict(line=dict(color="#2A2A2A", width=2)),
            )
        )
        apply_chart_theme(fig_funnel, height=360, title_text="Lead to sale funnel")
        st.plotly_chart(fig_funnel, use_container_width=True)

    with right_col:
        if not filtered_purchases.empty:
            status_counts = filtered_purchases["status"].value_counts()
            fig_status = px.pie(
                values=status_counts.values,
                names=status_counts.index,
                color_discrete_sequence=["#1B4332", "#D4A843", "#40916C"],
                title="Buyer status",
            )
            apply_chart_theme(fig_status, height=360)
            st.plotly_chart(fig_status, use_container_width=True)

    # Lead registrations over time
    st.markdown(
        section_header("Lead registrations over time"), unsafe_allow_html=True
    )
    daily_leads = (
        filtered_leads.groupby(filtered_leads["date"].dt.date).size().reset_index(name="count")
    )
    fig_daily = px.bar(
        daily_leads, x="date", y="count", color_discrete_sequence=["#2D6A4F"]
    )
    fig_daily.update_traces(marker_cornerradius=4)
    apply_chart_theme(fig_daily, height=280, xaxis_title="", yaxis_title="New leads")
    st.plotly_chart(fig_daily, use_container_width=True)

    # ── Lead source tracking ──
    _render_lead_sources(filtered_leads, filtered_purchases, currency)


def _render_lead_sources(leads, purchases, currency):
    """Show lead breakdown by ad creative / campaign with conversion rates."""
    if "utm_content" not in leads.columns:
        return

    has_utm = leads["utm_content"].notna() & (
        leads["utm_content"].astype(str).str.strip() != ""
    )
    if not has_utm.any():
        return

    st.markdown(section_header("Lead source breakdown"), unsafe_allow_html=True)

    # Group leads by utm_content
    source_leads = (
        leads[has_utm]
        .groupby("utm_content")
        .agg(
            total_leads=("name", "count"),
            converted=("converted", "sum") if "converted" in leads.columns else ("name", "count"),
        )
        .reset_index()
        .sort_values("total_leads", ascending=False)
    )

    # Cross-reference with purchases for revenue per source
    if not purchases.empty and "utm_content" in purchases.columns:
        purchase_by_source = (
            purchases[purchases["utm_content"].notna()]
            .groupby("utm_content")
            .agg(buyers=("name", "count"), revenue=("amount", "sum"))
            .reset_index()
        )
        source_leads = source_leads.merge(
            purchase_by_source, on="utm_content", how="left"
        )
        source_leads["buyers"] = source_leads["buyers"].fillna(0).astype(int)
        source_leads["revenue"] = source_leads["revenue"].fillna(0)
    else:
        source_leads["buyers"] = 0
        source_leads["revenue"] = 0

    if "converted" in source_leads.columns:
        source_leads["conversion_rate"] = (
            source_leads["converted"] / source_leads["total_leads"] * 100
        )
    else:
        source_leads["conversion_rate"] = 0

    # Charts
    left_col, right_col = st.columns(2)
    with left_col:
        fig_source = px.bar(
            source_leads.head(10),
            y="utm_content",
            x="total_leads",
            orientation="h",
            color_discrete_sequence=["#2D6A4F"],
            title="Leads by source (top 10)",
            text="total_leads",
        )
        fig_source.update_traces(marker_cornerradius=4, textposition="outside")
        apply_chart_theme(fig_source, height=400, showlegend=False, yaxis_title="")
        st.plotly_chart(fig_source, use_container_width=True)

    with right_col:
        if source_leads["conversion_rate"].sum() > 0:
            fig_conv = px.bar(
                source_leads.head(10),
                y="utm_content",
                x="conversion_rate",
                orientation="h",
                color_discrete_sequence=["#D4A843"],
                title="Conversion rate by source (%)",
                text=source_leads.head(10)["conversion_rate"].apply(
                    lambda x: f"{x:.1f}%"
                ),
            )
            fig_conv.update_traces(marker_cornerradius=4, textposition="outside")
            apply_chart_theme(fig_conv, height=400, showlegend=False, yaxis_title="")
            st.plotly_chart(fig_conv, use_container_width=True)

    # Detail table
    display = source_leads.copy()
    display.columns = [
        c.replace("utm_content", "Ad Creative")
        .replace("total_leads", "Leads")
        .replace("converted", "Converted")
        .replace("buyers", "Buyers")
        .replace("revenue", "Revenue")
        .replace("conversion_rate", "Conv %")
        for c in display.columns
    ]
    if "Revenue" in display.columns:
        display["Revenue"] = display["Revenue"].apply(lambda x: f"{currency} {x:,.0f}")
    if "Conv %" in display.columns:
        display["Conv %"] = display["Conv %"].apply(lambda x: f"{x:.1f}%")
    st.dataframe(display, use_container_width=True, hide_index=True)
