---
name: linkedin-matcher
description: LinkedIn job & company research assistant. Checks for Playwright, ensures LinkedIn login, collects user targeting info, then scrapes jobs, companies, and key people to build a markdown database for tracking applications and networking opportunities.
---

# LinkedIn Matcher Skill

## Overview

This skill automates LinkedIn job discovery, company research, and professional networking. It operates in a strict 4-step workflow:

1. **Validate Playwright** — confirm browser tools are available; if not, inform the user and ask for permission to add the missing tool.
2. **LinkedIn Login Check** — navigate to LinkedIn and verify the user is logged in; prompt for login if not.
3. **Collect User Targeting Info** — interview the user to understand their job target, CV skills, desired fields (SIRH, e-commerce, e-learning, etc.), location, and networking goals.
4. **Scrape & Build Database** — navigate to LinkedIn Jobs, collect job postings, company info, and key people to reach out to, then save everything to a structured markdown database.

## Database Structure

All data lives under `data/`:

```
data/
├── cv.md                          # user's CV or profile summary
├── target-profile.md              # collected targeting info from Step 3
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
└── fields/                        # industry/field tracking
    ├── sirh.md
    ├── ecommerce.md
    └── elearning.md
```

### Job File Template (`data/jobs/MM-YYYY/DD/company-job-title.md`)

```yaml
---
company: "Company Name"
job_title: "Job Title"
job_url: "https://www.linkedin.com/jobs/view/..."
location: "City, Country | Remote"
posted_date: "2026-06-20"
scraped_date: "2026-06-20"
applied: false
status: "not-applied"   # not-applied | applied | interview | rejected | offer
job_field: "SIRH"
tech_stack:
  - "Python"
  - "React"
  - "AWS"
match_score: "high"     # high | medium | low
people:
  - "John Doe"          # key contacts at this company
notes: ""
---
```

### Company File Template (`data/companies/company-name.md`)

```yaml
---
name: "Company Name"
website: "https://..."
industry: "SIRH"
company_size: "51-200"
location: "Paris, France"
first_seen: "2026-06-20"
field: "SIRH"           # sirh | ecommerce | elearning | fintech | etc.
---
```

Body:

```markdown
## Summary
What the company does, culture, recent news.

## Jobs from this company
- [Job Title](../jobs/06-2026/20/company-job-title.md)

## Key People
- [John Doe](../people/john-doe.md) — Engineering Manager
```

### People File Template (`data/people/firstname-lastname.md`)

```yaml
---
name: "John Doe"
company: "Company Name"
role: "Engineering Manager"
linkedin_url: "https://www.linkedin.com/in/..."
field: "SIRH"
first_seen: "2026-06-20"
connection_status: "not-connected"  # not-connected | pending | connected
---
```

Body:

```markdown
## Why Reach Out
- Hiring for roles that match our profile
- Active poster in the field

## Notes
- 2026-06-20: Sent connection request
```

### Field Tracking File (`data/fields/sirh.md`)

```markdown
# SIRH Field

## Companies
- [Company A](../companies/company-a.md)

## Jobs
- [Job Title](../jobs/06-2026/20/company-job.md)

## Key People
- [John Doe](../people/john-doe.md)
```

## Workflow

### Step 1 — Validate Playwright

Before doing anything, confirm the agent has access to the built-in `playwright_browser_*` tools.

