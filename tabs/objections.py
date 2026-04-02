import streamlit as st
import plotly.express as px

from utils.styles import section_header, apply_chart_theme

CATEGORY_COLORS = {
    "Financial Constraint": "#E76F51",
    "Not Ready / Timing": "#D4A843",
    "Spouse Buy-in": "#8B5CF6",
    "Skepticism": "#F97316",
    "Prefers Physical": "#3B82F6",
    "Still Considering": "#6366F1",
    "Went Silent": "#95A5A6",
    "No Response / Ghosted": "#95A5A6",
    "Interested but Stalled": "#40916C",
    "Other": "#6B7280",
}


def render(objections):
    st.markdown(section_header("Failed leads analysis"), unsafe_allow_html=True)

    if objections.empty:
        st.warning("No objection data. Add objections.csv or WhatsApp .txt files.")
        st.info(
            "Use the objections_template.csv in the templates/ folder, "
            "or place WhatsApp chat exports (whatsapp_*.txt) in the program folder."
        )
        return

    # ── Filters ──
    category_col = "category" if "category" in objections.columns else "objection"
    with st.expander("Filters", expanded=False):
        fc1, fc2, fc3 = st.columns(3)
        with fc1:
            category_options = sorted(objections[category_col].dropna().unique().tolist())
            category_filter = st.multiselect(
                "Category", category_options, key="obj_category"
            )
        with fc2:
            if "webinar_date" in objections.columns:
                date_options = sorted(
                    objections["webinar_date"].dropna().unique().tolist()
                )
                date_filter = st.multiselect(
                    "Webinar date", date_options, key="obj_date"
                )
            else:
                date_filter = []
        with fc3:
            source_options = sorted(
                objections["source"].dropna().unique().tolist()
            ) if "source" in objections.columns else []
            source_filter = st.multiselect(
                "Data source", source_options, key="obj_source"
            )

    # Apply filters
    filtered = objections.copy()
    if category_filter:
        filtered = filtered[filtered[category_col].isin(category_filter)]
    if date_filter:
        filtered = filtered[filtered["webinar_date"].isin(date_filter)]
    if source_filter and "source" in filtered.columns:
        filtered = filtered[filtered["source"].isin(source_filter)]

    if filtered.empty:
        st.info("No objections match the selected filters.")
        return

    # Source breakdown indicator
    if "source" in filtered.columns:
        csv_count = (filtered["source"] == "csv").sum()
        wa_count = (filtered["source"] == "whatsapp").sum()
        if wa_count > 0:
            st.markdown(
                f"Showing **{len(filtered)}** objections "
                f"({csv_count} from CSV, {wa_count} from WhatsApp)"
            )

    objection_counts = filtered[category_col].value_counts().reset_index()
    objection_counts.columns = ["Category", "Count"]

    # Bar + pie charts
    left_col, right_col = st.columns(2)
    with left_col:
        fig_bar = px.bar(
            objection_counts.sort_values("Count", ascending=True),
            y="Category", x="Count", orientation="h",
            title="Why leads don't convert",
            color="Category", color_discrete_map=CATEGORY_COLORS,
            text="Count",
        )
        fig_bar.update_traces(textposition="outside", marker_cornerradius=4)
        apply_chart_theme(fig_bar, height=400, showlegend=False)
        st.plotly_chart(fig_bar, use_container_width=True)

    with right_col:
        fig_pie = px.pie(
            objection_counts, values="Count", names="Category",
            color="Category", color_discrete_map=CATEGORY_COLORS,
            title="Distribution",
        )
        apply_chart_theme(fig_pie, height=400)
        st.plotly_chart(fig_pie, use_container_width=True)

    # Detail table
    st.markdown(section_header("Detail view"), unsafe_allow_html=True)
    detail_cols = [
        col
        for col in ["name", "webinar_date", "primary_objection", "category", "source", "notes"]
        if col in filtered.columns
    ]
    if detail_cols:
        st.dataframe(filtered[detail_cols], use_container_width=True, hide_index=True)
