import re
import os
import glob
import logging
from collections import defaultdict

import pandas as pd

logger = logging.getLogger(__name__)

# Pattern: [HH:MM, DD/MM/YYYY] Sender: Message
MSG_PATTERN = re.compile(
    r"\[(\d{1,2}:\d{2}),\s*(\d{2}/\d{2}/\d{4})\]\s+(.+?):\s+(.*)"
)

PHONE_PATTERN = re.compile(r"^\+?\d[\d\s\-]+$")

# Internal team names to exclude as "leads"
TEAM_NAMES = {"leon admin", "support team", "daphnie", "john"}

# Keyword → category mapping (checked in order, first match wins)
CATEGORY_RULES = [
    (
        "Financial Constraint",
        [
            r"financ", r"can'?t afford", r"afford", r"budget", r"expensive",
            r"salary", r"no money", r"rm\s?\d+.*month", r"not eligible.*financ",
        ],
    ),
    (
        "Spouse Buy-in",
        [r"husband", r"wife", r"spouse", r"partner", r"discuss with"],
    ),
    (
        "Not Ready / Timing",
        [
            r"not now", r"can'?t commit", r"not ready", r"later",
            r"give me.*time", r"not the right time", r"busy",
            r"get back to you", r"cant enroll now",
        ],
    ),
    (
        "Skepticism",
        [r"doubt", r"scam", r"not sure", r"skepti", r"trust", r"real\?"],
    ),
    (
        "Prefers Physical",
        [r"physical", r"face.to.face", r"in.person", r"offline"],
    ),
    (
        "Still Considering",
        [
            r"think(ing)?( about)?", r"consider", r"decide", r"see.*offer",
            r"let me see", r"ill see",
        ],
    ),
]


def _classify_objection(messages):
    """Classify lead messages into an objection category using keyword matching."""
    combined = " ".join(messages).lower()
    for category, patterns in CATEGORY_RULES:
        for pattern in patterns:
            if re.search(pattern, combined):
                return category
    return "Went Silent"


def _extract_primary_objection(messages):
    """Extract the most relevant objection message from the lead's messages."""
    # Prioritize longer messages (more likely to contain the real objection)
    # Filter out very short messages like "hi", "yes", "ok", "BONUS"
    substantive = [m for m in messages if len(m) > 20]
    if substantive:
        return max(substantive, key=len)[:200]
    return messages[-1][:200] if messages else ""


def parse_whatsapp_file(filepath):
    """Parse a single WhatsApp export .txt file into conversations by phone number."""
    conversations = defaultdict(lambda: {"messages": [], "dates": set()})

    try:
        with open(filepath, encoding="utf-8") as f:
            content = f.read()
    except Exception as exc:
        logger.warning("Failed to read WhatsApp file %s: %s", filepath, exc)
        return []

    current_sender = None
    current_msg = None
    current_date = None

    for line in content.split("\n"):
        match = MSG_PATTERN.match(line)
        if match:
            # Save previous message
            if current_sender and current_msg:
                conversations[current_sender]["messages"].append(current_msg)
                conversations[current_sender]["dates"].add(current_date)

            _time, date_str, sender, message = match.groups()
            current_sender = sender.strip()
            current_msg = message.strip()
            current_date = date_str
        elif current_msg is not None:
            # Continuation of multi-line message
            current_msg += " " + line.strip()

    # Save last message
    if current_sender and current_msg:
        conversations[current_sender]["messages"].append(current_msg)
        conversations[current_sender]["dates"].add(current_date)

    # Filter to only lead conversations (phone numbers, not team members)
    results = []
    for sender, data in conversations.items():
        sender_clean = sender.strip()
        if sender_clean.lower() in TEAM_NAMES:
            continue
        if not PHONE_PATTERN.match(sender_clean.replace("+", "").replace("-", "").replace(" ", "")):
            # Check if it looks like a phone number pattern
            digits = re.sub(r"\D", "", sender_clean)
            if len(digits) < 8:
                continue

        lead_messages = data["messages"]
        if not lead_messages:
            continue

        # Get the webinar date from the conversation dates
        dates = sorted(data["dates"], key=lambda d: d)
        webinar_date = dates[0] if dates else ""
        # Convert DD/MM/YYYY to a more readable format
        try:
            dt = pd.to_datetime(webinar_date, format="%d/%m/%Y")
            webinar_date = dt.strftime("%b %-d, %Y")
        except (ValueError, TypeError):
            pass

        category = _classify_objection(lead_messages)
        primary_objection = _extract_primary_objection(lead_messages)

        results.append({
            "name": sender_clean,
            "phone": re.sub(r"[^\d+]", "", sender_clean),
            "webinar_date": webinar_date,
            "primary_objection": primary_objection,
            "category": category,
            "notes": f"Auto-parsed from {os.path.basename(filepath)}",
            "source": "whatsapp",
        })

    return results


def load_whatsapp_objections(program_path):
    """Load and parse all WhatsApp .txt files in a program directory."""
    txt_files = glob.glob(os.path.join(program_path, "whatsapp*.txt"))
    if not txt_files:
        txt_files = glob.glob(os.path.join(program_path, "whatsapp", "*.txt"))

    all_objections = []
    for filepath in sorted(txt_files):
        parsed = parse_whatsapp_file(filepath)
        all_objections.extend(parsed)
        logger.info("Parsed %d conversations from %s", len(parsed), filepath)

    if not all_objections:
        return pd.DataFrame()

    df = pd.DataFrame(all_objections)
    # Deduplicate by phone number (keep first occurrence)
    df = df.drop_duplicates(subset="phone", keep="first")
    return df
