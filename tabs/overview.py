import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

from utils.styles import metric_card, section_header, apply_chart_theme


def render(leads, purchases, meta, event_summaries, objections, webinar_summary, config):
    st.markdown(section_header("Program overview"), unsafe_allow_html=True)

    currency = config.get("currency", "MYR")

    # ── Row 1: Top KPI cards ──
    total_leads = len(leads) if not leads.empty else 0
    total_buyers = len(purchases) if not purchases.empty else 0
    conversion_pct = (
        f"{total_buyers / total_leads * 100:.1f}%" if total_leads > 0 else "0%"
    )
    valid_purchases = (
        purchases[purchases["amount"].notna() & (purchases["amount"] > 0)]
        if not purchases.empty
        else pd.DataFrame()
    )
    total_revenue = valid_purchases["amount"].sum() if not valid_purchases.empty else 0
    total_spend = meta["amount_spent"].sum() if not meta.empty and "amount_spent" in meta.columns else 0
    roas = total_revenue / max(total_spend, 1) if total_spend > 0 else 0

    col1, col2, col3, col4, col5, col6 = st.columns(6)
    col1.markdown(metric_card("Total leads", f"{total_leads:,}"), unsafe_allow_html=True)
    col2.markdown(metric_card("Buyers", f"{total_buyers}"), unsafe_allow_html=True)
    col3.markdown(metric_card("Conversion", conversion_pct), unsafe_allow_html=True)
    col4.markdown(
        metric_card("Revenue", f"{currency} {total_revenue:,.0f}"),
        unsafe_allow_html=True,
    )
    col5.markdown(
        metric_card("Ad spend", f"{currency} {total_spend:,.0f}"),
        unsafe_allow_html=True,
    )
    roas_type = "mc-w" if total_spend > 0 and roas < 2 else ""
    col6.markdown(
        metric_card("ROAS", f"{roas:.1f}x" if total_spend > 0 else "-", "", roas_type),
        unsafe_allow_html=True,
    )

    st.markdown("")

    # ── Row 2: Funnel + Revenue split ──
    left_col, right_col = st.columns(2)

    with left_col:
        total_paid = (
            int(purchases["payment_complete"].sum())
            if not purchases.empty and "payment_complete" in purchases.columns
            else 0
        )
        stages = ["All leads", "Purchased", "Paid"]
        values = [total_leads, total_buyers, total_paid]
        if total_leads > 0:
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
            apply_chart_theme(fig_funnel, height=320, title_text="Lead to sale funnel")
            st.plotly_chart(fig_funnel, use_container_width=True)
        else:
            st.info("No leads data for funnel.")

    with right_col:
        if not valid_purchases.empty:
            collected = valid_purchases[valid_purchases["payment_complete"]]["amount"].sum()
            outstanding = valid_purchases[~valid_purchases["payment_complete"]]["amount"].sum()
            fig_rev = go.Figure()
            fig_rev.add_trace(go.Bar(
                x=["Collected", "Outstanding"],
                y=[collected, outstanding],
                marker=dict(
                    color=["#2D6A4F", "#E76F51"],
                    cornerradius=4,
                ),
                text=[f"{currency} {collected:,.0f}", f"{currency} {outstanding:,.0f}"],
                textposition="outside",
                textfont=dict(size=12),
                hovertemplate="%{x}: %{y:,.0f}<extra></extra>",
                name="",
            ))
            apply_chart_theme(fig_rev, height=320, title_text="Revenue collected vs outstanding")
            st.plotly_chart(fig_rev, use_container_width=True)
        else:
            st.info("No purchase data for revenue split.")

    # ── Row 3: Webinar health + Top objections ──
    left_col, right_col = st.columns(2)

    with left_col:
        if event_summaries:
            events_df = pd.DataFrame(event_summaries)
            avg_watch = events_df["avg_duration"].mean()
            avg_stayed = events_df["stayed_120plus"].mean()
            avg_attendance = events_df["day1_attendees"].mean()

            st.markdown(section_header("Webinar health"), unsafe_allow_html=True)
            mc1, mc2, mc3 = st.columns(3)
            offer_minute = config.get("offer_timing_minutes", 120)
            mc1.markdown(
                metric_card(
                    "Avg watch time",
                    f"{avg_watch:.0f} min",
                    f"Target: {offer_minute}+",
                    "" if avg_watch >= offer_minute else "mc-w",
                ),
                unsafe_allow_html=True,
            )
            mc2.markdown(
                metric_card(
                    "Avg stayed 120+",
                    f"{avg_stayed:.0f}%",
                    "Target: 50%+",
                    "" if avg_stayed >= 50 else "mc-w",
                ),
                unsafe_allow_html=True,
            )
            mc3.markdown(
                metric_card("Avg attendance", f"{avg_attendance:.0f}"),
                unsafe_allow_html=True,
            )
        else:
            st.info("No Zoom data for webinar health metrics.")

    with right_col:
        if not objections.empty:
            st.markdown(section_header("Top objections"), unsafe_allow_html=True)
            category_col = "category" if "category" in objections.columns else "objection"
            top3 = objections[category_col].value_counts().head(3).reset_index()
            top3.columns = ["Category", "Count"]
            fig_obj = px.bar(
                top3.sort_values("Count", ascending=True),
                y="Category", x="Count", orientation="h",
                color_discrete_sequence=["#E76F51"],
                text="Count",
            )
            fig_obj.update_traces(textposition="outside", marker_cornerradius=4)
            apply_chart_theme(fig_obj, height=250, showlegend=False, title_text="Why leads don't convert")
            st.plotly_chart(fig_obj, use_container_width=True)
        else:
            st.info("No objection data available.")

    # ── Row 4: Session trend (if webinar_summary data exists) ──
    if not webinar_summary.empty:
        st.markdown(section_header("Session performance trend"), unsafe_allow_html=True)
        fig_trend = go.Figure()
        fig_trend.add_trace(go.Bar(
            x=webinar_summary["date"], y=webinar_summary["ad_spent"],
            name="Ad Spend",
            marker=dict(color="rgba(45,106,79,0.6)", cornerradius=4),
            yaxis="y",
            hovertemplate="<b>%{x}</b><br>Spend: %{y:,.0f}<extra></extra>",
        ))
        fig_trend.add_trace(go.Scatter(
            x=webinar_summary["date"], y=webinar_summary["roas"],
            name="ROAS",
            mode="lines+markers",
            line=dict(color="#6FCF8D", width=3),
            marker=dict(size=8, color="#6FCF8D", line=dict(width=2, color="#0A0A0A")),
            yaxis="y2",
            hovertemplate="<b>%{x}</b><br>ROAS: %{y:.1f}x<extra></extra>",
        ))
        apply_chart_theme(
            fig_trend, height=350,
            xaxis_title="", xaxis_type="category",
            yaxis=dict(
                title=f"Ad Spend ({currency})",
                gridcolor="#1E1E1E", zerolinecolor="#1E1E1E",
                tickfont=dict(color="#6B7B72"),
            ),
            yaxis2=dict(
                title=dict(text="ROAS", font=dict(color="#A0B0A8")),
                overlaying="y", side="right",
                gridcolor="rgba(0,0,0,0)",
                tickfont=dict(color="#6B7B72"),
            ),
            legend=dict(
                orientation="h", yanchor="bottom", y=1.02,
                xanchor="left", x=0,
                font=dict(color="#A0B0A8", size=11),
            ),
        )
        st.plotly_chart(fig_trend, use_container_width=True)