- **Try a simple browser operation** (e.g., `playwright_browser_navigate` or `playwright_browser_snapshot`).
- **If the tool is missing or errors:**
  - Stop immediately.
  - Inform the user: *"The Playwright browser tool is not available in this environment. To use LinkedIn Matcher, you need to enable the Playwright MCP or browser toolset."*
  - Explain what they need to add (e.g., Playwright MCP server in `kilo.json` or their IDE's tool settings).
  - **Ask for permission** before attempting any installation or configuration changes.
  - **If the user declines or cannot add the tool:** fail gracefully and end the session.
- **If Playwright is available:** proceed to Step 2.

### Step 2 — LinkedIn Login Check

Navigate to LinkedIn and verify the user is authenticated.

```
playwright_browser_navigate(url="https://www.linkedin.com")
playwright_browser_snapshot()
```

- **If the snapshot shows a logged-in homepage** (feed, "My Network", messaging icons): proceed to Step 3.
- **If the snapshot shows a login page or guest homepage:**
  - Inform the user: *"You need to be logged in to LinkedIn for this skill to work. Please log in via the browser, or provide your credentials if you want me to attempt automated login."*
  - Wait for user action or credentials.
  - After login, re-verify with a snapshot.
  - **If the user cannot or will not log in:** fail and end the session.

### Step 3 — Collect User Targeting Info

**Before collecting new info, check if an existing `target-profile.md` is stale:**

1. Read `data/target-profile.md` if it exists.
2. If it exists and the user wants a DIFFERENT search (new role, new location, etc.), archive the old file (rename to `data/target-profile-YYYY-MM-DD.md`) and create a new one.
3. If the user wants to CONTINUE the same search, reuse the existing `target-profile.md`.

Interview the user to build a `target-profile.md`. Ask for:

1. **Job target / position** — What roles are they looking for? (e.g., "Senior Backend Engineer", "Product Manager", "DevOps")
2. **Skills & tech stack** — What technologies do they know? (e.g., Python, React, Kubernetes, AWS)
3. **Experience level** — Junior, mid, senior, lead?
4. **Location preferences** — City, country, remote/hybrid/onsite?
5. **Industry / field focus** — Any specific sectors? (SIRH, e-commerce, e-learning, FinTech, HealthTech, etc.)
6. **Networking goals** — Are they looking to connect with recruiters, hiring managers, engineers, or all of the above?
7. **CV / resume** — Ask them to provide their CV file or paste their profile summary.

Save the collected info to `data/target-profile.md`:

```yaml
---
position: "Senior Backend Engineer"
skills:
  - "Python"
  - "Django"
  - "PostgreSQL"
  - "AWS"
experience: "senior"
location: "Remote | Europe"
fields:
  - "SIRH"
  - "e-commerce"
  - "e-learning"
networking_target:
  - "hiring managers"
  - "tech leads"
  - "recruiters"
cv_file: "cv.pdf"
---
```

### Step 4 — Scrape & Build Database

#### 4.1 Navigate to LinkedIn Jobs

```
playwright_browser_navigate(url="https://www.linkedin.com/jobs")
playwright_browser_snapshot()
```

#### 4.2 Search with Collected Criteria

Use the targeting info from `target-profile.md` to fill search fields:
- **Keywords:** job title from target profile
- **Location:** from target profile
- **Filters:** experience level, remote option, date posted

#### Exact Date Filtering via URL (`f_TPR`)

LinkedIn's preset filters (Past 24 hours, Past week, Past month) may not match the user's exact request. When the user specifies an exact date range (e.g., "last 3 days", "last 5 days"), construct the search URL directly with the `f_TPR` parameter using the exact number of seconds:

| Date Range | `f_TPR` Value | Seconds |
|------------|---------------|---------|
| Past 24 hours | `r86400` | 86,400 |
| Past 3 days | `r259200` | 259,200 |
| Past 5 days | `r432000` | 432,000 |
| Past week | `r604800` | 604,800 |
| Past 2 weeks | `r1209600` | 1,209,600 |
| Past month | `r2592000` | 2,592,000 |

Formula: `seconds = days × 24 × 60 × 60`

Example URL for "last 3 days":
```
https://www.linkedin.com/jobs/search/?f_TPR=r259200&keywords=...&location=...
```

**Important:** Prefer `f_TPR` over clicking the UI filter dropdown when the user gives an exact number of days. The UI presets only offer fixed buckets (24h, week, month). The `f_TPR` parameter gives precise control and avoids over-fetching results.

#### 4.3 Collect Job Data

For each job card in the results:

1. **Click the job card** to open the detail panel.
2. **Extract:**
   - Job title
   - Company name
   - Location (onsite/remote/hybrid)
   - Posted date
   - Job description & requirements
   - Tech stack mentioned
   - Number of applicants (if visible)
3. **Compute `match_score`** (high / medium / low) against the user's CV and target profile.
4. **Save** to `data/jobs/MM-YYYY/DD/company-job-title.md`.
   - Extract `MM-YYYY` from `posted_date` (e.g., `2026-06-20` → `06-2026`)
   - Extract `DD` from `posted_date` (e.g., `2026-06-20` → `20`)
   - Sanitize the filename: `company-job-title.md` (lowercase, no date prefix, no special chars)

#### 4.4 Collect Company Data

For each unique company discovered:

1. **Click the company name** to go to the company page.
2. **Extract:**
   - Industry / sector
   - Company size
   - Headquarters location
   - Website
   - About / description
   - Current job openings count
3. **Classify the field** (SIRH, e-commerce, e-learning, etc.) based on the company page and description.
4. **Save** to `data/companies/company-name.md`.
5. **Update** the corresponding `data/fields/*.md` file to link this company.

#### 4.5 Collect Key People

On the company page or job posting:

1. **Look for people** who posted the job, are listed as hiring managers, or appear in the "Meet the team" section.
2. **Extract:**
   - Name
   - Role / title
   - LinkedIn profile URL
   - Connection to the job (poster, hiring manager, team member)
3. **Save** to `data/people/firstname-lastname.md`.
4. **Update** the company file and field file to link this person.

#### 4.6 Network Building

For each key person identified:
- Note why they are a good connection target (hiring manager, tech lead, recruiter in the field).
- Mark `connection_status: "not-connected"`.
- Prepare a personalized connection note referencing the job or mutual interest in the field.

## LinkedIn Jobs UI Reference

This section documents where to find specific elements on the LinkedIn Jobs page to minimize snapshot size and token consumption.

### Page Layout

LinkedIn Jobs uses a **two-panel layout**:
- **Left panel**: Job search results list (scrollable list of job cards)
- **Right panel**: Job detail panel (updates when a job card is clicked)

### Job List (Left Panel)

Each job card (`listitem`) contains these elements in a predictable structure:

| Data | Element Type | Location Pattern |
|------|-------------|------------------|
| Company logo | `img` | Inside the job card, first visual element |
| Job title | `link` containing `strong` | Clickable job title, e.g., `link "Full Stack Developer"` |
| Company name | `generic` text | Directly below the job title |
| Location | `listitem` inside `list` | E.g., "Amsterdam, Netherlands (Hybrid)" |
| Posted date | `time` element (preferred) or `generic` text | **Always prefer `time`:** E.g., `time "5 hours ago"`. Fallback to `generic`: "Within the past 24 hours" |
| Salary (if visible) | `generic` text | E.g., "$20/hr - $75/hr", "€70K/yr - €90K/yr". Extract from list view when visible. |
| Easy Apply badge | `generic` with `img` | Look for "Easy Apply" text + icon |
| Active indicators | `img` | "Actively reviewing applicants", "Promoted by hirer" |
| Job URL | `link` `/url` attribute | Relative URL: `/jobs/view/{JOB_ID}/...`. **Always prepend `https://www.linkedin.com`** to make a full URL. |

**Tip:** You can extract job title, company, location, and posted date from the job list without clicking into each job. Only click the job card when you need the full description.

**Priority signals to extract from list view (no click needed):**
- Salary: visible as `generic` text in some cards (e.g., "$20/hr - $75/hr")
- "Actively reviewing applicants" / "Promoted by hirer": High-engagement postings — prioritize these
- "Be an early applicant": Fresh posting with few applicants — good opportunity
- "X company alumni work here": Useful for networking and warm intros
- Easy Apply badge: One-click application — mark for quick follow-up

### Job Detail Panel (Right Panel)

When a job card is clicked, the detail panel updates. Key elements:

| Data | Element Type | Location Pattern |
|------|-------------|------------------|
| Job title | `heading` level 1 | Inside the detail panel header |
| Company name | `link` | Near the company logo |
| Location | `generic` text | Below company name, e.g., "EMEA · Remote · Full-time" |
| Posted date | `time` or `strong` text | **Prefer `time` element:** "5 hours ago". Fallback to `strong`: "Reposted 59 minutes ago" |
| Salary | `button` with `strong` | E.g., `button "$70K/yr - $90K/yr"` |
| Remote badge | `button` with `strong` | "Remote", "Hybrid", "On-site" |
| Job type | `button` with `strong` | "Full-time", "Contract", "Part-time" |
| Job description | `article` > `paragraph` | Inside `heading "About the job"` section |
| Requirements | `list` inside `article` | Bulleted lists under "Requirements" or "Qualifications" |
| About the company | `heading "About the company"` + `paragraph` | Company description, industry, size |
| Company size | `generic` text | E.g., "• 1,001-5,000 employees", "• 51-200 employees" |
| Industry | `generic` text | E.g., "Software Development", "Staffing and Recruiting" |
| Company followers | `generic` text | E.g., "159,004 followers" |
| Number of applicants | `generic` text | E.g., "97 people clicked apply", "Over 100 applicants" |
| Apply button | `link` or `button` | "Apply" or "Easy Apply" |

### Filter Bar

Filters are located in the **region "search filters"** above the job list:

| Filter | Button Text | Options |
|--------|-------------|---------|
| Jobs | `Filter by: Jobs` | Job categories |
| Date posted | `Date posted filter` | Any time, Past month, Past week, Past 24 hours |
| Experience level | `Experience level filter` | Internship, Entry level, Associate, Mid-Senior, Director, Executive |
| Company | `Company filter` | Company list (requires search) |
| Remote | `Remote filter` | On-site, Remote, Hybrid |
| Easy Apply | `Easy Apply filter` | Toggle (radio button) |

**Important:** The Date posted filter dropdown contains radio buttons. The available presets are: **Any time**, **Past month**, **Past week**, **Past 24 hours**. For exact day ranges (e.g., "last 3 days"), use the `f_TPR` URL parameter instead.

### Pagination

Pagination controls are at the bottom of the job list:
- **Page numbers**: `button "Page 1"`, `button "Page 2"`, etc.
- **Next/Previous**: `button "View next page"` / `button "View previous page"`
- Each page shows approximately **25 jobs**.
- URL parameter `start=25` for page 2, `start=50` for page 3, etc.

### Efficient Scraping Strategies

To minimize token consumption and time:

1. **Batch extract from job list first.** Before clicking any job card, take one snapshot of the job list and extract all visible job titles, companies, locations, and posted dates. This gives you ~25 jobs in a single snapshot.

2. **Click only for details.** Click individual job cards only when you need the full description, requirements, or company details. For jobs that are clearly low-match (e.g., wrong tech stack, wrong level), skip the detail click and create a brief file from the list data alone.

3. **Use URL for job ID.** The job URL from the list (`/jobs/view/{JOB_ID}/...`) gives you the `job_url` and `job_id` without needing to open the detail panel.

4. **Extract company info from the detail panel.** The company name, industry, and size are often visible in the detail panel's "About the company" section without needing to navigate to the company page. Only click into the company page if you need the full description, website, or people list.

5. **Use `playwright_browser_evaluate` for targeted extraction.** Instead of taking full snapshots repeatedly, use JavaScript evaluation to extract specific text from known elements. For example:
   ```javascript
   // Extract all job titles from the current page
   document.querySelectorAll('.job-card-container__link').map(el => el.innerText)
   ```

6. **Skip empty pages.** If a page has fewer than 5 job cards or the listitems are empty, stop pagination — you've reached the end of relevant results.

7. **Pause between pages.** Add a 2-second wait (`playwright_browser_wait_for(time=2)`) between page navigations to avoid rate-limiting and ensure the page fully loads.

### Common LinkedIn UI Patterns

- **"Reposted" tag:** If a job says "Reposted X hours ago", use the repost date as `posted_date`, not the original posting date.
- **"Verified" badge:** Jobs with a blue checkmark have `img` verification icon next to the title.
- **Salary visibility:** Not all jobs show salary. If visible, it's usually in the format "€X/yr - €Y/yr" or "$X/hr - $Y/hr".
- **"Actively reviewing applicants" / "Promoted by hirer"**: These indicate high-engagement postings. Good to prioritize.
- **"Be an early applicant"**: Fresh postings with few applicants. Good opportunity.
- **Company alumni count:** "X company alumni work here" — useful for networking and warm intros.
- **"Easy Apply"**: Indicates a one-click application. Mark this in the job file for quick follow-up.
- **"Responses managed off LinkedIn"**: Applications go to the company's external system. Plan for a longer application process.

## Critical Rules for Small Models

This section contains explicit rules that must be followed exactly. Do not improvise.

### 1. Deduplication — Check Before Creating

**Before creating ANY job file, check if it already exists.**

**Primary check:** Use the LinkedIn job URL as the unique identifier. Extract the job ID from the URL (`/jobs/view/{ID}/`). If this job ID already exists in any file in `data/jobs/`, skip it.

```
grep(pattern="jobs/view/4191119452", path="data/jobs")
```

**Fallback check:** If you cannot extract the job ID, search by company + job title:
```
glob(pattern="data/jobs/*/*/*company-name*.md")
```

**If a file already exists for the same job URL:** Do NOT create a new file. Skip it and move to the next job.

**If the job is "Reposted" (see Reposted Job Handling below):** Update the existing file's `posted_date` and append a note. Do NOT create a new file.

**Important:** The job URL is the most reliable deduplication key. Two jobs with the same `/jobs/view/{ID}/` URL are the SAME job, even if the posted dates differ.

### 2. Date Conversion — "X days ago" → ISO Date

LinkedIn shows relative dates like "2 days ago". You MUST convert them to absolute `YYYY-MM-DD` dates.

**Step 1:** Get today's date. Use the current date from the system: `2026-06-21` (or whatever today is).

**Step 2:** Read the relative date from the job card. Extract the number of days/hours/minutes.

**Step 3:** Look up the absolute date in this table. Do NOT calculate. Just read the table.

| If LinkedIn shows | Then `posted_date` is | If today is 2026-06-21 |
|-------------------|-----------------------|------------------------|
| "Within the past 24 hours" | today | 2026-06-21 |
| "X minutes ago" (any number) | today | 2026-06-21 |
| "X hours ago" (any number) | today | 2026-06-21 |
| "1 day ago" | today minus 1 day | 2026-06-20 |
| "2 days ago" | today minus 2 days | 2026-06-19 |
| "3 days ago" | today minus 3 days | 2026-06-18 |
| "4 days ago" | today minus 4 days | 2026-06-17 |
| "5 days ago" | today minus 5 days | 2026-06-16 |
| "6 days ago" | today minus 6 days | 2026-06-15 |
| "1 week ago" | today minus 7 days | 2026-06-14 |
| "2 weeks ago" | today minus 14 days | 2026-06-07 |
| "Reposted X days ago" | today minus X days | (same as above) |
| "Any time" | today | 2026-06-21 |
| Number not visible | today | 2026-06-21 |

**Fallback:** If the date is unclear or missing, always use `today`.

**Important:** The `posted_date` in the job file is NOT the same as the URL `f_TPR` parameter. The URL uses seconds (`r259200` = 3 days). The file uses `YYYY-MM-DD`. Both are needed but serve different purposes.

#### Alternative: Extract Dates from JSON (If Available on Other Sites)

**Note:** LinkedIn does NOT use JSON-LD or Schema.org structured data for job postings. The methods below are for OTHER job sites that do embed structured data. For LinkedIn, use the HTML `time` element method above.

**For sites that DO use JSON-LD:**

```javascript
// Extract job data from JSON-LD embedded in the page
const scripts = document.querySelectorAll('script[type="application/ld+json"]');
for (const script of scripts) {
  try {
    const data = JSON.parse(script.textContent);
    if (data['@type'] === 'JobPosting') {
      return {
        title: data.title,
        company: data.hiringOrganization?.name,
        datePosted: data.datePosted,  // ISO format: "2026-06-21"
        description: data.description,
        url: data.url
      };
    }
  } catch (e) {}
}
return null;
```

**Converting Unix timestamps:** If you get a Unix timestamp (e.g., `1750416000000`), divide by 1000 to get seconds, then convert to ISO date:
- `new Date(1750416000000).toISOString().split('T')[0]` → `"2026-06-20"`

**For LinkedIn specifically:** Always use the `time` element from the HTML snapshot. The JSON methods above will return null on LinkedIn pages.

### 3. Match Score Criteria — Explicit Rules

Use these exact criteria to assign `match_score`. Do not guess.

**HIGH match (must have at least 3 of these):**
- Primary tech stack matches user's top 3 skills (from target-profile.md)
- Location matches (Netherlands, remote EMEA, etc.)
- Experience level matches (junior/mid/senior aligns with user's years)
- Job title contains keywords from target profile
- Salary range is within user's expected range (if known)

**MEDIUM match (has 1-2 of the above, but not all):**
- Some tech stack overlap but not primary skills
- Location is close but not exact (e.g., Amsterdam instead of Rotterdam)
- Experience level is slightly off (e.g., "senior" when user is mid-level)
- Job title is related but not exact

**LOW match (none of the above, or has these red flags):**
- Primary tech stack is completely different (e.g., .NET when user is TypeScript)
- Location requires relocation (e.g., "Relocate to Dubai")
- Experience level is way off (e.g., "Lead" with 10+ years when user has 3)
- Job type is not what the user wants (e.g., contract when user wants full-time)
- Language requirement the user doesn't meet (e.g., Dutch fluency required)

**If unsure, default to MEDIUM.**

### 4. What to Skip vs What to Scrape

To save tokens and time, follow this priority system:

**SKIP the detail panel click (create brief file from list data only) if:**
- The job is LOW match based on title/company alone
- The job title is clearly wrong (e.g., "Email Developer", "QA Engineer", "Product Designer")
- The location requires relocation
- The job is a duplicate (see Deduplication)

**For skipped jobs, create a MINIMAL file with only:**
- `company`, `job_title`, `job_url`, `location`, `posted_date`, `match_score: low`, `status: not-applied`
- No description, no requirements, no detailed notes

**ALWAYS click the detail panel if:**
- The job is HIGH or MEDIUM match
- The tech stack is not obvious from the title
- You need to extract salary info
- The job is at a target company

### 5. Stop Conditions — When to Stop Scraping

Do NOT scrape indefinitely. Stop when ANY of these conditions is met:

1. **No more pages:** The next page button is disabled or missing, or the page has fewer than 3 job cards.
2. **Date range exceeded:** You've reached jobs older than the user's filter (e.g., past 3 days).
3. **User says stop:** The user interrupts or says "stop", "enough", "that's good".
4. **Duplicate threshold:** 80% of jobs on the current page are already in the database.
5. **Result limit:** You've scraped 5+ pages (≈125 jobs) — report to the user and ask if they want more.
6. **LinkedIn error:** The page shows "Something went wrong", "No jobs found", or a CAPTCHA.

When stopping, report immediately: *"Scraped X pages, Y new jobs. Stopped because [reason]."*

### 6. Error Handling & Recovery

**If LinkedIn shows an error page:**
- "Something went wrong" → Refresh the page (`playwright_browser_navigate` with the same URL)
- "No jobs found" → Report to user: "No jobs found for these criteria. Try different keywords or location."
- CAPTCHA / verification challenge → Stop immediately. Report: "LinkedIn detected automated activity. Please wait a few minutes and try again."
- Session expired / logged out → Go back to Step 2 (LinkedIn Login Check)
- Rate limit (page loads very slowly, repeated errors) → Stop. Report: "LinkedIn is rate-limiting. Wait 10+ minutes before scraping again."

**If the browser session crashes or times out:**
1. Note the last successfully scraped page and job
2. Restart from Step 1 (Validate Playwright)
3. Skip to the page where you left off using the `start=` URL parameter
4. Check for duplicates before creating new files

### 7. Empty or Broken Detail Panel

**After clicking a job card, the detail panel may show a loading state. Follow this exact procedure:**

1. Wait 2 seconds (`playwright_browser_wait_for(time=2)`)
2. Take a snapshot
3. **Check for these loading indicators in the snapshot:**
   - `alert "Loading job details"`
   - `generic` text containing "Loading"
   - Empty panel (no `heading`, no `article`, no paragraphs)
4. If any loading indicator is present, wait 3 more seconds (total 5 seconds)
5. Take another snapshot
6. If STILL loading or empty, **SKIP this job** — do not create a file
7. Report: "Skipped 1 job due to empty detail panel after 5 seconds"
8. Move to the next job card

**If the detail panel shows a DIFFERENT job than the one clicked:**
- This is a LinkedIn UI glitch
- Take note of the actual job title in the panel
- Create the file for the ACTUAL job shown in the panel, not the one you clicked

### 8. Reposted Job Handling

**If a job says "Reposted X hours/days ago":**
- The job URL is the SAME as the original posting
- **Do NOT create a new file.** Find the existing file and UPDATE it:
  - Update `posted_date` to the repost date (today minus X days)
  - Append to `notes`: "Reposted on [new date] (originally posted on [old date])"
- This is NOT a new job — it's the same job bumped to the top of search results

**If a job is NOT marked as "Reposted" but you already have a file for it:**
- Skip it (see Deduplication)
- Do NOT create a new file

### 9. Filename Sanitization — Exact Rules

**Rule:** `company-job-title.md` (lowercase, no spaces, no special chars except hyphens, max 80 chars)

**Steps:**
1. Take the company name + job title
2. Lowercase everything
3. Replace spaces with hyphens
4. Remove all characters except: `a-z`, `0-9`, `-`
5. Remove trailing hyphens
6. If longer than 80 chars, truncate at the last hyphen before 80
7. Add `.md` extension

**Examples:**
| Original | Filename |
|----------|----------|
| "Booking.com — Full Stack Software Engineer" | `booking-com-full-stack-software-engineer.md` |
| "DHL eCommerce Nederland — Senior Frontend Developer" | `dhl-ecommerce-nederland-senior-frontend-developer.md` |
| "iXceed Solutions — Email Developer" | `ixceed-solutions-email-developer.md` |
| "Interactivated Solutions — Senior Full-Stack Developer (React / Next.js / Node.js / React Native)" | `interactivated-solutions-senior-full-stack-developer-react-nextjs-nodejs.md` |

### 10. Truncated Job Titles

**If the job title in the list is truncated (ends with "..."):**
1. Click the job card to open the detail panel
2. The detail panel ALWAYS shows the full title in the `heading` level 1
3. Use the full title from the detail panel, not the truncated one

**If the title in the detail panel is also truncated or missing:**
- Use the URL path: `/jobs/view/1234567890/` — the job ID is sometimes the only identifier
- In the filename, use the company name + "unknown-title" + job ID
- In the `job_title` field, write: "Unknown (truncated in UI)"
- Add a note: "Title was truncated in LinkedIn UI"

### 11. Update Workflow — Marking Jobs as Applied

**When the user says they applied to a job:**
1. Find the existing job file using `glob` or `grep`
2. Read the file
3. Update ONLY these frontmatter fields:
   - `applied: true`
   - `status: "applied"` (or "interview", "rejected", "offer")
4. Append a note to the body:
   ```markdown
   ## Follow-up Notes
   - 2026-06-21: Applied via LinkedIn Easy Apply
   ```
5. Do NOT overwrite the entire file. Use `edit` to change only the frontmatter and append to the notes section.

**When the user says they got an interview / rejection / offer:**
- Same as above, but update `status` to the appropriate value
- Append a note with the date and outcome

### 12. "No Results" Handling

**If the search returns 0 results:**
1. Report to the user immediately: "No jobs found for [keywords] in [location] in the last [X days]."
2. Suggest alternatives:
   - Try broader keywords (e.g., "Software Engineer" instead of "Full Stack TypeScript")
   - Try a different location
   - Try a longer date range (e.g., past week instead of past 3 days)
   - Check if LinkedIn filters are too restrictive
3. Ask the user if they want to adjust the search criteria
4. Do NOT proceed to scraping if there are 0 results

### 13. End-of-Session Checklist

**Before ending the session, verify ALL of these:**

- [ ] Browser closed with `playwright_browser_close`
- [ ] All new job files created in correct `data/jobs/MM-YYYY/DD/` directories
- [ ] All new company files created in `data/companies/`
- [ ] All cross-references updated (company files link to job files, field files link to jobs)
- [ ] No duplicate files created
- [ ] Dashboard regenerated: `python .kilo/scripts/generate-dashboard.py`
- [ ] Summary reported to user with: total new jobs, high/medium/low counts, new companies, new people
- [ ] Any errors or skipped jobs noted in the report

### 14. File Write Verification

**After creating ANY file, verify it was written correctly:**

1. Use `read` to open the file immediately after writing
2. Verify the frontmatter is valid YAML (starts with `---`, ends with `---`)
3. Verify the `job_url` field contains a full URL starting with `https://`
4. If the file is corrupted or empty, delete it and rewrite

**Common write failures to watch for:**
- Empty file (0 bytes)
- Truncated frontmatter (missing `---` closing)
- Missing `job_url` or partial URL (not starting with `https://`)
- Special characters in filename that caused write failure

**If a write fails:**
1. Report the error: "Failed to write file for [job title]"
2. Try again with a sanitized filename
3. If it fails again, skip the job and continue

**If any item is NOT checked, do it before ending.**

## Guidelines

- **One entity = one file.** Jobs, companies, and people each get their own markdown file. Never overwrite.
- **Never delete historical data.** Update status fields (`applied`, `connection_status`, etc.) instead.
- **Use ISO dates** (`YYYY-MM-DD`) for all date fields.
- **Sanitize filenames:** lowercase, replace spaces with hyphens, strip special characters.
- **Always snapshot** before and after major interactions to verify state.
- **Respect rate limits.** Add small delays between page navigations to avoid being flagged.
- **Close the browser** with `playwright_browser_close` when the session ends.

## Example Session

**User:** *"I want to find senior backend roles in SIRH and e-commerce."*

**Agent:**
1. Checks Playwright — available.
2. Navigates to LinkedIn — user is logged in.
3. Asks for CV, skills, location, networking preferences → saves `target-profile.md`.
4. Searches LinkedIn Jobs for "senior backend engineer" + filters.
5. Scrapes 25 jobs, creates:
   - `data/jobs/MM-YYYY/DD/*.md` (25 files)
   - `data/companies/*.md` (12 unique companies)
   - `data/people/*.md` (18 key contacts)
   - `data/fields/sirh.md`, `data/fields/ecommerce.md`
6. Reports summary: *"Found 25 jobs across 12 companies. 8 high-match roles in SIRH, 7 in e-commerce. 18 people identified for networking. Database ready."*

### Dashboard

After scraping, you can generate an interactive visual dashboard of the entire database:

```bash
python .kilo/scripts/generate-dashboard.py
```

This produces a self-contained `dashboard.html` that opens in any browser. The dashboard includes:

- **Graph view** — Interactive network visualization of jobs, companies, people, fields, and dates
- **Filter sidebar** — Click to filter by field, company, month, day, or country
- **Table view** — Sortable list of all jobs with match scores and status
- **Stats bar** — Live counts of total jobs, high matches, applied, companies, people

To open the dashboard after generating:
```bash
open dashboard.html        # macOS
xdg-open dashboard.html    # Linux
start dashboard.html       # Windows
```

Or simply open `dashboard.html` in your browser.

## Tracking Capabilities

The database supports tracking across multiple dimensions:

| Dimension | How to Track | Files |
|-----------|-------------|-------|
| **By Date** | Navigate to `data/jobs/MM-YYYY/DD/` to see all jobs for a specific day | `data/jobs/06-2026/20/*.md` |
| **By Month** | Use the dashboard month filter or list all `MM-YYYY` directories | `data/jobs/06-2026/` |
| **By Company** | Open `data/companies/company-name.md` to see all jobs from that company | `data/companies/*.md` |
| **By Field** | Open `data/fields/field-name.md` to see all jobs in a sector | `data/fields/*.md` |
| **By Country** | Filter by location in the dashboard or grep for country names | Dashboard or `grep` |
| **By Match Score** | Filter dashboard by high/medium/low, or grep `match_score` | Dashboard or `grep` |
| **By Application Status** | Filter dashboard by status, or grep `status` in job files | Dashboard or `grep` |
| **By Person** | Open `data/people/firstname-lastname.md` to see their linked jobs | `data/people/*.md` |
| **By Tech Stack** | Search for specific technologies in job descriptions | `grep -r "React" data/jobs/` |

## Files

| Path | Description |
|------|-------------|
| `data/cv.md` | User's CV |
| `data/target-profile.md` | Collected targeting preferences |
| `data/jobs/MM-YYYY/DD/*.md` | Individual job postings |
| `data/companies/*.md` | Company profiles with linked jobs & people |
| `data/people/*.md` | Key contacts to network with |
| `data/fields/*.md` | Industry/field tracking (SIRH, e-commerce, e-learning, etc.) |
