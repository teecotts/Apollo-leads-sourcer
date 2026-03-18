"""
csv_exporter.py
Writes the cleaned lead list to a CSV file in the Instantly.ai-compatible format.
"""

import csv
import os
from datetime import datetime

OUTPUT_FILENAME = "ontario_first_nations_retail_leads.csv"

# Column order matches the Instantly.ai import format
CSV_COLUMNS = [
    "first_name",
    "last_name",
    "email",
    "title",
    "company_name",
    "company_domain",
    "phone",
    "linkedin_url",
    "city",
    "state",
    "country",
]


def export_to_csv(leads: list[dict], output_dir: str = ".") -> str:
    """
    Write leads to a CSV file.

    Parameters
    ----------
    leads : list[dict]
        Cleaned lead dicts produced by lead_cleaner.clean_leads().
    output_dir : str
        Directory where the CSV will be saved (defaults to current dir).

    Returns
    -------
    str
        Absolute path to the written CSV file.
    """
    if not leads:
        print("[exporter] No leads to export.")
        return ""

    os.makedirs(output_dir, exist_ok=True)
    filepath = os.path.join(output_dir, OUTPUT_FILENAME)

    with open(filepath, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=CSV_COLUMNS,
            extrasaction="ignore",  # silently drop any extra keys
        )
        writer.writeheader()
        writer.writerows(leads)

    abs_path = os.path.abspath(filepath)
    print(f"[exporter] Saved {len(leads)} leads -> {abs_path}")
    return abs_path
