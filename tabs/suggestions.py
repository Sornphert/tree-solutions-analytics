import streamlit as st
import pandas as pd

from utils.styles import section_header


def _build_data_summary(leads, purchases, meta, event_summaries, objections, webinar_summary, config):
    """Build a text summary of all program data for AI analysis. No PII included."""
    lines = []
    currency = config.get("currency", "MYR")

    # ── Program info ──
    lines.append("=== PROGRAM INFO ===")
    lines.append(f"Program: {config.get('program_name', 'Unknown')}")
    lines.append(f"Teacher: {config.get('teacher_name', 'Unknown')}")
    lines.append(f"Course fee: {currency} {config.get('course_fee_full', 0):,}")
    lines.append(f"Webinar format: {config.get('webinar_format', 'Unknown')}")
    lines.append("")

    # ── Leads ──
    lines.append("=== LEADS ===")
    if not leads.empty:
        lines.append(f"Total leads: {len(leads):,}")
        if "date" in leads.columns:
            date_min = leads["date"].min()
            date_max = leads["date"].max()
            if pd.notna(date_min) and pd.notna(date_max):
                lines.append(f"Date range: {date_min.strftime('%Y-%m-%d')} to {date_max.strftime('%Y-%m-%d')}")
        if "converted" in leads.columns:
            converted = leads["converted"].sum()
            lines.append(f"Converted leads: {int(converted)} ({converted / len(leads) * 100:.1f}%)")
        if "utm_campaign" in leads.columns:
            top_campaigns = leads["utm_campaign"].value_counts().head(10)
            lines.append("Top lead sources (utm_campaign):")
            for campaign, count in top_campaigns.items():
                lines.append(f"  - {campaign}: {count} leads")
    else:
        lines.append("No leads data available.")
    lines.append("")

    # ── Purchases ──
    lines.append("=== PURCHASES ===")
    if not purchases.empty:
        lines.append(f"Total buyers: {len(purchases)}")
        if "amount" in purchases.columns:
            valid = purchases[purchases["amount"].notna() & (purchases["amount"] > 0)]
            total_rev = valid["amount"].sum()
            avg_amount = valid["amount"].mean()
            lines.append(f"Total revenue: {currency} {total_rev:,.0f}")
            lines.append(f"Avg purchase amount: {currency} {avg_amount:,.0f}")
        if "payment_complete" in purchases.columns:
            paid = purchases["payment_complete"].sum()
            lines.append(f"Payment completed: {int(paid)} / {len(purchases)} ({paid / len(purchases) * 100:.0f}%)")
            if "amount" in purchases.columns:
                collected = purchases[purchases["payment_complete"]]["amount"].sum()
                outstanding = purchases[~purchases["payment_complete"]]["amount"].sum()
                lines.append(f"Collected: {currency} {collected:,.0f}")
                lines.append(f"Outstanding: {currency} {outstanding:,.0f}")
        if "utm_campaign" in purchases.columns:
            top_buyer_campaigns = purchases["utm_campaign"].value_counts().head(5)
            lines.append("Top buyer sources (utm_campaign):")
            for campaign, count in top_buyer_campaigns.items():
                lines.append(f"  - {campaign}: {count} buyers")
    else:
        lines.append("No purchase data available.")
    lines.append("")

    # ── Ad performance ──
    lines.append("=== AD PERFORMANCE ===")
    if not meta.empty:
        total_spend = meta["amount_spent"].sum() if "amount_spent" in meta.columns else 0
        total_results = meta["results"].sum() if "results" in meta.columns else 0
        lines.append(f"Total ad spend: {currency} {total_spend:,.0f}")
        lines.append(f"Total results (leads): {int(total_results)}")
        lines.append(f"Number of ad creatives: {len(meta)}")
        if total_results > 0:
            lines.append(f"Overall CPR (cost per result): {currency} {total_spend / total_results:,.2f}")

        lines.append("")
        lines.append("Per-ad breakdown:")
        for _, row in meta.iterrows():
            ad_name = row.get("ad_name", "Unknown")
            spend = row.get("amount_spent", 0)
            results = row.get("results", 0)
            clicks = row.get("link_clicks", 0)
            impressions = row.get("impressions", 0)
            reach = row.get("reach", 0)
            quality = row.get("quality_ranking", "")

            cpr = spend / results if pd.notna(results) and results > 0 else None
            ctr = (clicks / impressions * 100) if pd.notna(impressions) and impressions > 0 else None

            parts = [f"  - {ad_name}: Spend={currency} {spend:,.0f}"]
            if pd.notna(results):
                parts.append(f"Results={int(results)}")
            if cpr is not None:
                parts.append(f"CPR={currency} {cpr:,.2f}")
            if pd.notna(clicks):
                parts.append(f"Clicks={int(clicks)}")
            if ctr is not None:
                parts.append(f"CTR={ctr:.2f}%")
            if pd.notna(reach):
                parts.append(f"Reach={int(reach):,}")
            if pd.notna(quality) and str(quality).strip():
                parts.append(f"Quality={quality}")
            lines.append(", ".join(parts))
    else:
        lines.append("No ad data available.")
    lines.append("")

    # ── Webinar engagement (Zoom data) ──
    lines.append("=== WEBINAR ENGAGEMENT (Zoom) ===")
    if event_summaries:
        events_df = pd.DataFrame(event_summaries)
        lines.append(f"Total Zoom sessions analyzed: {len(events_df)}")
        lines.append(f"Avg Day 1 attendance: {events_df['day1_attendees'].mean():.0f}")
        lines.append(f"Avg watch time: {events_df['avg_duration'].mean():.0f} min")
        lines.append(f"Avg % stayed 120+ min: {events_df['stayed_120plus'].mean():.0f}%")
        lines.append(f"Avg % left within 30 min: {events_df['left_30min'].mean():.0f}%")
        events_with_d2 = events_df[events_df["day2_attendees"] > 0]
        if len(events_with_d2) > 0:
            lines.append(f"Avg Day 1→Day 2 retention: {events_with_d2['retention'].mean():.0f}%")

        lines.append("")
        lines.append("Per-session breakdown:")
        for _, row in events_df.iterrows():
            lines.append(
                f"  - {row['label']}: {row['day1_attendees']} attendees, "
                f"avg {row['avg_duration']:.0f}min, "
                f"{row['stayed_120plus']:.0f}% stayed 120+, "
                f"{row['left_30min']:.0f}% left <30min"
            )
    else:
        lines.append("No Zoom webinar data available.")
    lines.append("")

    # ── Objections ──
    lines.append("=== OBJECTIONS ===")
    if not objections.empty:
        lines.append(f"Total objections recorded: {len(objections)}")
        category_col = "category" if "category" in objections.columns else "objection"
        if category_col in objections.columns:
            top_objections = objections[category_col].value_counts().head(10)
            lines.append("Top objection categories:")
            for objection, count in top_objections.items():
                lines.append(f"  - {objection}: {count}")
    else:
        lines.append("No objection data available.")
    lines.append("")

    # ── Session summary (webinar_summary.csv) ──
    lines.append("=== SESSION PERFORMANCE SUMMARY ===")
    if not webinar_summary.empty:
        ws = webinar_summary
        lines.append(f"Total sessions: {len(ws)}")
        lines.append(f"Avg D1 show-up rate: {ws['day1_show_up_rate'].mean():.1f}%")
        lines.append(f"Avg D2 show-up rate: {ws['day2_show_up_rate'].mean():.1f}%")
        lines.append(f"Avg D1 closing rate: {ws['day1_closing_rate'].mean():.1f}%")
        lines.append(f"Avg D2 closing rate: {ws['day2_closing_rate'].mean():.1f}%")
        lines.append(f"Avg ROAS: {ws['roas'].mean():.1f}x")
        total_spend = ws["ad_spent"].sum()
        lines.append(f"Total ad spend across sessions: {currency} {total_spend:,.0f}")

        lines.append("")
        lines.append("Per-session breakdown:")
        for _, row in ws.iterrows():
            roas_str = f"{row['roas']:.1f}x" if pd.notna(row["roas"]) else "N/A"
            lines.append(
                f"  - {row['date']} ({row.get('session_type', '')}): "
                f"Opt-ins={int(row['opt_in']) if pd.notna(row['opt_in']) else 'N/A'}, "
                f"D1 show-up={row['day1_show_up_rate']:.1f}%, "
                f"D1 close={row['day1_closing_rate']:.1f}%, "
                f"Ad spend={currency} {int(row['ad_spent']) if pd.notna(row['ad_spent']) else 'N/A':,}, "
                f"ROAS={roas_str}"
            )

        # Trend direction
        if len(ws) >= 3:
            recent_roas = ws["roas"].tail(3).mean()
            early_roas = ws["roas"].head(3).mean()
            if pd.notna(recent_roas) and pd.notna(early_roas):
                direction = "improving" if recent_roas > early_roas else "declining"
                lines.append(f"\nROAS trend: {direction} (early avg: {early_roas:.1f}x → recent avg: {recent_roas:.1f}x)")

            recent_show = ws["day1_show_up_rate"].tail(3).mean()
            early_show = ws["day1_show_up_rate"].head(3).mean()
            if pd.notna(recent_show) and pd.notna(early_show):
                direction = "improving" if recent_show > early_show else "declining"
                lines.append(f"Show-up rate trend: {direction} (early avg: {early_show:.1f}% → recent avg: {recent_show:.1f}%)")
    else:
        lines.append("No webinar summary data available.")

    return "\n".join(lines)


