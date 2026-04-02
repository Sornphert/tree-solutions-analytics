import streamlit as st

APP_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Fraunces:wght@600;700&display=swap');

/* ── Global ── */
.stApp {
    font-family: 'DM Sans', sans-serif;
    background: #0A0A0A;
    color: #E0E0E0;
}
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
.stApp header {background: transparent !important;}

/* Force text colors throughout */
.stApp .stMarkdown, .stApp .stMarkdown p, .stApp .stMarkdown li,
.stApp .stMarkdown span, .stApp label, .stApp .stText {
    color: #E0E0E0 !important;
}
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6 {
    color: #F0F0F0 !important;
}

/* ── Sidebar ── */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0F1F17 0%, #0A1610 100%);
    border-right: 1px solid #1A2F22;
}
section[data-testid="stSidebar"] * {
    color: #A8C4B0 !important;
}
section[data-testid="stSidebar"] .stSelectbox label {
    color: #78A085 !important;
}
section[data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] {
    background: #141E18;
    border-radius: 8px;
    border: 1px solid #1F3327;
    color: #D0E0D6 !important;
}
section[data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] * {
    color: #D0E0D6 !important;
}
section[data-testid="stSidebar"] hr {
    border-color: rgba(255,255,255,0.08) !important;
}
section[data-testid="stSidebar"] .stMarkdown h3 {
    color: #6FCF8D !important;
    font-family: 'Fraunces', serif;
    font-weight: 700;
}

