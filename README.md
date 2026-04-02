# Tree Solutions Analytics Platform

Multi-program webinar funnel analytics for The Tree Solutions.

## Quick Start
1. `pip install -r requirements.txt`
2. `streamlit run app.py`

## Adding a New Program
1. Create a folder in `programs/` (e.g., `programs/new_teacher/`)
2. Copy templates from `templates/` folder
3. Fill in the CSVs with your data
4. Add a `config.json` with program details
5. Restart the dashboard — new program appears in dropdown

## Data Files Per Program
- `leads.csv` — Lead registrations (from GHL export)
- `purchases.csv` — Buyer records (from Google Sheets)
- `meta_ads.csv` — Ad spend data (from Meta Ads Manager export)
- `zoom_participants/` — Drop Zoom participant CSVs here
- `objections.csv` — Failed lead analysis (manual or AI-generated)
- `config.json` — Program metadata (name, teacher, course fee)

## Templates
Check `templates/` for blank CSVs with correct column headers.
