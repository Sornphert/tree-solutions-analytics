import os
import re
import glob
import json
import logging
from collections import defaultdict

import pandas as pd
import streamlit as st

logger = logging.getLogger(__name__)

APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROGRAMS_DIR = os.path.join(APP_DIR, "programs")

ZOOM_EXCLUDED_NAMES = "Support Team|Daphnie|Leon|John"


def normalize_phone(phone):
    if pd.isna(phone):
        return None
    phone = re.sub(r"[\s\-\(\)\+]", "", str(phone))
    if phone.startswith("60"):
        phone = "0" + phone[2:]
    elif phone.startswith("6") and len(phone) > 10:
        phone = "0" + phone[1:]
    phone = re.sub(r"[^\d]", "", phone)
    return phone if len(phone) >= 10 else None


def get_programs():
    programs = {}
    if not os.path.exists(PROGRAMS_DIR):
        return programs
    for dirname in sorted(os.listdir(PROGRAMS_DIR)):
        program_path = os.path.join(PROGRAMS_DIR, dirname)
        if not os.path.isdir(program_path):
            continue
        config_path = os.path.join(program_path, "config.json")
        if os.path.exists(config_path):
            with open(config_path) as f:
                config = json.load(f)
        else:
            config = {"program_name": dirname, "teacher_name": dirname}
        has_data = (
            os.path.exists(os.path.join(program_path, "leads.csv"))
            or os.path.exists(os.path.join(program_path, "purchases.csv"))
        )
        programs[dirname] = {"path": program_path, "config": config, "has_data": has_data}
    return programs


@st.cache_data
def load_program(program_path):
    data = {}
    data["leads"] = _load_leads(program_path)
    data["purchases"] = _load_purchases(program_path)
    _match_leads_to_purchases(data)
    data["meta"] = _load_meta_ads(program_path)
    data["webinars"] = _load_zoom_sessions(program_path)
    data["objections"] = _load_objections(program_path)
    data["webinar_summary"] = _load_webinar_summary(program_path)
    return data


def _load_leads(program_path):
    path = os.path.join(program_path, "leads.csv")
    if not os.path.exists(path):
        return pd.DataFrame()
    df = pd.read_csv(path)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["norm_phone"] = df["phone"].apply(normalize_phone)
    df["norm_email"] = df["email"].astype(str).str.lower().str.strip()
    return df


def _load_purchases(program_path):
    path = os.path.join(program_path, "purchases.csv")
    if not os.path.exists(path):
        return pd.DataFrame()
    df = pd.read_csv(path)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
    df["payment_complete"] = df["payment_complete"].astype(str).str.upper().str.strip() == "TRUE"
    df["norm_phone"] = df["phone"].apply(normalize_phone)
    df["norm_email"] = df["email"].astype(str).str.lower().str.strip()
    return df


def _match_leads_to_purchases(data):
    leads = data["leads"]
    purchases = data["purchases"]
    if leads.empty or purchases.empty:
        return
    purchase_phones = set(purchases["norm_phone"].dropna())
    purchase_emails = set(purchases["norm_email"].dropna())
    leads["converted"] = leads.apply(
        lambda row: (
            (pd.notna(row["norm_email"]) and row["norm_email"] in purchase_emails)
            or (pd.notna(row["norm_phone"]) and row["norm_phone"] in purchase_phones)
        ),
        axis=1,
    )


