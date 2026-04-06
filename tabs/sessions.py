import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from utils.styles import metric_card, section_header, apply_chart_theme

# ── Metric configuration ──
METRICS = {
    "D1 Show-up Rate": {"col": "day1_show_up_rate", "type": "rate", "color": "#2D6A4F", "dash": "solid", "suffix": "%"},
    "D2 Show-up Rate": {"col": "day2_show_up_rate", "type": "rate", "color": "#D4A843", "dash": "dot", "suffix": "%"},
    "D1 Closing Rate": {"col": "day1_closing_rate", "type": "rate", "color": "#E76F51", "dash": "solid", "suffix": "%"},
    "D2 Closing Rate": {"col": "day2_closing_rate", "type": "rate", "color": "#40916C", "dash": "dot", "suffix": "%"},
    "Opt-ins":         {"col": "opt_in",            "type": "count",  "color": "#2D6A4F", "mode": "bar", "suffix": ""},
    "D1 Purchases":    {"col": "day1_purchases",    "type": "count",  "color": "#3B82F6", "mode": "bar", "suffix": ""},
    "D2 Purchases":    {"col": "day2_purchases",    "type": "count",  "color": "#8B5CF6", "mode": "bar", "suffix": ""},
    "Ad Spend":        {"col": "ad_spent",          "type": "amount", "color": "rgba(45,106,79,0.6)", "mode": "bar", "suffix": ""},
    "ROAS":            {"col": "roas",              "type": "ratio",  "color": "#6FCF8D", "dash": "solid", "suffix": "x"},
}

RATE_TYPES = {"rate"}
NON_RATE_TYPES = {"count", "amount", "ratio"}


def _format_value(val, cfg):
    if not pd.notna(val):
        return ""
    suffix = cfg["suffix"]
    if suffix == "%":
        return f"{val:.1f}%"
    if suffix == "x":
        return f"{val:.1f}x"
    if cfg["type"] == "amount":
        return f"{int(val):,}"
    return f"{int(val)}"


