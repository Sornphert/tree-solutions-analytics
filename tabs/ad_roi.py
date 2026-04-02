import streamlit as st
import pandas as pd

from utils.styles import metric_card, section_header, apply_chart_theme


def render(meta, purchases, config):
    st.markdown(section_header("Meta Ads performance"), unsafe_allow_html=True)

    if meta.empty:
        st.warning("No ad data. Add meta_ads.csv to this program folder.")
        return

    currency = config.get("currency", "MYR")

    # ── Filters ──
    with st.expander("Filters", expanded=False):
        fc1, fc2 = st.columns(2)
        with fc1:
            ad_options = sorted(meta["ad_name"].dropna().unique().tolist())
            ad_filter = st.multiselect(
                "Ad creative", ad_options, key="ad_creative"
            )
        with fc2:
            if "quality_ranking" in meta.columns:
                quality_options = sorted(
                    meta["quality_ranking"].dropna().unique().tolist()
                )
                quality_filter = st.multiselect(
                    "Quality ranking", quality_options, key="ad_quality"
                )
            else:
                quality_filter = []

    # Apply filters
    filtered_meta = meta.copy()
    if ad_filter:
        filtered_meta = filtered_meta[filtered_meta["ad_name"].isin(ad_filter)]
    if quality_filter:
        filtered_meta = filtered_meta[
            filtered_meta["quality_ranking"].isin(quality_filter)
        ]

    if filtered_meta.empty:
        st.info("No ads match the selected filters.")
        return

    total_spend = filtered_meta["amount_spent"].sum()
    total_leads = filtered_meta["results"].sum()

    # Cross-reference ads with purchases via utm_content
    if not purchases.empty and "utm_content" in purchases.columns:
        tracked_purchases = purchases[
            purchases["utm_content"].notna()
            & (purchases["utm_content"].astype(str).str.strip() != "")
        ]
        buyers_by_ad = (
            tracked_purchases.groupby("utm_content")
            .agg(buyers=("name", "count"), revenue=("amount", "sum"))
            .reset_index()
        )
        ad_performance = filtered_meta[
            ["ad_name", "amount_spent", "results", "link_clicks"]
        ].rename(columns={"ad_name": "utm_content"})
        merged = ad_performance.merge(buyers_by_ad, on="utm_content", how="left")
        merged["buyers"] = merged["buyers"].fillna(0).astype(int)
        merged["revenue"] = merged["revenue"].fillna(0)
        total_buyers = merged["buyers"].sum()
        total_revenue = merged["revenue"].sum()
    else:
        merged = filtered_meta.copy()
        merged["buyers"] = 0
        merged["revenue"] = 0
        total_buyers = 0
        total_revenue = 0

    # KPI cards
    col1, col2, col3, col4 = st.columns(4)
    col1.markdown(
        metric_card("Ad spend", f"{currency} {total_spend:,.0f}"),
        unsafe_allow_html=True,
    )
    col2.markdown(
        metric_card(
            "Leads", f"{int(total_leads)}",
            f"{currency} {total_spend / max(total_leads, 1):.2f} CPL",
        ),
        unsafe_allow_html=True,
    )
    col3.markdown(
        metric_card(
            "Buyers", f"{total_buyers}",
            f"{currency} {total_spend / max(total_buyers, 1):,.0f} CPA",
        ),
        unsafe_allow_html=True,
    )
    roas = total_revenue / max(total_spend, 1)
    roas_card_type = "mc-w" if total_spend > 0 and roas < 2 else ""
    col4.markdown(
        metric_card("ROAS", f"{roas:.1f}x", "", roas_card_type),
        unsafe_allow_html=True,
    )

    st.markdown("")

    # Ad creative breakdown table
    st.markdown(section_header("Ad creative breakdown"), unsafe_allow_html=True)
    if "utm_content" in merged.columns:
        active_ads = merged[merged["amount_spent"] > 5].sort_values(
            "amount_spent", ascending=False
        ).copy()
        active_ads["CPL"] = active_ads.apply(
            lambda row: (
                f"{currency} {row['amount_spent'] / row['results']:.0f}"
                if pd.notna(row["results"]) and row["results"] > 0
                else "-"
            ),
            axis=1,
        )
        active_ads["ROAS"] = active_ads.apply(
            lambda row: (
                f"{row['revenue'] / row['amount_spent']:.1f}x"
                if row["revenue"] > 0
                else "0x"
            ),
            axis=1,
        )
        display_df = active_ads[
            ["utm_content", "amount_spent", "results", "buyers", "revenue", "CPL", "ROAS"]
        ].copy()
        display_df.columns = [
            "Ad Creative", "Spend", "Leads", "Buyers", "Revenue", "CPL", "ROAS",
        ]
        display_df["Spend"] = display_df["Spend"].apply(lambda x: f"{currency} {x:,.0f}")
        display_df["Leads"] = display_df["Leads"].apply(
            lambda x: f"{int(x)}" if pd.notna(x) else "0"
        )
        display_df["Revenue"] = display_df["Revenue"].apply(lambda x: f"{currency} {x:,.0f}")
        st.dataframe(display_df, use_container_width=True, hide_index=True)