def render(leads, purchases, meta, event_summaries, objections, webinar_summary, config):
    st.markdown(section_header("AI-powered suggestions"), unsafe_allow_html=True)

    # ── API key check ──
    api_key = ""
    try:
        api_key = st.secrets.get("gemini_api_key", "")
    except FileNotFoundError:
        pass

    if not api_key:
        st.warning("To use AI suggestions, add your Google Gemini API key to Streamlit secrets.")
        st.markdown("**Setup instructions:**")
        st.markdown("1. Get a free API key at [Google AI Studio](https://aistudio.google.com/app/apikey)")
        st.markdown("2. Create the file `.streamlit/secrets.toml` in your project root:")
        st.code('gemini_api_key = "your-gemini-api-key-here"', language="toml")
        st.markdown("3. For Streamlit Cloud: go to **Settings** → **Secrets** and add the same key.")
        return

    # ── Build data summary ──
    summary = _build_data_summary(
        leads, purchases, meta, event_summaries, objections, webinar_summary, config
    )

    with st.expander("View data summary sent to AI", expanded=False):
        st.text(summary)

    # ── Generate button ──
    if st.button("Analyze & Generate Suggestions", type="primary"):
        try:
            import google.generativeai as genai

            genai.configure(api_key=api_key)
            model = genai.GenerativeModel("gemini-2.5-flash")

            program_name = config.get("program_name", "this program")
            prompt = (
                "You are a senior marketing and business analyst specializing in webinar-based "
                "online course businesses in Southeast Asia. You are analyzing data for the program "
                f'"{program_name}".\n\n'
                "Here is the complete program data:\n\n"
                f"{summary}\n\n"
                "Based on this data, provide detailed, actionable suggestions. "
                "Reference specific numbers and data points from the data above. "
                "Be practical and specific — not generic advice.\n\n"
                "Structure your response with these sections:\n\n"
                "## 1. Ad Optimization\n"
                "Which ads should be scaled up? Which should be paused? "
                "How should budget be reallocated? Identify the best and worst performing ads by CPR and results.\n\n"
                "## 2. Funnel & Conversion\n"
                "Where are leads dropping off? How can show-up rates and closing rates be improved? "
                "Compare D1 vs D2 performance and suggest improvements.\n\n"
                "## 3. Webinar Engagement\n"
                "How can we keep more people watching past the offer point? "
                "Address early drop-off rates and retention between Day 1 and Day 2.\n\n"
                "## 4. Objection Handling\n"
                "What are the top objections and how should they be addressed? "
                "Suggest specific scripts or strategies for each major objection.\n\n"
                "## 5. Revenue & ROAS\n"
                "How can ROAS be improved? Address the trend direction. "
                "Suggest pricing, upsell, or collection strategies.\n\n"
                "## 6. Quick Wins\n"
                "List 3-5 specific actions that can be implemented this week for immediate impact.\n"
            )

            with st.spinner("Analyzing your data with AI... This may take a moment."):
                response = model.generate_content(prompt)
                st.session_state["suggestions_result"] = response.text

        except Exception as e:
            st.error(f"Failed to generate suggestions: {e}")
            return

    # ── Display cached result ──
    if "suggestions_result" in st.session_state:
        st.markdown("---")
        st.markdown(st.session_state["suggestions_result"])