def _load_meta_ads(program_path):
    path = os.path.join(program_path, "meta_ads.csv")
    if not os.path.exists(path):
        return pd.DataFrame()
    df = pd.read_csv(path)
    numeric_cols = ["amount_spent", "results", "link_clicks", "impressions", "reach"]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def _load_zoom_sessions(program_path):
    zoom_dir = os.path.join(program_path, "zoom_participants")
    sessions = {}
    if not os.path.exists(zoom_dir):
        return sessions

    for filepath in sorted(glob.glob(os.path.join(zoom_dir, "participants_*.csv"))):
        filename = os.path.basename(filepath)
        if "__1_" in filename:
            continue
        try:
            header_row = pd.read_csv(filepath, nrows=1)
            attendees_df = pd.read_csv(filepath, skiprows=3)
            attendees_df.columns = attendees_df.columns.str.strip()

            meeting_id = str(header_row["ID"].values[0]).strip()
            meeting_duration = int(header_row["Duration (minutes)"].values[0])

            # Extract date from filename
            parts = filename.replace(".csv", "").split("_")
            date_str = None
            for i, part in enumerate(parts):
                if len(part) == 4 and part.isdigit() and int(part) >= 2025:
                    date_str = f"{parts[i]}-{parts[i+1]}-{parts[i+2]}"
                    break

            # Filter out internal team members
            attendees_df = attendees_df[
                ~attendees_df["Name (original name)"].str.contains(
                    ZOOM_EXCLUDED_NAMES, case=False, na=False
                )
            ].copy()

            attendees_df["Duration (minutes)"] = pd.to_numeric(
                attendees_df["Duration (minutes)"], errors="coerce"
            )
            attendees_df["Email"] = attendees_df["Email"].str.lower().str.strip()

            unique_attendees = (
                attendees_df.groupby("Email")
                .agg(total_minutes=("Duration (minutes)", "sum"))
                .reset_index()
            )

            waiting_bounced = 0
            if "In waiting room" in attendees_df.columns:
                waiting_bounced = len(
                    attendees_df[
                        (attendees_df["In waiting room"] == "Yes")
                        & (attendees_df["Duration (minutes)"] < 5)
                    ]
                )

            attendee_count = len(unique_attendees)
            avg_duration = unique_attendees["total_minutes"].mean() if attendee_count > 0 else 0

            sessions[f"{date_str}_{meeting_id}"] = {
                "date": date_str,
                "meeting_id": meeting_id,
                "meeting_duration": meeting_duration,
                "unique_attendees": attendee_count,
                "avg_duration": avg_duration,
                "stayed_120plus_pct": (
                    (unique_attendees["total_minutes"] >= 120).mean() * 100
                    if attendee_count > 0
                    else 0
                ),
                "left_30min_pct": (
                    (unique_attendees["total_minutes"] < 30).mean() * 100
                    if attendee_count > 0
                    else 0
                ),
                "waiting_bounced": waiting_bounced,
                "emails": set(unique_attendees["Email"]),
            }
        except Exception as exc:
            logger.warning("Failed to parse Zoom file %s: %s", filepath, exc)
            continue

    return sessions


def _load_objections(program_path):
    from utils.whatsapp_parser import load_whatsapp_objections

    path = os.path.join(program_path, "objections.csv")
    csv_df = pd.read_csv(path) if os.path.exists(path) else pd.DataFrame()

    whatsapp_df = load_whatsapp_objections(program_path)

    if csv_df.empty and whatsapp_df.empty:
        return pd.DataFrame()
    if csv_df.empty:
        return whatsapp_df
    if whatsapp_df.empty:
        return csv_df

    # Mark CSV entries as manual source
    if "source" not in csv_df.columns:
        csv_df["source"] = "csv"

    # Deduplicate: extract phone digits from CSV names/phone fields,
    # remove WhatsApp entries whose phone already exists in CSV
    csv_phones = set()
    for col in ["phone", "name"]:
        if col in csv_df.columns:
            for val in csv_df[col].dropna().astype(str):
                digits = re.sub(r"\D", "", val)
                if len(digits) >= 9:
                    csv_phones.add(digits[-9:])  # last 9 digits for matching

    if csv_phones:
        whatsapp_df = whatsapp_df[
            ~whatsapp_df["phone"].apply(
                lambda p: re.sub(r"\D", "", str(p))[-9:] if pd.notna(p) else ""
            ).isin(csv_phones)
        ]

    if whatsapp_df.empty:
        return csv_df

    combined = pd.concat([csv_df, whatsapp_df], ignore_index=True)
    return combined


