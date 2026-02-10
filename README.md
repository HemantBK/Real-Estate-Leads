# TruLeads Real Estate Lead Generator

AI-powered real estate buyer/seller lead generation tool that finds leads from publicly available US data sources, classifies them using OpenAI, and presents them in a clean dashboard.

---

## Table of Contents

- [What This Tool Does](#what-this-tool-does)
- [How Real Is the Data?](#how-real-is-the-data)
- [Tech Stack](#tech-stack)
- [Prerequisites](#prerequisites)
- [Setup from Scratch](#setup-from-scratch)
- [Running the App](#running-the-app)
- [Using the Dashboard](#using-the-dashboard)
- [API Endpoints](#api-endpoints)
- [Architecture](#architecture)
- [Data Sources Explained](#data-sources-explained)
- [AI Classification Details](#ai-classification-details)
- [Data Models](#data-models)
- [File Structure](#file-structure)
- [Configuration Reference](#configuration-reference)
- [Limitations and Honest Assessment](#limitations-and-honest-assessment)
- [Future Enhancements](#future-enhancements)
- [Troubleshooting](#troubleshooting)

---

## What This Tool Does

TruLeads Real Estate is a lead generation tool for real estate professionals operating in the US market. You provide a location, choose whether you want buyer or seller leads, and the tool:

1. Scrapes Craigslist housing sections for FSBO listings, housing wanted posts, and property listings
2. Queries Google Places API for real estate agents, agencies, and property-related businesses
3. Normalizes all raw data into a unified lead format with contact info, property details, and location
4. Sends each lead through OpenAI (GPT-4o-mini) to classify the intent signal, urgency, quality score, timeline, and generate a one-line AI assessment
5. Stores everything in Firebase Firestore
6. Displays results in a sortable table with CSV export

---

## How Real Is the Data?

This is the most important section. Be honest with yourself about what this tool can and cannot do.

### What you ACTUALLY get

**From Google Places (primary source):**
- Real business names of real estate agents and agencies
- Real phone numbers (verified by Google)
- Real addresses
- Real Google Maps URLs
- Review snippets that sometimes indicate buyer/seller activity
- This data is REAL and RELIABLE

**From Craigslist (secondary source):**
- Real listings posted by real people
- Prices when listed
- Descriptions that sometimes contain phone numbers or emails
- Location/neighborhood info
- This data is REAL but VOLATILE (listings get taken down, Craigslist changes their HTML frequently)

**From AI Classification:**
- Intent signals (FSBO, motivated seller, investor, etc.) are AI-INTERPRETED, not factual
- Urgency scores are AI ESTIMATES based on listing text
- Quality scores are AI OPINIONS, not ground truth
- AI summaries are generated assessments, not quotes
- Treat these as GUIDANCE, not gospel. The AI is analyzing listing text and making educated guesses.

### Trust Level by Data Point

| Data Point | Trust Level | Why |
|-----------|------------|-----|
| Business name | HIGH | Comes directly from Google Places or Craigslist listing |
| Phone number | HIGH | Google-verified for Places results; extracted from text for Craigslist |
| Address | HIGH | Direct from source |
| Email | MEDIUM | Regex-extracted from listing text, may have false positives |
| Listing price | HIGH | Direct from listing when available |
| Intent signal | MEDIUM | AI classification - usually directionally correct but not always |
| Urgency score | LOW-MEDIUM | AI estimate - useful for sorting, not for absolute decisions |
| Quality score | LOW-MEDIUM | AI estimate - good for relative ranking within a batch |
| Timeline | LOW | AI guess based on keywords in listing text |
| AI summary | MEDIUM | Useful one-liner but it is a generated opinion |

### What this tool is NOT

- This is NOT a verified lead database. Leads are scraped/queried from public sources.
- This is NOT a replacement for paid lead providers (Zillow Premier Agent, Realtor.com, BoldLeads, etc.) which have verified contact info and explicit intent data.
- This does NOT access MLS data, which would require agent licensing and MLS membership.
- Phone numbers from Craigslist may be outdated, disconnected, or belong to someone else.
- A "quality score of 85" does not mean the lead will convert. It means the AI thinks the listing text shows strong signals.

### When to use this tool

- Cold outreach to FSBO sellers found on Craigslist
- Building a list of real estate agents in a specific area
- Market research on what is being listed and where
- Finding "housing wanted" posts from active buyers
- Initial lead discovery before manual verification
- Understanding the competitive landscape in a zip code

### When NOT to use this tool

- When you need verified, exclusive leads (use a paid provider)
- When you need MLS-accurate data (this has no MLS access)
- When you need guaranteed contact info (some numbers will be wrong)
- For any automated calling/texting campaigns without manual verification first

---

## Tech Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| Backend | Python 3.13 + FastAPI | REST API server |
| Frontend | Vanilla HTML/CSS/JS | Dashboard UI (no build step needed) |
| Database | Firebase Firestore | Lead and job storage |
| AI | OpenAI GPT-4o-mini | Lead classification and scoring |
| Scraping | httpx + BeautifulSoup + lxml | Craigslist HTML parsing |
| Places API | Google Places API | Agent/business discovery + location autocomplete |
| Geocoding | GeoPy (Nominatim) | Location validation |
| Export | Pandas + csv module | CSV file generation |

---

## Prerequisites

Before you start, you need:

1. **Python 3.10+** installed (tested on 3.13)
2. **OpenAI API Key** - Get one at https://platform.openai.com/api-keys
3. **Google API Key** with these APIs enabled in Google Cloud Console:
   - Places API
   - Places API (New)
   - Geocoding API
4. **Firebase Project** with Firestore enabled:
   - Create a project at https://console.firebase.google.com
   - Enable Firestore Database
   - Generate a service account JSON key (Project Settings > Service Accounts > Generate New Private Key)

### Cost Estimates

| Service | Free Tier | Estimated Cost per 100 Searches |
|---------|-----------|-------------------------------|
| OpenAI (GPT-4o-mini) | $0 (pay as you go) | ~$0.15 (very cheap) |
| Google Places API | $200/month free credit | ~$1-3 depending on results |
| Google Autocomplete | Included in $200 credit | ~$0.30 per 100 autocomplete sessions |
| Firebase Firestore | 50K reads, 20K writes/day free | $0 for normal usage |

**Total realistic cost: $0-5/month for moderate usage**

---

## Setup from Scratch

### Step 1: Navigate to the project

```bash
cd C:\Users\91734\Desktop\TruLeads\real-estate-leads
```

### Step 2: Create the `.env` file

The app reads from the parent TruLeads directory `.env` file. Make sure it contains:

```
OPENAI_API_KEY=sk-proj-your-key-here
GOOGLE_API_KEY=AIzaSy-your-key-here
FIREBASE_CREDENTIAL_PATH=C:\Users\91734\Desktop\TruLeads\your-firebase-adminsdk.json
```

If you want a separate `.env` inside `real-estate-leads/`, create one there. The app looks at `../env` (parent directory) by default.

### Step 3: Install Python dependencies

```bash
pip install -r requirements.txt
```

This installs: fastapi, uvicorn, pydantic, httpx, beautifulsoup4, lxml, openai, firebase-admin, pandas, openpyxl, geopy, and their dependencies.

### Step 4: Verify Firebase credentials

Make sure your Firebase service account JSON file exists at the path specified in `FIREBASE_CREDENTIAL_PATH`. The file should look like:

```json
{
  "type": "service_account",
  "project_id": "your-project-id",
  "private_key_id": "...",
  "private_key": "-----BEGIN PRIVATE KEY-----\n...",
  "client_email": "firebase-adminsdk-xxxxx@your-project.iam.gserviceaccount.com",
  ...
}
```

### Step 5: Enable Google APIs

In Google Cloud Console (https://console.cloud.google.com):
1. Go to APIs & Services > Library
2. Search for and enable: "Places API", "Places API (New)", "Geocoding API"
3. Make sure your API key has access to these APIs

---

## Running the App

### Start the server

```bash
cd C:\Users\91734\Desktop\TruLeads\real-estate-leads
python -m uvicorn main:app --port 8001 --reload
```

The `--reload` flag auto-restarts when you change code (useful for development).

### Access the app

- **Dashboard**: http://localhost:8001
- **API Docs (Swagger)**: http://localhost:8001/docs
- **Health Check**: http://localhost:8001/api/health

### Stop the server

Press `Ctrl+C` in the terminal.

---

## Using the Dashboard

1. **Select Lead Type**: Click "Seller Leads" or "Buyer Leads"
   - Seller: Finds FSBO listings, real estate agents who represent sellers, "for sale" posts
   - Buyer: Finds "housing wanted" posts, buyer's agents

2. **Enter Location**: Start typing a US city name. The autocomplete dropdown will show suggestions. Click to select.
   - Examples: "Austin, TX", "Miami, FL", "New York, NY"
   - Only US locations are supported

3. **Select Radius**: Choose how far from the city center to search (5-100 miles)

4. **Select Quantity**: How many leads you want (10, 30, 50, 100, 500, or 1000)
   - 10-50: Results come back immediately (synchronous)
   - 100+: Runs in background, dashboard polls for progress
   - Note: You may get fewer leads than requested if not enough listings exist in that area

5. **Click "Search for Leads"**: The search begins

6. **View Results**: Results appear in a table with:
   - Name, phone, email, address
   - Property type, listing price
   - AI-classified intent signal and urgency (color-coded badges)
   - Quality score (0-100 with visual bar)
   - Source (craigslist or google_places)
   - AI summary (hover for full text)

7. **Export CSV**: Click "Export CSV" to download all results as a spreadsheet-compatible file

---

## API Endpoints

### Search

**Start a search:**
```bash
POST /api/v1/search/start
Content-Type: application/json

{
  "lead_type": "seller",
  "location": "Austin, TX",
  "radius_miles": 25,
  "quantity": 30,
  "sources": ["craigslist", "google_places"]
}
```

**Check search status (for background jobs):**
```bash
GET /api/v1/search/{job_id}
```

### Leads

**Get leads by job:**
```bash
GET /api/v1/leads?job_id={job_id}&limit=100
```

**Get single lead:**
```bash
GET /api/v1/leads/{lead_id}
```

### Export

**Download CSV:**
```bash
GET /api/v1/export/csv?job_id={job_id}
```

### Location

**Autocomplete (US cities only):**
```bash
GET /api/v1/location/autocomplete?q=Aus
```

### Health

```bash
GET /api/health
```

---

## Architecture

```
User Browser (localhost:8001)
      |
      v
FastAPI Server (main.py, port 8001)
      |
      ├── /static/ ──> Serves HTML/CSS/JS frontend
      |
      ├── /api/v1/search/start ──> SearchOrchestrator
      |       |
      |       ├── GeoPy/Static Lookup ──> Validate US location
      |       |
      |       ├── CraigslistConnector ──> Scrape craigslist.org
      |       |       └── httpx + BeautifulSoup (rate limited: 3s)
      |       |
      |       ├── GooglePlacesConnector ──> Google Places API
      |       |       └── Text Search + Place Details (rate limited: 0.5s)
      |       |
      |       ├── Normalizer ──> Unify raw data into RealEstateLead
      |       |       └── Extract phone, email, price, property type
      |       |
      |       ├── AI Enrichment ──> OpenAI GPT-4o-mini
      |       |       └── Classify intent, urgency, quality, timeline
      |       |
      |       └── Firestore ──> Store leads + job records
      |
      ├── /api/v1/location/autocomplete ──> Google Places Autocomplete
      |
      └── /api/v1/export/csv ──> CSV file download
```

### Data Flow

```
Craigslist HTML ──┐
                  ├──> Raw Listings ──> Normalizer ──> RealEstateLead ──> AI ──> Scored Lead ──> Firestore
Google Places ────┘                                                                              |
                                                                                                 v
                                                                                          Dashboard Table
                                                                                                 |
                                                                                                 v
                                                                                            CSV Export
```

---

## Data Sources Explained

### Craigslist Housing (craigslist_connector.py)

**What it scrapes:**
- URL pattern: `https://{city}.craigslist.org/search/rea` (real estate for sale)
- URL pattern: `https://{city}.craigslist.org/search/hsw` (housing wanted - buyer leads)
- Parses search result pages (up to 120 listings per page)
- Fetches individual listing pages for full descriptions, coordinates, and attributes

**Coverage:**
- 60+ US metros have mapped Craigslist subdomains (Atlanta, Austin, Boston, Chicago, Dallas, Denver, Houston, LA, Miami, NYC, Phoenix, Seattle, etc.)
- Unknown cities fall back to using the city name as subdomain

**What you get:**
- Listing title, full description text
- Price (when listed)
- Location/neighborhood
- Phone and email (extracted from description text via regex)
- Listing URL
- Property coordinates (lat/lon from map)

**Rate limiting:** Minimum 3 seconds between requests to avoid IP blocking.

**Reliability:** Craigslist changes their HTML structure periodically. The scraper uses multiple fallback CSS selectors but may need updates when Craigslist redesigns.

### Google Places (google_places_connector.py)

**What it queries:**
- Google Places Text Search API to find real estate businesses
- Google Places Details API to get phone numbers, websites, reviews

**Search queries generated:**
- For sellers: "homes for sale by owner in {city}", "real estate agent selling homes", "property for sale"
- For buyers: "real estate buyer agent", "real estate agent in {city}", "property buyer agent"

**What you get:**
- Business/agent name
- Verified phone number
- Full formatted address
- Website URL
- Google Maps URL
- Rating and review count
- First review snippet (used for AI analysis)

**Cost:** Uses your Google API key. Google provides $200 free monthly credit. Each text search costs ~$0.032, each detail request costs ~$0.017. A search for 30 leads uses roughly $1-2 of API credit.

**Reliability:** Very reliable. Google Places API has 99.9% uptime and returns structured, verified data.

---

## AI Classification Details

Every lead goes through OpenAI GPT-4o-mini for enrichment. Here is what the AI evaluates:

### Intent Signals (what it classifies)

| Signal | Meaning | Example Triggers |
|--------|---------|-----------------|
| `fsbo` | For Sale By Owner | "by owner", "no agent", "FSBO" |
| `motivated_seller` | Urgent seller | "must sell", "make offer", "below market" |
| `pre_foreclosure` | Foreclosure risk | "foreclosure", "tax lien", "behind on payments" |
| `price_reduced` | Price dropped | "price reduced", "price drop", "new price" |
| `relocating` | Moving | "relocating", "job transfer", "moving out of state" |
| `first_time_buyer` | New buyer | "first home", "first time buyer", "pre-approved" |
| `investor` | Investment buyer | "cash buyer", "investment property", "rental income" |
| `downsizing` | Shrinking | "downsizing", "empty nest", "too much space" |
| `upgrading` | Growing | "upgrading", "growing family", "need more space" |
| `expired_listing` | Failed to sell | "expired listing", "back on market", "relisted" |
| `general` | No specific signal | Default when nothing specific is detected |

### Scoring

- **Urgency Score (0-100):** How time-sensitive is this lead? 80+ means they probably need to act within 30 days.
- **Quality Score (0-100):** How valuable is this lead for a real estate professional? Considers contact info availability, specificity of intent, and actionability.

### Cost per AI Call

GPT-4o-mini costs ~$0.15 per million input tokens. Each lead uses ~200-400 tokens. So 100 leads costs approximately $0.01-0.03. It is very cheap.

---

## Data Models

### RealEstateLead

| Field | Type | Description |
|-------|------|-------------|
| lead_id | string | 12-char unique ID (MD5 hash of source+url+title) |
| lead_type | "buyer" or "seller" | Classification of lead |
| name | string or null | Contact name or business name |
| phone | string or null | Formatted US phone: (512) 555-1234 |
| email | string or null | Email address if found |
| property_address | string or null | Full property/business address |
| city | string or null | City name |
| state | string or null | State abbreviation (TX, FL, etc.) |
| zip_code | string or null | 5-digit zip code |
| property_type | enum | single_family, condo, townhouse, multi_family, land, commercial, unknown |
| listing_price | float or null | Price in dollars |
| intent_signal | enum | One of 11 signals (see AI section) |
| urgency | enum | high, medium, low |
| urgency_score | int (0-100) | AI-assigned urgency score |
| quality_score | int (0-100) | AI-assigned quality score |
| timeline | string or null | "Within 30 days", "1-3 months", etc. |
| source | enum | craigslist, google_places |
| source_url | string or null | Original listing/maps URL |
| description | string or null | Listing text or business description |
| date_found | datetime | When the lead was discovered |
| ai_summary | string or null | One-sentence AI assessment |
| job_id | string or null | ID of the search job that found this lead |

### SearchRequest

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| lead_type | "buyer" or "seller" | required | What type of leads |
| location | string | required | US city, state, or zip |
| radius_miles | int (5-100) | 25 | Search radius |
| quantity | int (10-1000) | 30 | How many leads |
| sources | list of strings | ["craigslist", "google_places"] | Data sources to use |

---

## File Structure

```
real-estate-leads/
|
|-- main.py                           # FastAPI app entry point (port 8001)
|-- config.py                         # Pydantic settings, reads ../.env
|-- models.py                         # All Pydantic data models and enums
|-- database.py                       # Firestore DatabaseManager (singleton)
|-- requirements.txt                  # Python dependencies
|-- .gitignore                        # Ignores .env, __pycache__, etc.
|-- README.md                         # This file
|
|-- connectors/
|   |-- __init__.py
|   |-- base_connector.py             # Abstract base class for connectors
|   |-- craigslist_connector.py       # Craigslist housing section scraper
|   |-- google_places_connector.py    # Google Places API connector
|
|-- services/
|   |-- __init__.py
|   |-- search_orchestrator.py        # Master search pipeline coordinator
|   |-- ai_enrichment.py             # OpenAI GPT-4o-mini classification
|   |-- normalizer.py                # Raw data -> RealEstateLead conversion
|   |-- geocoding.py                 # Location validation (GeoPy + static)
|   |-- export_service.py            # CSV generation
|
|-- routers/
|   |-- __init__.py
|   |-- search.py                    # POST /search/start, GET /search/{id}
|   |-- leads.py                     # GET /leads, GET /leads/{id}
|   |-- export.py                    # GET /export/csv
|   |-- location.py                  # GET /location/autocomplete
|
|-- utils/
|   |-- __init__.py
|   |-- logger.py                    # Centralized logging
|   |-- helpers.py                   # Phone/email extraction, price parsing
|   |-- location_validator.py        # US state maps, Craigslist subdomains, city coords
|   |-- rate_limiter.py              # Async per-source rate limiting
|
|-- static/
|   |-- index.html                   # Dashboard HTML
|   |-- style.css                    # TruLeads styling
|   |-- app.js                       # Frontend logic + autocomplete
|
|-- tests/                           # (future test files)
```

---

## Configuration Reference

### Environment Variables

| Variable | Required | Example |
|----------|----------|---------|
| `OPENAI_API_KEY` | Yes | `sk-proj-abc123...` |
| `GOOGLE_API_KEY` | Yes | `AIzaSyC...` |
| `FIREBASE_CREDENTIAL_PATH` | Yes | `C:\path\to\firebase-adminsdk.json` |

### App Settings (config.py defaults)

| Setting | Default | Notes |
|---------|---------|-------|
| `openai_model` | `gpt-4o-mini` | Change to `gpt-4o` for better quality (more expensive) |
| `api_port` | `8001` | Change if port 8001 is occupied |
| `scraping_delay_seconds` | `3.0` | Increase if getting blocked by Craigslist |
| `default_radius_miles` | `25` | Default search radius |
| `default_quantity` | `30` | Default number of leads |

### Firestore Collections

| Collection | Documents | Purpose |
|-----------|-----------|---------|
| `real_estate_leads` | RealEstateLead records | All discovered leads, keyed by lead_id |
| `real_estate_search_jobs` | SearchJob records | Search history, keyed by job_id |

---

## Limitations and Honest Assessment

### Data Completeness
- **Phone numbers:** Available for ~90% of Google Places results, ~10-20% of Craigslist results
- **Email addresses:** Available for ~5-10% of all leads (only when posted in listing text)
- **Prices:** Available for most Craigslist real estate listings, not available from Google Places
- **Quantity:** Requesting 1000 leads from a small city will likely return far fewer. The tool returns what it actually finds.

### Scraping Risks
- Craigslist actively tries to block scrapers. You may get temporarily IP-blocked.
- The 3-second rate limit helps, but heavy usage from one IP may still get flagged.
- Craigslist redesigns their HTML periodically, which can break the parser.

### AI Accuracy
- The AI does not verify facts. It classifies based on text patterns.
- A listing saying "motivated seller" will get a high urgency score even if the seller changed their mind.
- The AI cannot detect sarcasm, humor, or misleading listings.
- Scores are relative within a batch, not absolute measures of lead quality.

### Legal Considerations
- Craigslist's Terms of Service prohibit automated access. Use at your own risk.
- Google Places API usage is fully legal under their Terms of Service.
- Do not use scraped contact info for automated calling/texting without proper consent (TCPA compliance).
- Always comply with CAN-SPAM for email outreach.

### What This Is Best For
This is a **lead discovery and research tool**, not a production-grade lead provider. Use it to find potential leads, then verify manually before outreach.

---

## Future Enhancements

These are planned but not yet built:

| Feature | Difficulty | Impact |
|---------|-----------|--------|
| RapidAPI Realtor.com connector | Medium | More listing data with structured fields |
| FSBO site connectors (forsalebyowner.com) | Medium | Direct seller leads with contact info |
| County assessor/public records | Hard | Property ownership, tax delinquency data |
| Excel export with formatting | Easy | Branded, formatted spreadsheets |
| Lead deduplication | Medium | Prevent duplicate contacts across searches |
| Historical lead tracking | Easy | Track which leads were already found |
| Census demographic enrichment | Easy | Add income/population context per zip |
| Email/SMS outreach integration | Medium | Direct outreach from dashboard |
| Saved searches / alerts | Medium | Run searches automatically on schedule |
| Proxy rotation for Craigslist | Medium | Avoid IP blocking on heavy usage |

---

## Troubleshooting

### Server won't start

**"ModuleNotFoundError":** Run `pip install -r requirements.txt` again.

**"OPENAI_API_KEY validation error":** Your `.env` file is not being found. Make sure it exists at `C:\Users\91734\Desktop\TruLeads\.env` with all three variables.

**"Port 8001 already in use":** Another process is using port 8001. Either kill it or change the port: `python -m uvicorn main:app --port 8002`.

### No results returned

**"Could not validate US location":** The location was not recognized. Use the autocomplete dropdown to select a known US city.

**Empty results from Craigslist:** The city may not have an active Craigslist real estate section, or Craigslist may be blocking your IP. Try Google Places only.

**Fewer leads than requested:** Not enough listings exist in that area from free sources. This is normal for smaller cities.

### Craigslist blocking

**HTTP 403 or empty pages:** Craigslist is blocking your IP. Wait 30-60 minutes and try again. You can also use only Google Places as a source.

### Google Places errors

**"REQUEST_DENIED":** Your Google API key does not have the Places API enabled. Go to Google Cloud Console > APIs & Services > Library > enable "Places API".

**"OVER_QUERY_LIMIT":** You have exceeded your Google API quota. Check your billing/quota at https://console.cloud.google.com.

### AI enrichment errors

**"AI returned invalid JSON":** This is logged as a warning. The lead will still be returned but without AI classification. Usually caused by very short or unusual listing text.

**OpenAI rate limit:** If you are searching for 500+ leads, OpenAI may rate-limit you. The system handles this gracefully but some leads may not get AI scores.

### Firebase errors

**"Failed to initialize Firestore":** Check that your Firebase credentials JSON file exists at the path in `FIREBASE_CREDENTIAL_PATH` and is valid.

**Leads not appearing in Firestore:** The app still works with in-memory storage if Firestore is unavailable. Check the server logs for Firebase errors.

---

## Quick Reference

```bash
# Start the server
cd C:\Users\91734\Desktop\TruLeads\real-estate-leads
python -m uvicorn main:app --port 8001 --reload

# Open dashboard
http://localhost:8001

# API docs
http://localhost:8001/docs

# Quick API test
curl -X POST http://localhost:8001/api/v1/search/start \
  -H "Content-Type: application/json" \
  -d '{"lead_type":"seller","location":"Austin, TX","radius_miles":25,"quantity":10}'
```

---

Built with FastAPI, OpenAI, Google Places API, Firebase, and BeautifulSoup.