/* ── Header banner ── */
.hdr {
    background: linear-gradient(135deg, #0F2318 0%, #163024 50%, #1A3D2C 100%);
    padding: 2.2rem 2.5rem;
    border-radius: 16px;
    margin-bottom: 1.5rem;
    color: #E8F5EC;
    border: 1px solid #1F3B2A;
    box-shadow: 0 4px 24px rgba(0,0,0,0.5);
}
.hdr h1 {
    font-family: 'Fraunces', serif;
    font-size: 2rem;
    margin: 0;
    font-weight: 700;
    letter-spacing: -0.01em;
    color: #6FCF8D !important;
}
.hdr p {
    opacity: 0.7;
    margin: 0.4rem 0 0 0;
    font-size: 0.95rem;
    color: #A8C4B0 !important;
}

/* ── Tabs ── */
.stTabs [data-baseweb="tab-list"] {
    background: #111111;
    border-radius: 12px;
    padding: 0.3rem;
    gap: 0.25rem;
    box-shadow: 0 1px 6px rgba(0,0,0,0.3);
    border: 1px solid #1E1E1E;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 8px;
    padding: 0.6rem 1.2rem;
    font-weight: 600;
    font-size: 0.85rem;
    color: #707070 !important;
    border: none;
    background: transparent;
    transition: all 0.2s ease;
}
.stTabs [data-baseweb="tab"]:hover {
    background: #1A2F22;
    color: #6FCF8D !important;
}
.stTabs [aria-selected="true"] {
    background: #1B4332 !important;
    color: #6FCF8D !important;
    border: none !important;
    box-shadow: 0 2px 10px rgba(27,67,50,0.5);
}
.stTabs [data-baseweb="tab-highlight"] {
    display: none;
}
.stTabs [data-baseweb="tab-border"] {
    display: none;
}

/* ── Metric cards ── */
.mc {
    background: #111111;
    border-radius: 12px;
    padding: 1.3rem 1.5rem;
    box-shadow: 0 2px 12px rgba(0,0,0,0.3);
    border-left: 4px solid #2D6A4F;
    border-top: 1px solid #1E1E1E;
    border-right: 1px solid #1E1E1E;
    border-bottom: 1px solid #1E1E1E;
    transition: transform 0.15s ease, box-shadow 0.15s ease;
}
.mc:hover {
    transform: translateY(-2px);
    box-shadow: 0 6px 20px rgba(0,0,0,0.5);
    border-color: #2A2A2A;
    border-left-color: #2D6A4F;
}
.mc-d { border-left-color: #E76F51; }
.mc-d:hover { border-left-color: #E76F51; }
.mc-w { border-left-color: #D4A843; }
.mc-w:hover { border-left-color: #D4A843; }
.mc .l {
    font-size: 0.68rem;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    color: #6B7B72 !important;
    font-weight: 600;
    margin-bottom: 4px;
}
.mc .v {
    font-size: 1.8rem;
    font-weight: 700;
    color: #6FCF8D !important;
    line-height: 1.1;
}
.mc-d .v { color: #E76F51 !important; }
.mc-w .v { color: #D4A843 !important; }
.mc .s {
    font-size: 0.78rem;
    color: #5A6B62 !important;
    margin-top: 4px;
}

/* ── Section headers ── */
.sh {
    font-family: 'Fraunces', serif;
    font-size: 1.3rem;
    color: #6FCF8D !important;
    margin: 2rem 0 1rem 0;
    padding-bottom: 0.5rem;
    border-bottom: 2px solid #1A2F22;
    font-weight: 600;
}

/* ── Chart containers ── */
.chart-card {
    background: #111111;
    border-radius: 12px;
    padding: 1rem 1.2rem 0.5rem 1.2rem;
    box-shadow: 0 1px 8px rgba(0,0,0,0.3);
    margin-bottom: 1rem;
    border: 1px solid #1E1E1E;
}

/* ── Dataframe / table styling ── */
.stDataFrame {
    border-radius: 12px;
    overflow: hidden;
    box-shadow: 0 1px 8px rgba(0,0,0,0.3);
    border: 1px solid #1E1E1E;
}

/* ── Progress bars ── */
.stProgress > div > div > div {
    background: linear-gradient(90deg, #2D6A4F, #40916C) !important;
    border-radius: 8px;
}
.stProgress > div > div {
    background: #1E1E1E !important;
    border-radius: 8px;
}

/* ── Alerts ── */
.ad { padding: 1rem 1.2rem; border-radius: 8px; margin: 0.8rem 0; font-size: 0.88rem; line-height: 1.6; border-left: 4px solid; }
.ad-r { background: #1E0E09; border-color: #E76F51; color: #F0A08A; }
.ad-g { background: #0A1E10; border-color: #40916C; color: #A8DFC0; }
.ad-y { background: #1E1A0A; border-color: #D4A843; color: #E8D090; }
.ad-b { background: #0A141E; border-color: #3B82F6; color: #90B8F0; }

/* ── Streamlit native overrides for dark mode ── */
.stAlert, div[data-testid="stAlert"] {
    background: #141414 !important;
    border: 1px solid #1E1E1E !important;
    color: #D0D0D0 !important;
}
div[data-testid="stAlert"] p {
    color: #D0D0D0 !important;
}
.stSelectbox div[data-baseweb="select"],
.stMultiSelect div[data-baseweb="select"] {
    background: #141414;
    border: 1px solid #2A2A2A;
    color: #E0E0E0;
}
div[data-baseweb="popover"] ul {
    background: #1A1A1A !important;
}
div[data-baseweb="popover"] li {
    color: #E0E0E0 !important;
}
div[data-baseweb="popover"] li:hover {
    background: #1A2F22 !important;
}

/* ── Filter expanders ── */
.streamlit-expanderHeader {
    background: #141414 !important;
    border: 1px solid #1E1E1E !important;
    border-radius: 8px !important;
    color: #A0B0A8 !important;
    font-weight: 600;
}
.streamlit-expanderContent {
    background: #111111 !important;
    border: 1px solid #1E1E1E !important;
    border-top: none !important;
    border-radius: 0 0 8px 8px !important;
}
div[data-testid="stExpander"] {
    background: transparent;
    border: none;
    margin-bottom: 1rem;
}
div[data-testid="stExpander"] summary {
    color: #A0B0A8 !important;
}
div[data-testid="stExpander"] details {
    background: #111111;
    border: 1px solid #1E1E1E;
    border-radius: 8px;
}

/* ── Date input ── */
.stDateInput input {
    background: #141414 !important;
    border: 1px solid #2A2A2A !important;
    color: #E0E0E0 !important;
    border-radius: 6px;
}
.stDateInput label {
    color: #8B9A92 !important;
}

/* ── Multiselect ── */
.stMultiSelect div[data-baseweb="select"] {
    background: #141414 !important;
    border: 1px solid #2A2A2A !important;
    border-radius: 6px;
}
.stMultiSelect span[data-baseweb="tag"] {
    background: #1A2F22 !important;
    color: #6FCF8D !important;
    border-radius: 4px;
}

/* ── Footer ── */
.app-footer {
    text-align: center;
    color: #4A5A52 !important;
    font-size: 0.8rem;
    padding: 2rem 0 1rem 0;
    border-top: 1px solid #1E1E1E;
    margin-top: 2rem;
}
</style>
"""

# Shared plotly chart layout defaults
CHART_THEME = dict(
    font=dict(family="DM Sans", color="#A0B0A8"),
    plot_bgcolor="rgba(0,0,0,0)",
    paper_bgcolor="rgba(0,0,0,0)",
    margin=dict(l=40, r=20, t=50, b=40),
    title_font=dict(family="DM Sans", size=14, color="#6FCF8D"),
    xaxis=dict(gridcolor="#1E1E1E", zerolinecolor="#1E1E1E", tickfont=dict(color="#6B7B72")),
    yaxis=dict(gridcolor="#1E1E1E", zerolinecolor="#1E1E1E", tickfont=dict(color="#6B7B72")),
    colorway=["#2D6A4F", "#D4A843", "#E76F51", "#40916C", "#3B82F6", "#8B5CF6", "#6366F1"],
)


def inject_styles():
    st.markdown(APP_CSS, unsafe_allow_html=True)


def apply_chart_theme(fig, **overrides):
    """Apply consistent brand styling to any plotly figure."""
    layout = {**CHART_THEME, **overrides}
    fig.update_layout(**layout)
    return fig


def metric_card(label, value, subtitle="", card_type=""):
    return (
        f'<div class="mc {card_type}">'
        f'<div class="l">{label}</div>'
        f'<div class="v">{value}</div>'
        f'<div class="s">{subtitle}</div>'
        f'</div>'
    )


def section_header(text):
    return f'<div class="sh">{text}</div>'


def chart_card_start():
    return '<div class="chart-card">'


def chart_card_end():
    return '</div>'