def render(webinar_summary, config):
    st.markdown(section_header("Session-by-session performance"), unsafe_allow_html=True)

    if webinar_summary.empty:
        st.warning("No webinar summary data. Add webinar_summary.csv to this program folder.")
        return

    df = webinar_summary.copy()
    currency = config.get("currency", "MYR")

    # ── KPI cards ──
    total_sessions = len(df)
    avg_show_up = df["day1_show_up_rate"].mean()
    avg_closing = df["day1_closing_rate"].mean()
    avg_roas = df["roas"].mean()

    col1, col2, col3, col4 = st.columns(4)
    col1.markdown(
        metric_card("Total sessions", f"{total_sessions}"),
        unsafe_allow_html=True,
    )
    col2.markdown(
        metric_card("Avg show-up rate", f"{avg_show_up:.1f}%"),
        unsafe_allow_html=True,
    )
    col3.markdown(
        metric_card("Avg closing rate", f"{avg_closing:.1f}%"),
        unsafe_allow_html=True,
    )
    roas_type = "mc-w" if avg_roas < 3 else ""
    col4.markdown(
        metric_card("Avg ROAS", f"{avg_roas:.1f}x", "", roas_type),
        unsafe_allow_html=True,
    )

    st.markdown("")

    # ── Metric selector ──
    st.markdown(section_header("Session metrics explorer"), unsafe_allow_html=True)

    default_metrics = ["D1 Show-up Rate", "D2 Show-up Rate", "D1 Closing Rate", "D2 Closing Rate"]
    selected = st.multiselect(
        "Choose metrics to display",
        options=list(METRICS.keys()),
        default=default_metrics,
    )

    if not selected:
        st.info("Select at least one metric above to display the chart.")
    else:
        # ── Determine axis layout ──
        has_rate = any(METRICS[m]["type"] in RATE_TYPES for m in selected)
        has_non_rate = any(METRICS[m]["type"] in NON_RATE_TYPES for m in selected)
        use_dual = has_rate and has_non_rate

        fig = go.Figure()
        dates = df["date"]

        for name in selected:
            cfg = METRICS[name]
            col = cfg["col"]
            values = df[col]
            text_vals = [_format_value(v, cfg) for v in values]

            # Decide which y-axis
            if use_dual:
                yaxis = "y" if cfg["type"] in RATE_TYPES else "y2"
            else:
                yaxis = "y"

            is_bar = cfg.get("mode") == "bar"

            if is_bar:
                fig.add_trace(go.Bar(
                    x=dates, y=values,
                    name=name,
                    marker=dict(color=cfg["color"], cornerradius=4),
                    text=text_vals,
                    textposition="outside",
                    textfont=dict(size=10),
                    yaxis=yaxis,
                    hovertemplate=f"<b>%{{x}}</b><br>{name}: %{{y:,.1f}}{cfg['suffix']}<extra></extra>",
                ))
            else:
                fig.add_trace(go.Scatter(
                    x=dates, y=values,
                    name=name,
                    mode="lines+markers+text",
                    line=dict(color=cfg["color"], width=2.5, dash=cfg.get("dash", "solid")),
                    marker=dict(size=7, color=cfg["color"], line=dict(width=1.5, color="#0A0A0A")),
                    text=text_vals,
                    textposition="top center",
                    textfont=dict(size=9, color=cfg["color"]),
                    yaxis=yaxis,
                    hovertemplate=f"<b>%{{x}}</b><br>{name}: %{{y:.1f}}{cfg['suffix']}<extra></extra>",
                ))

            # ── Average baseline ──
            avg_val = values.mean()
            if pd.notna(avg_val):
                baseline_color = cfg["color"]
                # Make baseline semi-transparent
                if baseline_color.startswith("rgba"):
                    # Already rgba, just change alpha
                    baseline_color = baseline_color.rsplit(",", 1)[0] + ",0.4)"
                elif baseline_color.startswith("#"):
                    r = int(baseline_color[1:3], 16)
                    g = int(baseline_color[3:5], 16)
                    b = int(baseline_color[5:7], 16)
                    baseline_color = f"rgba({r},{g},{b},0.4)"

                fig.add_trace(go.Scatter(
                    x=[dates.iloc[0], dates.iloc[-1]],
                    y=[avg_val, avg_val],
                    mode="lines",
                    line=dict(color=baseline_color, width=1.5, dash="dash"),
                    showlegend=False,
                    yaxis=yaxis,
                    hoverinfo="skip",
                ))

                # Annotation for baseline
                fig.add_annotation(
                    x=dates.iloc[-1],
                    y=avg_val,
                    text=f"Avg: {_format_value(avg_val, cfg)}",
                    showarrow=False,
                    xanchor="left",
                    xshift=8,
                    font=dict(size=9, color=baseline_color.replace("0.4)", "0.7)") if "rgba" in baseline_color else cfg["color"]),
                    yref="y2" if (use_dual and cfg["type"] in NON_RATE_TYPES) else "y",
                )

        # ── Layout ──
        layout_kwargs = dict(
            height=500,
            xaxis_title="",
            xaxis_type="category",
            legend=dict(
                orientation="h", yanchor="bottom", y=1.02,
                xanchor="left", x=0,
                font=dict(color="#A0B0A8", size=11),
            ),
            barmode="group",
        )

        if use_dual:
            layout_kwargs["yaxis"] = dict(
                title="%",
                gridcolor="#1E1E1E", zerolinecolor="#1E1E1E",
                tickfont=dict(color="#6B7B72"),
            )
            layout_kwargs["yaxis2"] = dict(
                title=dict(text="Value", font=dict(color="#A0B0A8")),
                overlaying="y", side="right",
                gridcolor="rgba(0,0,0,0)",
                tickfont=dict(color="#6B7B72"),
            )
        elif has_rate:
            layout_kwargs["yaxis_title"] = "%"
        else:
            layout_kwargs["yaxis_title"] = "Value"

        # Extra right margin for baseline annotations
        layout_kwargs["margin"] = dict(l=40, r=80, t=50, b=40)

        apply_chart_theme(fig, **layout_kwargs)
        st.plotly_chart(fig, use_container_width=True)

    # ── Summary table ──
    st.markdown(section_header("Session detail"), unsafe_allow_html=True)
    display = df.copy()

    def fmt_int(x):
        return f"{int(x):,}" if pd.notna(x) else "-"

    def fmt_pct(x):
        return f"{x:.1f}%" if pd.notna(x) else "-"

    display["Opt In"] = display["opt_in"].apply(fmt_int)
    display["D1 Show Up"] = display["day1_show_up"].apply(fmt_int)
    display["D2 Show Up"] = display["day2_show_up"].apply(fmt_int)
    display["D1 Rate"] = display["day1_show_up_rate"].apply(fmt_pct)
    display["D2 Rate"] = display["day2_show_up_rate"].apply(fmt_pct)
    display["Purchases"] = display["total_purchases"].apply(fmt_int)
    display["D1 Close %"] = display["day1_closing_rate"].apply(fmt_pct)
    display["D2 Close %"] = display["day2_closing_rate"].apply(fmt_pct)
    display["Ad Spend"] = display["ad_spent"].apply(
        lambda x: f"{currency} {int(x):,}" if pd.notna(x) else "-"
    )
    display["ROAS"] = display["roas"].apply(lambda x: f"{x:.1f}x" if pd.notna(x) else "-")

    st.dataframe(
        display[["date", "session_type", "Opt In", "D1 Show Up", "D2 Show Up",
                 "D1 Rate", "D2 Rate", "Purchases", "D1 Close %", "D2 Close %",
                 "Ad Spend", "ROAS"]].rename(
            columns={"date": "Date", "session_type": "Type"}
        ),
        use_container_width=True,
        hide_index=True,
    )
