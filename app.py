import streamlit as st

from utils.styles import inject_styles
from utils.data_loader import get_programs, load_program, build_event_summaries
from tabs import overview, funnel, diagnosis, ad_roi, revenue, objections, trends, sessions, suggestions, chatbot

st.set_page_config(
    page_title="Tree Solutions Analytics",
    page_icon="\U0001F333",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_styles()

# ── Discover programs ──
programs = get_programs()
program_labels = {
    key: (
        f"{info['config'].get('teacher_name', key)} \u2014 "
        f"{info['config'].get('program_name', key)}"
        + (" \u2705" if info["has_data"] else " (no data yet)")
    )
    for key, info in programs.items()
}

# ── Sidebar: program selector ──
with st.sidebar:
    st.markdown("### \U0001F333 Tree Solutions Analytics")
    selected_key = st.selectbox(
        "Select program",
        list(programs.keys()),
        format_func=lambda x: program_labels[x],
    )
    program = programs[selected_key]
    config = program["config"]
    program_dir = program["path"]
    currency = config.get("currency", "MYR")

    st.markdown(f"**{config.get('program_name', '')}**")
    st.markdown(f"Teacher: {config.get('teacher_name', '')}")
    st.markdown(f"Course fee: {currency} {config.get('course_fee_full', 0):,}")

# ── Header ──
st.markdown(
    f'<div class="hdr">'
    f'<h1>\U0001F333 {config.get("program_name", selected_key)}</h1>'
    f'<p>{config.get("teacher_name", "")} &bull; Tree Solutions Analytics Platform</p>'
    f'</div>',
    unsafe_allow_html=True,
)

if not program["has_data"]:
    st.warning(
        f"No data files found for {config.get('program_name', selected_key)}. "
        f"Add leads.csv, purchases.csv, etc. to the programs/{selected_key}/ folder."
    )
    st.info("Check the templates/ folder for blank CSV templates with the correct column format.")
    st.stop()

# ── Load data ──
data = load_program(program_dir)
leads_df = data["leads"]
purchases_df = data["purchases"]
meta_df = data["meta"]
webinars = data["webinars"]
objections_df = data["objections"]
webinar_summary = data["webinar_summary"]
event_summaries = build_event_summaries(webinars)

# ── Sidebar: data stats ──
with st.sidebar:
    st.markdown("---")
    st.markdown("### Data loaded")
    st.markdown(f"**{len(leads_df):,}** leads" if not leads_df.empty else "No leads")
    st.markdown(f"**{len(purchases_df)}** buyers" if not purchases_df.empty else "No purchases")
    st.markdown(f"**{len(webinars)}** Zoom sessions" if webinars else "No Zoom data")
    st.markdown(f"**{len(meta_df)}** ad creatives" if not meta_df.empty else "No ad data")
    st.markdown(
        f"**{len(objections_df)}** objections" if not objections_df.empty else "No objection data"
    )

# ── Tabs ──
tab0, tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8, tab9 = st.tabs(
    ["\U0001F3AF Overview", "\U0001F4CA Funnel", "\U0001F50D Diagnosis", "\U0001F4E2 Ad ROI",
     "\U0001F4B0 Revenue", "\U0001F534 Objections", "\U0001F4C8 Trends", "\U0001F4C5 Sessions",
     "\U0001F4A1 Suggestions", "\U0001F4AC Chatbot"]
)

with tab0:
    overview.render(leads_df, purchases_df, meta_df, event_summaries, objections_df, webinar_summary, config)
with tab1:
    funnel.render(leads_df, purchases_df, config)
with tab2:
    diagnosis.render(event_summaries, config)
with tab3:
    ad_roi.render(meta_df, purchases_df, config)
with tab4:
    revenue.render(purchases_df, config)
with tab5:
    objections.render(objections_df)
with tab6:
    trends.render(event_summaries)
with tab7:
    sessions.render(webinar_summary, config)
with tab8:
    suggestions.render(leads_df, purchases_df, meta_df, event_summaries, objections_df, webinar_summary, config)
with tab9:
    chatbot.render(leads_df, purchases_df, meta_df, event_summaries, objections_df, webinar_summary, config)

st.markdown(
    '<div class="app-footer">Tree Solutions Analytics Platform v1.0</div>',
    unsafe_allow_html=True,
)
