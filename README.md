# Apollo Lead Sourcer

Automated lead generator using the **Apollo.io People Search API**.  
Targets retail business owners (smoke shops, vape shops, dispensaries, gas stations, convenience stores, trading posts) in Ontario / Canada — including Indigenous / First Nations territory operations — and exports results to a CSV compatible with **Instantly.ai**.

---

## Project Structure

```
Apollo-leads-sourcer/
├── main.py            # Entry point — run this
├── apollo_client.py   # Apollo API calls, pagination, retry logic
├── lead_cleaner.py    # Data normalisation and quality filtering
├── csv_exporter.py    # CSV writer (Instantly.ai format)
├── requirements.txt   # Python dependencies
├── .env.example       # Environment variable template
└── README.md
```

---

## Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure your API key

```bash
# Windows
copy .env.example .env

# macOS / Linux
cp .env.example .env
```

Open `.env` and replace the placeholder with your real key:

```
APOLLO_API_KEY=your_apollo_api_key_here
```

> **Never commit `.env` to version control.**  
> Add `.env` to your `.gitignore` if you use Git.

### 3. Run the script

```bash
python main.py
```

---

## What the Script Does

| Step | Module | Description |
|------|--------|-------------|
| 1 | `apollo_client.py` | Iterates through 12 industry keywords, paginating Apollo results until 600–1 500 raw records are gathered |
| 2 | `lead_cleaner.py` | Removes contacts with no email, no company name, or duplicate emails |
| 3 | `csv_exporter.py` | Writes clean leads to `ontario_first_nations_retail_leads.csv` |

---

## Target Criteria

**Locations:** Ontario, Canada (Canada-wide fallback)

**Job Titles:**
- Owner, Founder, Co-Owner, Store Owner
- General Manager, Store Manager
- Operator, Managing Director

**Keywords searched:**
`smoke shop`, `tobacco`, `vape`, `dispensary`, `gas station`, `convenience store`, `trading post`, `first nations`, `native reserve`, `indigenous`, `tribal`, `gas bar`

**Company size:** 1–50 employees

---

## Output File

`ontario_first_nations_retail_leads.csv`

| Column | Description |
|--------|-------------|
| `first_name` | Contact first name |
| `last_name` | Contact last name |
| `email` | Business email |
| `title` | Job title |
| `company_name` | Business name |
| `company_domain` | Company website domain |
| `phone` | Phone number |
| `linkedin_url` | LinkedIn profile URL |
| `city` | City |
| `state` | Province / State |
| `country` | Country |

---

## Configuration

All tunable settings live at the top of `apollo_client.py`:

| Constant | Default | Purpose |
|----------|---------|---------|
| `PERSON_TITLES` | 8 titles | Job titles to match |
| `LOCATIONS` | Ontario + Canada | Person and org location filter |
| `SEARCH_KEYWORDS` | 12 keywords | Iterated search terms |
| `EMPLOYEE_RANGE` | `["1,50"]` | Company size filter |
| `PER_PAGE` | `25` | Results per API call |

Threshold values (`MIN_LEADS`, `MAX_LEADS`) are set at the top of `main.py`.

---

## Apollo API Notes

- **Endpoint:** `POST https://api.apollo.io/v1/mixed_people/search`
- **Rate limits:** The script waits 1 second between pages and backs off exponentially on HTTP 429 responses.
- **Free plan:** ~50 requests / hour, 25 results per page. Paid plans allow up to 100 results per page and higher request rates.
- **Email credits:** Apollo only returns verified emails for contacts within your plan's export credit allowance.

---

## Importing into Instantly.ai

1. Open your Instantly.ai campaign.
2. Go to **Leads → Import → CSV**.
3. Upload `ontario_first_nations_retail_leads.csv`.
4. Map columns (they match Instantly's default field names).
5. Start your campaign.
