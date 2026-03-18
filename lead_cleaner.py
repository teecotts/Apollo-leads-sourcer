"""
lead_cleaner.py
Normalises raw Apollo person objects into flat dicts and removes
contacts that fail quality checks (no email, duplicate email, no company).
"""

from __future__ import annotations


# ---------------------------------------------------------------------------
# Field extraction
# ---------------------------------------------------------------------------

def _extract_phone(phone_numbers: list) -> str:
    """Return the first sanitised phone number, or empty string."""
    if not phone_numbers:
        return ""
    first = phone_numbers[0]
    return first.get("sanitized_number") or first.get("raw_number") or ""


def _extract_organisation(organisation: dict | None) -> tuple[str, str]:
    """Return (company_name, company_domain) from the nested org object."""
    if not organisation:
        return "", ""
    name = organisation.get("name") or ""
    domain = organisation.get("primary_domain") or ""
    return name.strip(), domain.strip()


def _normalise_person(raw: dict) -> dict:
    """Convert a raw Apollo person object into a flat lead dict."""
    company_name, company_domain = _extract_organisation(raw.get("organization"))

    return {
        "first_name": (raw.get("first_name") or "").strip(),
        "last_name": (raw.get("last_name") or "").strip(),
        "email": (raw.get("email") or "").strip().lower(),
        "title": (raw.get("title") or "").strip(),
        "company_name": company_name,
        "company_domain": company_domain,
        "phone": _extract_phone(raw.get("phone_numbers") or []),
        "linkedin_url": (raw.get("linkedin_url") or "").strip(),
        "city": (raw.get("city") or "").strip(),
        "state": (raw.get("state") or "").strip(),
        "country": (raw.get("country") or "").strip(),
    }


# ---------------------------------------------------------------------------
# Cleaning rules
# ---------------------------------------------------------------------------

def clean_leads(raw_people: list[dict], require_email: bool = False) -> list[dict]:
    """
    1. Normalise each person into a flat dict.
    2. Optionally remove contacts with no email (require_email=True).
    3. Remove contacts with no company name.
    4. Remove duplicate emails (only when email is present).

    Returns the cleaned list of lead dicts.
    """
    leads: list[dict] = []
    seen_emails: set[str] = set()
    stats = {"no_email": 0, "no_company": 0, "duplicate": 0}

    for raw in raw_people:
        lead = _normalise_person(raw)

        if require_email and not lead["email"]:
            stats["no_email"] += 1
            continue

        if not lead["company_name"]:
            stats["no_company"] += 1
            continue

        if lead["email"] and lead["email"] in seen_emails:
            stats["duplicate"] += 1
            continue

        if lead["email"]:
            seen_emails.add(lead["email"])

        leads.append(lead)

    print(
        f"[cleaner] Removed {stats['no_email']} (no email), "
        f"{stats['no_company']} (no company), "
        f"{stats['duplicate']} (duplicate). "
        f"Clean leads remaining: {len(leads)}"
    )
    return leads
