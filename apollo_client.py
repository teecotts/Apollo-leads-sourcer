"""
apollo_client.py
Handles all communication with the Apollo.io People Search API.
Includes pagination, retry logic, and rate-limit handling.
"""

import os
import time

import requests
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

APOLLO_API_KEY = os.getenv("APOLLO_API_KEY")
PEOPLE_SEARCH_URL = "https://api.apollo.io/v1/mixed_people/api_search"

# Job titles to target
PERSON_TITLES = [
    "Owner",
    "Founder",
    "Co-Owner",
    "Store Owner",
    "General Manager",
    "Store Manager",
    "Operator",
    "Managing Director",
]

# Candidate locations (person + organisation)
LOCATIONS = [
    "Ontario, Canada",
    "Canada",
]

# Keywords iterated one-by-one to maximise result variety
SEARCH_KEYWORDS = [
    "smoke shop",
    "tobacco",
    "vape",
    "dispensary",
    "gas station",
    "convenience store",
    "trading post",
    "first nations",
    "native reserve",
    "indigenous",
    "tribal",
    "gas bar",
]

# Company size range: 1–50 employees
EMPLOYEE_RANGE = ["1,50"]

# Results per API page (25 is the safe max for most Apollo plans)
PER_PAGE = 25

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _build_payload(keyword: str, page: int) -> dict:
    """Return the JSON body for a single Apollo people-search request."""
    return {
        "q_keywords": keyword,
        "person_titles": PERSON_TITLES,
        "person_locations": LOCATIONS,
        "organization_locations": LOCATIONS,
        "organization_num_employees_ranges": EMPLOYEE_RANGE,
        "num_results": PER_PAGE,
        "page": page,
        "prospected_by_current_team": ["no"],   # only contacts not yet in your account
        "reveal_personal_emails": True,           # ask Apollo to return emails where available
    }


def _request_with_retry(payload: dict, max_retries: int = 3) -> dict | None:
    """
    POST to the Apollo People Search endpoint.
    Retries on transient errors and backs off on 429 rate-limit responses.
    Returns the parsed JSON body, or None on permanent failure.
    """
    headers = {
        "Content-Type": "application/json",
        "Cache-Control": "no-cache",
        "X-Api-Key": APOLLO_API_KEY,
    }

    for attempt in range(1, max_retries + 1):
        try:
            response = requests.post(
                PEOPLE_SEARCH_URL,
                json=payload,
                headers=headers,
                timeout=30,
            )

            if response.status_code == 200:
                return response.json()

            if response.status_code == 429:
                wait = 2 ** attempt
                print(f"  [rate-limit] Waiting {wait}s before retry {attempt}/{max_retries}…")
                time.sleep(wait)
                continue

            if response.status_code == 401:
                print("  [error] Invalid API key. Check your APOLLO_API_KEY in .env.")
                return None

            print(
                f"  [error] HTTP {response.status_code} on attempt {attempt}/{max_retries}: "
                f"{response.text[:200]}"
            )

        except requests.exceptions.Timeout:
            print(f"  [timeout] Attempt {attempt}/{max_retries} timed out.")

        except requests.exceptions.ConnectionError as exc:
            print(f"  [connection] Attempt {attempt}/{max_retries} failed: {exc}")

        if attempt < max_retries:
            time.sleep(2 * attempt)

    print("  [error] All retry attempts exhausted. Skipping this page.")
    return None


# ---------------------------------------------------------------------------
# Reveal (bulk_match) — unlocks full contact data for a batch of person IDs
# ---------------------------------------------------------------------------

BULK_MATCH_URL = "https://api.apollo.io/v1/people/bulk_match"


