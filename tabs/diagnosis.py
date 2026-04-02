import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px

from utils.styles import metric_card, section_header, apply_chart_theme

# Thresholds for conditional coloring
THRESHOLDS = {
    "avg_duration": {"good": 110, "warn": 90},      # minutes
    "stayed_120plus": {"good": 50, "warn": 40},      # %
    "left_30min": {"bad": 20, "warn": 15},            # % (lower is better)
    "retention": {"good": 40, "warn": 30},            # %
}


def _bar_colors(values, metric):
    """Return a list of colors based on threshold for each value."""
    colors = []
    t = THRESHOLDS.get(metric, {})

    for v in values:
        if metric == "left_30min":
            # Inverted: lower is better
            if v >= t.get("bad", 999):
                colors.append("#E76F51")
            elif v >= t.get("warn", 999):
                colors.append("#D4A843")
            else:
                colors.append("#40916C")
        else:
            if v >= t.get("good", 999):
                colors.append("#40916C")
            elif v >= t.get("warn", 0):
                colors.append("#D4A843")
            else:
                colors.append("#E76F51")
    return colors


def _add_trendline(fig, x_vals, y_vals, color="#6FCF8D"):
    """Add a linear trendline to a figure."""
    if len(x_vals) < 3:
        return
    x_numeric = list(range(len(x_vals)))
    z = np.polyfit(x_numeric, y_vals, 1)
    trend_y = np.polyval(z, x_numeric)
    fig.add_trace(go.Scatter(
        x=x_vals, y=trend_y,
        mode="lines",
        line=dict(color=color, width=2, dash="dot"),
        name="Trend",
        showlegend=False,
        hovertemplate="Trend: %{y:.0f}<extra></extra>",
    ))


def _add_threshold_line(fig, value, label, color="#E76F51"):
    """Add a horizontal threshold/benchmark line."""
    fig.add_hline(
        y=value, line_dash="dash", line_color=color,
        annotation_text=label,
        annotation_position="top left",
        annotation_font=dict(size=11, color=color),
    )


