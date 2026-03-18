"""
main.py
Entry point for the Apollo Lead Sourcer.

Usage:
    python main.py

Environment:
    APOLLO_API_KEY — set in .env (copy .env.example → .env)

The script will:
    1. Search Apollo.io for retail contacts in Ontario / Canada
       matching the configured titles and keywords.
    2. Paginate automatically until 600–1 500 raw records are gathered.
    3. Clean the data (remove blanks / duplicates).
    4. Export to ontario_first_nations_retail_leads.csv (Instantly.ai format).
"""

import sys

from apollo_client import fetch_leads
from lead_cleaner import clean_leads
from csv_exporter import export_to_csv

# ---------------------------------------------------------------------------
# Thresholds — adjust here if needed
# Set to 50 for test run; change back to MIN=600, MAX=1500 for full scrape
# ---------------------------------------------------------------------------
MIN_LEADS = 50
MAX_LEADS = 50


def main() -> None:
    print("=" * 60)
    print(" Apollo Lead Sourcer — Ontario / First Nations Retail")
    print("=" * 60)

    # ── Step 1: Fetch raw data from Apollo ──────────────────────────────────
    print(f"\n[step 1] Fetching leads (target: {MIN_LEADS}–{MAX_LEADS})…\n")
    try:
        raw_people = fetch_leads(min_leads=MIN_LEADS, max_leads=MAX_LEADS)
    except EnvironmentError as exc:
        print(f"\n[fatal] {exc}")
        sys.exit(1)

    if not raw_people:
        print("\n[warning] No data returned from Apollo. Check your API key and filters.")
        sys.exit(0)

    # ── Step 2: Clean & deduplicate ─────────────────────────────────────────
    print(f"\n[step 2] Cleaning {len(raw_people)} raw records…")


    # require_email=False → keep contacts even without email (test mode)
    clean = clean_leads(raw_people, require_email=False)

    if not clean:
        print("\n[warning] All records were removed during cleaning.")
        sys.exit(0)

    # ── Step 3: Export to CSV ────────────────────────────────────────────────
    print(f"\n[step 3] Exporting {len(clean)} leads to CSV…")
    output_path = export_to_csv(clean, output_dir=".")

    # ── Summary ──────────────────────────────────────────────────────────────
    print("\n" + "=" * 60)
    print(f" Done!  {len(clean)} qualified leads exported.")
    print(f" File : {output_path}")
    print("=" * 60)


if __name__ == "__main__":
    main()
