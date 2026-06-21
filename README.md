# LinkedIn Matcher

A Kilo AI skill that automates LinkedIn job discovery, company research, and professional networking. It scrapes job postings, builds a structured markdown database, and generates an interactive visual dashboard to track applications and networking opportunities.

## Features

- **Automated Job Scraping** – Searches LinkedIn Jobs using your target criteria (role, skills, location, industry) and extracts job details, requirements, and tech stack.
- **Company Research** – Discovers and profiles companies posting relevant jobs, including industry, size, and culture.
- **Networking Tracker** – Identifies key people (hiring managers, recruiters, tech leads) to connect with and tracks connection status.
- **Smart Matching** – Scores each job as high/medium/low match against your CV and target profile.
- **Interactive Dashboard** – Generates a self-contained HTML dashboard with graph visualization, filters, and sortable tables.
- **Application Tracking** – Tracks application status (not-applied → applied → interview → rejected → offer) with date-stamped notes.
- **Multi-dimensional Views** – Browse jobs by date, company, field, country, match score, or tech stack.

## What This Skill Does

The skill runs a 4-step workflow when activated:

1. **Validate Playwright** – Confirms browser automation tools are available.
2. **LinkedIn Login Check** – Verifies you are logged in to LinkedIn.
3. **Collect Targeting Info** – Interviews you about desired role, skills, location, industry focus, and networking goals. Saves this to `data/target-profile.md`.
4. **Scrape & Build Database** – Searches LinkedIn Jobs, scrapes results, deduplicates, and writes structured markdown files to `data/`.

After scraping, you can generate a visual dashboard to explore everything interactively.

## Installation

This is a Kilo AI skill. To use it in your project:

1. Copy the `.kilo/skills/linkedin-matcher/` directory into your project's `.kilo/skills/` folder.
2. Ensure your `kilo.json` references the skills path:

   ```json
   {
     "skills": {
       "paths": ["./.kilo/skills"]
     }
   }
   ```
3. Install the dashboard generator dependency (Python 3 is required):

   ```bash
   # The dashboard generator is a standalone Python script with no external dependencies
   python .kilo/scripts/generate-dashboard.py
   ```

## Prerequisites

- **Kilo AI** with browser tools enabled (Playwright MCP or built-in browser toolset)
- **LinkedIn account** logged in via the browser session
- **Python 3** (for dashboard generation — no pip packages needed)

## Usage

1. Open a chat with Kilo and say something like:
   > "I want to find senior backend roles in SIRH and e-commerce."

2. The agent will:
   - Check Playwright and LinkedIn login
   - Ask about your CV, target role, skills, location, and networking goals
   - Scrape LinkedIn Jobs and build the database
   - Report a summary of found jobs, companies, and people

3. After a session, generate the dashboard:

   ```bash
   python .kilo/scripts/generate-dashboard.py
   open dashboard.html        # macOS
   xdg-open dashboard.html    # Linux
   start dashboard.html         # Windows
   ```

## Database Structure

All data lives under `data/`:

```
data/
├── cv.md                          # your CV or profile summary
├── target-profile.md              # collected targeting info
├── jobs/
│   ├── MM-YYYY/                   # month-year folder (e.g., 06-2026)
│   │   ├── DD/                    # day folder (e.g., 20)
│   │   │   ├── company-job-title.md
│   │   │   └── ...
│   │   └── ...
│   └── ...
├── companies/
│   ├── company-name.md
│   └── ...
├── people/
│   ├── firstname-lastname.md
│   └── ...
└── fields/
    ├── sirh.md
    ├── ecommerce.md
    └── elearning.md
```

### Job File Template

```yaml
---
company: "Company Name"
job_title: "Job Title"
job_url: "https://www.linkedin.com/jobs/view/..."
location: "City, Country | Remote"
posted_date: "2026-06-20"
scraped_date: "2026-06-20"
applied: false
status: "not-applied"
job_field: "SIRH"
tech_stack:
  - "Python"
  - "React"
  - "AWS"
match_score: "high"
people:
  - "John Doe"
notes: ""
---
```

### Company File Template

```yaml
---
name: "Company Name"
website: "https://..."
industry: "SIRH"
company_size: "51-200"
location: "Paris, France"
first_seen: "2026-06-20"
field: "SIRH"
---
```

### People File Template

```yaml
---
name: "John Doe"
company: "Company Name"
role: "Engineering Manager"
linkedin_url: "https://www.linkedin.com/in/..."
field: "SIRH"
first_seen: "2026-06-20"
connection_status: "not-connected"
---
```

## Dashboard

The generated `dashboard.html` is a self-contained file that opens in any browser. It includes:

- **Graph view** — Interactive Cytoscape network of jobs, companies, people, fields, and dates
- **Table view** — Sortable list of all jobs with match scores and status
- **Filter sidebar** — Click to filter by field, company, month, day, or country
- **Stats bar** — Live counts of total jobs, high matches, applied, companies, people
- **Click interactions** — Click any node to highlight connections and view details

## Tracking Capabilities

| Dimension | How to Track |
|-----------|-------------|
| **By Date** | `data/jobs/MM-YYYY/DD/` folders |
| **By Month** | Dashboard month filter or directory listing |
| **By Company** | `data/companies/company-name.md` |
| **By Field** | `data/fields/field-name.md` |
| **By Country** | Dashboard country filter or grep for location |
| **By Match Score** | Dashboard filter or grep `match_score` |
| **By Application Status** | Dashboard filter or grep `status` |
| **By Person** | `data/people/firstname-lastname.md` |
| **By Tech Stack** | `grep -r "React" data/jobs/` |

## Files

| Path | Description |
|------|-------------|
| `.kilo/skills/linkedin-matcher/SKILL.md` | Full skill definition with detailed scraping rules and workflows |
| `.kilo/scripts/generate-dashboard.py` | Python script that parses the markdown database and generates `dashboard.html` |
| `data/cv.md` | User's CV |
| `data/target-profile.md` | Collected targeting preferences |
| `data/jobs/MM-YYYY/DD/*.md` | Individual job postings |
| `data/companies/*.md` | Company profiles with linked jobs & people |
| `data/people/*.md` | Key contacts to network with |
| `data/fields/*.md` | Industry/field tracking |
| `dashboard.html` | Generated interactive dashboard (not committed) |

## License

MIT
