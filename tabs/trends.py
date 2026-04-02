import streamlit as st
import pandas as pd
import plotly.express as px

from utils.styles import section_header, apply_chart_theme


def render(event_summaries):
    st.markdown(section_header("Webinar history"), unsafe_allow_html=True)

    if not event_summaries:
        st.warning("No Zoom data available.")
        return

    events_df = pd.DataFrame(event_summaries)

    # ── Filters ──
    with st.expander("Filters", expanded=False):
        event_options = sorted(events_df["label"].unique().tolist())
        event_filter = st.multiselect(
            "Webinar dates", event_options, key="trends_events"
        )

    if event_filter:
        events_df = events_df[events_df["label"].isin(event_filter)]

    if events_df.empty:
        st.info("No events match the selected filters.")
        return

    # Summary table
    display_df = events_df.copy()
    display_df["Avg Duration"] = display_df["avg_duration"].apply(lambda x: f"{x:.0f} min")
    display_df["120+ min"] = display_df["stayed_120plus"].apply(lambda x: f"{x:.0f}%")
    display_df["Left <30m"] = display_df["left_30min"].apply(lambda x: f"{x:.0f}%")
    display_df["D2 Return"] = display_df["retention"].apply(
        lambda x: f"{x:.0f}%" if x > 0 else "\u2014"
    )
    st.dataframe(
        display_df[
            ["label", "day1_attendees", "Avg Duration", "120+ min", "Left <30m",
             "day2_attendees", "D2 Return"]
        ].rename(columns={"label": "Date", "day1_attendees": "Day 1", "day2_attendees": "Day 2"}),
        use_container_width=True,
        hide_index=True,
    )

    # Attendance vs engagement scatter
    events_df["at_offer"] = (
        events_df["day1_attendees"] * events_df["stayed_120plus"] / 100
    ).astype(int)

    st.markdown(section_header("Attendance vs engagement"), unsafe_allow_html=True)
    fig_scatter = px.scatter(
        events_df, x="day1_attendees", y="avg_duration",
        text="label", size="at_offer", color="stayed_120plus",
        color_continuous_scale=["#E76F51", "#40916C"],
        title="Bubble = people at offer. Color = % staying 120+",
    )
    fig_scatter.update_traces(textposition="top center", textfont_size=10)
    apply_chart_theme(
        fig_scatter, height=420,
        xaxis_title="Day 1 attendees", yaxis_title="Avg duration (min)",
    )
    st.plotly_chart(fig_scatter, use_container_width=True)