def _reveal_people(person_ids: list[str]) -> list[dict]:
    """
    Call Apollo's bulk_match endpoint to reveal full contact data
    (last_name, email, phone, linkedin_url, city, state, country) for a
    list of person IDs returned by the search endpoint.

    Apollo reveals up to 10 contacts per request.
    """
    revealed: list[dict] = []
    headers = {
        "Content-Type": "application/json",
        "Cache-Control": "no-cache",
        "X-Api-Key": APOLLO_API_KEY,
    }

    # Process in chunks of 10 (Apollo limit per bulk_match call)
    chunk_size = 10
    for i in range(0, len(person_ids), chunk_size):
        chunk = person_ids[i : i + chunk_size]
        payload = {
            "reveal_personal_emails": True,
            "details": [{"id": pid} for pid in chunk],
        }
        result = None
        for attempt in range(1, 4):
            try:
                resp = requests.post(
                    BULK_MATCH_URL,
                    json=payload,
                    headers=headers,
                    timeout=30,
                )
                if resp.status_code == 200:
                    result = resp.json()
                    break
                if resp.status_code == 429:
                    time.sleep(2 ** attempt)
                    continue
                print(f"  [reveal] HTTP {resp.status_code}: {resp.text[:120]}")
                break
            except requests.exceptions.RequestException as exc:
                print(f"  [reveal] Request error attempt {attempt}: {exc}")
        if result:
            revealed.extend(result.get("people", []) or result.get("matches", []))
        time.sleep(0.5)  # polite delay between reveal batches

    return revealed


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def fetch_leads(min_leads: int = 600, max_leads: int = 1500) -> list[dict]:
    """
    Iterate over SEARCH_KEYWORDS, paginating through Apollo results, until
    the raw lead count is between min_leads and max_leads.

    Returns a flat list of raw Apollo person objects.
    """
    if not APOLLO_API_KEY:
        raise EnvironmentError(
            "APOLLO_API_KEY is not set. "
            "Copy .env.example to .env and add your key."
        )

    all_people: list[dict] = []
    last_printed_milestone = 0

    for keyword in SEARCH_KEYWORDS:
        if len(all_people) >= max_leads:
            break

        print(f"\n[search] Keyword: \"{keyword}\"")
        page = 1

        while True:
            if len(all_people) >= max_leads:
                break

            payload = _build_payload(keyword, page)
            result = _request_with_retry(payload)

            if result is None:
                # Hard failure — move to next keyword
                break

            people = result.get("people", [])
            if not people:
                # No more results for this keyword
                break

            # Filter to contacts Apollo says have an email, then reveal full data
            has_email = [p for p in people if p.get("has_email") is True]
            no_email_count = len(people) - len(has_email)
            if no_email_count:
                print(f"  [filter] Skipped {no_email_count} contacts with no email in Apollo.")

            if has_email:
                print(f"  [reveal] Revealing {len(has_email)} contacts...")
                revealed = _reveal_people([p["id"] for p in has_email])

                # Debug: print first revealed contact so we can see what fields came back
                if revealed and not getattr(fetch_leads, "_debug_printed", False):
                    import json as _json
                    print("\n  [reveal-debug] First revealed contact raw fields:")
                    print(_json.dumps(revealed[0], indent=4, default=str))
                    fetch_leads._debug_printed = True

                all_people.extend(revealed)

            # Print progress every 100 leads
            current_count = len(all_people)
            milestone = (current_count // 100) * 100
            if milestone > last_printed_milestone:
                print(f"Fetched {milestone} leads…")
                last_printed_milestone = milestone

            # Check pagination
            pagination = result.get("pagination", {})
            total_pages = pagination.get("total_pages", 1)
            if page >= total_pages:
                break

            page += 1

            # Polite delay to respect Apollo rate limits
            time.sleep(1.0)

        # Stop keyword iteration once minimum threshold is met
        if len(all_people) >= min_leads:
            print(
                f"\n[done] Minimum threshold of {min_leads} leads reached "
                f"({len(all_people)} raw records collected). Stopping search."
            )
            break

    print(f"\n[summary] Total raw records collected: {len(all_people)}")
    return all_people