def _load_webinar_summary(program_path):
    path = os.path.join(program_path, "webinar_summary.csv")
    if not os.path.exists(path):
        return pd.DataFrame()
    try:
        raw = pd.read_csv(path, header=None)

        # Row 0: session type notes, Row 1: dates, Row 2: Day 1/Day 2
        session_types_row = raw.iloc[0]
        dates_row = raw.iloc[1]
        day_row = raw.iloc[2]

        # Build sessions: dates are in odd columns (1, 3, 5, ...),
        # each date spans 2 columns (Day 1, Day 2)
        sessions = []
        col = 1
        while col < len(dates_row):
            date_val = str(dates_row.iloc[col]).strip()
            if not date_val or date_val == "nan":
                col += 2
                continue

            # Find session type from row 0 (scan back to find non-empty)
            session_type = ""
            for scan_col in range(col, -1, -1):
                val = str(session_types_row.iloc[scan_col]).strip()
                if val and val != "nan" and val != "":
                    session_type = val
                    break

            d1_col = col      # Day 1 column
            d2_col = col + 1  # Day 2 column

            def parse_num(row_idx, c):
                if c >= raw.shape[1]:
                    return None
                val = str(raw.iloc[row_idx, c]).strip()
                val = val.replace("%", "").replace(",", "")
                if not val or val == "nan" or val == "#DIV/0!":
                    return None
                try:
                    return float(val)
                except ValueError:
                    return None

            sessions.append({
                "date": date_val,
                "session_type": session_type,
                "opt_in": parse_num(3, d1_col),
                "day1_show_up": parse_num(4, d1_col),
                "day2_show_up": parse_num(4, d2_col),
                "day1_show_up_rate": parse_num(5, d1_col),
                "day2_show_up_rate": parse_num(5, d2_col),
                "day1_purchases": parse_num(6, d1_col),
                "day2_purchases": parse_num(6, d2_col),
                "day1_closing_rate": parse_num(7, d1_col),
                "day2_closing_rate": parse_num(7, d2_col),
                "ad_spent": parse_num(8, d1_col),
                "roas": parse_num(9, d1_col),
            })
            col += 2

        if not sessions:
            return pd.DataFrame()

        df = pd.DataFrame(sessions)
        # Compute totals
        df["total_purchases"] = df["day1_purchases"].fillna(0) + df["day2_purchases"].fillna(0)
        df["total_show_up"] = df["day1_show_up"].fillna(0) + df["day2_show_up"].fillna(0)
        return df
    except Exception as exc:
        logger.warning("Failed to parse webinar_summary.csv: %s", exc)
        return pd.DataFrame()


def build_event_summaries(webinars):
    events = defaultdict(list)
    for _key, session in webinars.items():
        events[session["meeting_id"]].append(session)

    summaries = []
    for _meeting_id, sessions in sorted(events.items(), key=lambda x: x[1][0]["date"]):
        sessions.sort(key=lambda x: x["date"])
        day1 = sessions[0]
        day2 = (
            sessions[-1]
            if len(sessions) > 1 and sessions[-1]["date"] != sessions[0]["date"]
            else None
        )
        retention = (
            len(day1["emails"] & day2["emails"]) / max(len(day1["emails"]), 1) * 100
            if day2
            else 0
        )
        summaries.append({
            "label": day1["date"][:10],
            "day1_attendees": day1["unique_attendees"],
            "day2_attendees": day2["unique_attendees"] if day2 else 0,
            "avg_duration": day1["avg_duration"],
            "stayed_120plus": day1["stayed_120plus_pct"],
            "left_30min": day1["left_30min_pct"],
            "retention": retention,
            "waiting_bounced": day1.get("waiting_bounced", 0),
        })

    return summaries