def render(event_summaries, config):
    st.markdown(section_header("Webinar engagement diagnosis"), unsafe_allow_html=True)

    if not event_summaries:
        st.warning("No Zoom participant data. Add participant CSVs to zoom_participants/ folder.")
        return

    events_df = pd.DataFrame(event_summaries)
    offer_minute = config.get("offer_timing_minutes", 120)

    # Short date labels (e.g. "Nov 30", "Dec 14") — no year
    events_df["short_label"] = pd.to_datetime(events_df["label"]).dt.strftime("%b %d")

    # Compute derived fields
    events_df["at_offer"] = (
        events_df["day1_attendees"] * events_df["stayed_120plus"] / 100
    ).astype(int)

    # ── Filters ──
    with st.expander("Filters", expanded=False):
        event_options = sorted(events_df["label"].unique().tolist())
        event_filter = st.multiselect(
            "Webinar dates", event_options, key="diag_events"
        )

    if event_filter:
        events_df = events_df[events_df["label"].isin(event_filter)]

    if events_df.empty:
        st.info("No events match the selected filters.")
        return

    # ── KPI summary cards ──
    avg_watch = events_df["avg_duration"].mean()
    avg_stayed = events_df["stayed_120plus"].mean()
    avg_dropoff = events_df["left_30min"].mean()
    avg_attendees = events_df["day1_attendees"].mean()
    best_session = events_df.loc[events_df["stayed_120plus"].idxmax()]
    worst_session = events_df.loc[events_df["stayed_120plus"].idxmin()]

    col1, col2, col3, col4 = st.columns(4)
    col1.markdown(
        metric_card(
            "Avg watch time",
            f"{avg_watch:.0f} min",
            f"Target: {offer_minute}+ min",
            "" if avg_watch >= offer_minute else "mc-w",
        ),
        unsafe_allow_html=True,
    )
    col2.markdown(
        metric_card(
            "Avg stayed 120+",
            f"{avg_stayed:.0f}%",
            f"Target: 50%+",
            "" if avg_stayed >= 50 else "mc-w",
        ),
        unsafe_allow_html=True,
    )
    col3.markdown(
        metric_card(
            "Best session",
            f"{best_session['stayed_120plus']:.0f}%",
            best_session["label"],
        ),
        unsafe_allow_html=True,
    )
    worst_type = "mc-d" if worst_session["stayed_120plus"] < 40 else "mc-w"
    col4.markdown(
        metric_card(
            "Worst session",
            f"{worst_session['stayed_120plus']:.0f}%",
            worst_session["label"],
            worst_type,
        ),
        unsafe_allow_html=True,
    )

    st.markdown("")

    # ── 1. Avg watch time — conditional bars + trendline + threshold ──
    left_col, right_col = st.columns(2)
    with left_col:
        colors = _bar_colors(events_df["avg_duration"].tolist(), "avg_duration")
        fig_duration = go.Figure()
        fig_duration.add_trace(go.Bar(
            x=events_df["short_label"], y=events_df["avg_duration"],
            marker=dict(color=colors, cornerradius=4),
            text=events_df["avg_duration"].apply(lambda x: f"{x:.0f}m"),
            textposition="outside",
            textfont=dict(size=11),
            hovertemplate="<b>%{x}</b><br>Avg: %{y:.0f} min<extra></extra>",
            name="",
        ))
        _add_threshold_line(fig_duration, offer_minute, f"Offer ~{offer_minute}min")
        _add_threshold_line(fig_duration, THRESHOLDS["avg_duration"]["good"], "Good (110m)", "#40916C")
        _add_trendline(fig_duration, events_df["short_label"].tolist(), events_df["avg_duration"].tolist())
        apply_chart_theme(
            fig_duration, height=400,
            title_text="Avg watch time (Day 1)",
            xaxis_title="", yaxis_title="Minutes",
            xaxis_type="category",
        )
        st.plotly_chart(fig_duration, use_container_width=True)

    # ── 2. % stayed 120+ — conditional bars + trendline + threshold ──
    with right_col:
        colors = _bar_colors(events_df["stayed_120plus"].tolist(), "stayed_120plus")
        fig_stayed = go.Figure()
        fig_stayed.add_trace(go.Bar(
            x=events_df["short_label"], y=events_df["stayed_120plus"],
            marker=dict(color=colors, cornerradius=4),
            text=events_df["stayed_120plus"].apply(lambda x: f"{x:.0f}%"),
            textposition="outside",
            textfont=dict(size=11),
            hovertemplate="<b>%{x}</b><br>Stayed 120+: %{y:.0f}%<extra></extra>",
            name="",
        ))
        _add_threshold_line(fig_stayed, THRESHOLDS["stayed_120plus"]["good"], "Target 50%", "#40916C")
        _add_threshold_line(fig_stayed, THRESHOLDS["stayed_120plus"]["warn"], "Warning 40%", "#D4A843")
        _add_trendline(fig_stayed, events_df["short_label"].tolist(), events_df["stayed_120plus"].tolist())
        apply_chart_theme(
            fig_stayed, height=400,
            title_text="% stayed 120+ min",
            xaxis_title="", yaxis_title="%",
            xaxis_type="category",
        )
        st.plotly_chart(fig_stayed, use_container_width=True)

    # ── 3. Day 1 attendees — conditional bars + trendline ──
    left_col, right_col = st.columns(2)
    with left_col:
        median_attendees = events_df["day1_attendees"].median()
        att_colors = [
            "#40916C" if v >= median_attendees else "#D4A843"
            for v in events_df["day1_attendees"]
        ]
        fig_attendees = go.Figure()
        fig_attendees.add_trace(go.Bar(
            x=events_df["short_label"], y=events_df["day1_attendees"],
            marker=dict(color=att_colors, cornerradius=4),
            text=events_df["day1_attendees"],
            textposition="outside",
            textfont=dict(size=11),
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Attendees: %{y}<br>"
                f"<extra></extra>"
            ),
            customdata=events_df[["avg_duration", "stayed_120plus", "at_offer"]].values,
            name="",
        ))
        fig_attendees.update_traces(
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Attendees: %{y}<br>"
                "Avg duration: %{customdata[0]:.0f}m<br>"
                "Stayed 120+: %{customdata[1]:.0f}%<br>"
                "At offer: %{customdata[2]}<extra></extra>"
            ),
        )
        _add_threshold_line(fig_attendees, median_attendees, f"Median ({median_attendees:.0f})", "#6FCF8D")
        _add_trendline(fig_attendees, events_df["short_label"].tolist(), events_df["day1_attendees"].tolist())
        apply_chart_theme(
            fig_attendees, height=400,
            title_text="Day 1 attendees",
            xaxis_title="", yaxis_title="",
            xaxis_type="category",
        )
        st.plotly_chart(fig_attendees, use_container_width=True)

    # ── 4. Early drop-off — area chart + threshold ──
    with right_col:
        dropoff_colors = _bar_colors(events_df["left_30min"].tolist(), "left_30min")
        fig_dropoff = go.Figure()
        # Area fill
        fig_dropoff.add_trace(go.Scatter(
            x=events_df["short_label"], y=events_df["left_30min"],
            mode="lines+markers+text",
            fill="tozeroy",
            fillcolor="rgba(231,111,81,0.15)",
            line=dict(color="#E76F51", width=2.5),
            marker=dict(size=10, color=dropoff_colors, line=dict(width=2, color="#0A0A0A")),
            text=events_df["left_30min"].apply(lambda x: f"{x:.0f}%"),
            textposition="top center",
            textfont=dict(size=11, color="#E0E0E0"),
            hovertemplate="<b>%{x}</b><br>Left <30m: %{y:.0f}%<extra></extra>",
            name="",
        ))
        _add_threshold_line(fig_dropoff, THRESHOLDS["left_30min"]["warn"], "Warning 15%", "#D4A843")
        _add_threshold_line(fig_dropoff, THRESHOLDS["left_30min"]["bad"], "Bad 20%", "#E76F51")
        _add_trendline(fig_dropoff, events_df["short_label"].tolist(), events_df["left_30min"].tolist(), "#D4A843")
        apply_chart_theme(
            fig_dropoff, height=400,
            title_text="% left within 30 min",
            xaxis_title="", yaxis_title="%",
            xaxis_type="category",
        )
        st.plotly_chart(fig_dropoff, use_container_width=True)

    # ── 5. Combined overlay: Attendance + Engagement on dual axis ──
    st.markdown(section_header("Attendance vs engagement correlation"), unsafe_allow_html=True)
    fig_combined = go.Figure()

    # Bars for attendance
    fig_combined.add_trace(go.Bar(
        x=events_df["short_label"], y=events_df["day1_attendees"],
        name="Day 1 attendees",
        marker=dict(color="rgba(45,106,79,0.6)", cornerradius=4),
        yaxis="y",
        hovertemplate="Attendees: %{y}<extra></extra>",
    ))

    # Line for stayed 120+
    fig_combined.add_trace(go.Scatter(
        x=events_df["short_label"], y=events_df["stayed_120plus"],
        name="% stayed 120+",
        mode="lines+markers",
        line=dict(color="#6FCF8D", width=3),
        marker=dict(size=8, color="#6FCF8D", line=dict(width=2, color="#0A0A0A")),
        yaxis="y2",
        hovertemplate="Stayed 120+: %{y:.0f}%<extra></extra>",
    ))

    # Line for avg duration
    fig_combined.add_trace(go.Scatter(
        x=events_df["short_label"], y=events_df["avg_duration"],
        name="Avg duration (min)",
        mode="lines+markers",
        line=dict(color="#D4A843", width=2, dash="dot"),
        marker=dict(size=6, color="#D4A843"),
        yaxis="y2",
        hovertemplate="Avg duration: %{y:.0f}m<extra></extra>",
    ))

    apply_chart_theme(
        fig_combined, height=420,
        title_text="Are bigger webinars less engaged?",
        xaxis_title="", xaxis_type="category",
        yaxis=dict(
            title="Attendees",
            gridcolor="#1E1E1E", zerolinecolor="#1E1E1E",
            tickfont=dict(color="#6B7B72"),
        ),
        yaxis2=dict(
            title=dict(text="% / Minutes", font=dict(color="#A0B0A8")),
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
    st.plotly_chart(fig_combined, use_container_width=True)

    # ── 6. Day 1 to Day 2 retention ──
    events_with_day2 = events_df[events_df["day2_attendees"] > 0]
    if len(events_with_day2) > 0:
        st.markdown(section_header("Day 1 to Day 2 return rate"), unsafe_allow_html=True)
        ret_colors = _bar_colors(events_with_day2["retention"].tolist(), "retention")
        fig_retention = go.Figure()
        fig_retention.add_trace(go.Bar(
            x=events_with_day2["short_label"],
            y=events_with_day2["retention"],
            marker=dict(color=ret_colors, cornerradius=4),
            text=events_with_day2["retention"].apply(lambda x: f"{x:.0f}%"),
            textposition="outside",
            textfont=dict(size=11),
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Retention: %{y:.0f}%<br>"
                "<extra></extra>"
            ),
            customdata=events_with_day2[["day1_attendees", "day2_attendees"]].values,
            name="",
        ))
        fig_retention.update_traces(
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Retention: %{y:.0f}%<br>"
                "Day 1: %{customdata[0]}<br>"
                "Day 2: %{customdata[1]}<extra></extra>"
            ),
        )
        _add_threshold_line(fig_retention, THRESHOLDS["retention"]["good"], "Target 40%", "#40916C")
        _add_trendline(
            fig_retention,
            events_with_day2["short_label"].tolist(),
            events_with_day2["retention"].tolist(),
        )
        apply_chart_theme(
            fig_retention, height=360,
            title_text="% returned for Day 2",
            xaxis_title="", yaxis_title="%",
            xaxis_type="category",
        )
        st.plotly_chart(fig_retention, use_container_width=True)

    # ── 7. Estimated audience at offer time ──
    st.markdown(section_header("Estimated audience at offer time"), unsafe_allow_html=True)
    median_offer = events_df["at_offer"].median()
    offer_colors = [
        "#40916C" if v >= median_offer else "#E76F51"
        for v in events_df["at_offer"]
    ]
    fig_offer = go.Figure()
    fig_offer.add_trace(go.Bar(
        x=events_df["short_label"], y=events_df["at_offer"],
        marker=dict(color=offer_colors, cornerradius=4),
        text=events_df["at_offer"],
        textposition="outside",
        textfont=dict(size=11),
        hovertemplate=(
            "<b>%{x}</b><br>"
            "At offer: %{y} people<br>"
            "<extra></extra>"
        ),
        customdata=events_df[["day1_attendees", "stayed_120plus"]].values,
        name="",
    ))
    fig_offer.update_traces(
        hovertemplate=(
            "<b>%{x}</b><br>"
            "At offer: %{y} people<br>"
            "Day 1: %{customdata[0]} attendees<br>"
            "Stayed 120+: %{customdata[1]:.0f}%<extra></extra>"
        ),
    )
    _add_threshold_line(fig_offer, median_offer, f"Median ({median_offer:.0f})", "#6FCF8D")
    _add_trendline(fig_offer, events_df["short_label"].tolist(), events_df["at_offer"].tolist())
    apply_chart_theme(
        fig_offer, height=400,
        title_text=f"People present at ~{offer_minute} min",
        xaxis_title="", yaxis_title="People",
        xaxis_type="category",
    )
    st.plotly_chart(fig_offer, use_container_width=True)

    # ── 8. Session detail table (click-equivalent) ──
    st.markdown(section_header("Session detail breakdown"), unsafe_allow_html=True)
    detail = events_df.copy()
    detail["Avg Duration"] = detail["avg_duration"].apply(lambda x: f"{x:.0f} min")
    detail["Stayed 120+"] = detail["stayed_120plus"].apply(lambda x: f"{x:.0f}%")
    detail["Left <30m"] = detail["left_30min"].apply(lambda x: f"{x:.0f}%")
    detail["At Offer"] = detail["at_offer"]
    detail["D2 Return"] = detail["retention"].apply(
        lambda x: f"{x:.0f}%" if x > 0 else "\u2014"
    )
    detail["Bounced"] = detail["waiting_bounced"]

    display_cols = [
        "label", "day1_attendees", "Avg Duration", "Stayed 120+",
        "Left <30m", "At Offer", "day2_attendees", "D2 Return", "Bounced",
    ]
    col_names = {
        "label": "Date", "day1_attendees": "Day 1",
        "day2_attendees": "Day 2",
    }
    st.dataframe(
        detail[display_cols].rename(columns=col_names),
        use_container_width=True,
        hide_index=True,
    )
