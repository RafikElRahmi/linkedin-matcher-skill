#!/usr/bin/env python3
"""
generate-dashboard.py
Parses the LinkedIn Matcher markdown database and generates an interactive
HTML dashboard with graph visualization, filters, and tracking views.

Usage:
    python .kilo/scripts/generate-dashboard.py

Output:
    dashboard.html (self-contained, opens in any browser)
"""

import os
import re
import glob
import json
from datetime import datetime
from pathlib import Path

# ─── CONFIG ──────────────────────────────────────────────────────────────
DATA_DIR = Path("data")
OUTPUT_FILE = Path("dashboard.html")


# ─── SIMPLE YAML PARSER (no external deps) ───────────────────────────────

def parse_frontmatter(text: str) -> dict:
    """Extract YAML frontmatter from markdown text."""
    match = re.match(r'^---\n(.*?)\n---\n', text, re.DOTALL)
    if not match:
        return {}

    lines = match.group(1).strip().split('\n')
    result = {}
    current_key = None
    current_list = []
    in_list = False

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue

        # List item
        if stripped.startswith('- '):
            if in_list and current_key:
                current_list.append(parse_value(stripped[2:].strip()))
            continue

        # Key: value line
        key_match = re.match(r'^([\w_]+):\s*(.*)$', stripped)
        if key_match:
            # Save previous list if any
            if in_list and current_key and current_list:
                result[current_key] = current_list
                current_list = []
                in_list = False

            key, value = key_match.group(1), key_match.group(2).strip()
            current_key = key

            if value == '':
                # Check next line for list
                in_list = True
                current_list = []
            else:
                result[key] = parse_value(value)
                in_list = False
                current_key = None

    # Save last list if any
    if in_list and current_key and current_list:
        result[current_key] = current_list

    return result


def parse_value(value: str):
    """Parse a YAML value to Python type."""
    value = value.strip()
    if not value or value == '""' or value == "''":
        return ""
    if value.lower() == 'true':
        return True
    if value.lower() == 'false':
        return False
    if value.lower() == 'null':
        return None
    # Remove quotes
    if (value.startswith('"') and value.endswith('"')) or \
       (value.startswith("'") and value.endswith("'")):
        return value[1:-1]
    return value


# ─── LOAD DATA ─────────────────────────────────────────────────────────────

def load_jobs() -> list:
    """Load all job files from data/jobs/MM-YYYY/DD/*.md"""
    jobs = []
    job_pattern = str(DATA_DIR / "jobs" / "*" / "*" / "*.md")
    for path in glob.glob(job_pattern):
        p = Path(path)
        parts = p.relative_to(DATA_DIR / "jobs").parts
        if len(parts) >= 3:
            month_year = parts[0]
            day = parts[1]
            date_key = f"{month_year}/{day}"
        else:
            month_year, day, date_key = "unknown", "unknown", "unknown"

        content = p.read_text(encoding="utf-8")
        fm = parse_frontmatter(content)
        if fm:
            fm['_source_path'] = str(p)
            fm['_date_key'] = date_key
            fm['_month_year'] = month_year
            fm['_day'] = day
            fm['_slug'] = p.stem
            jobs.append(fm)
    return jobs


def load_companies() -> list:
    """Load all company files from data/companies/*.md"""
    companies = []
    for path in glob.glob(str(DATA_DIR / "companies" / "*.md")):
        p = Path(path)
        content = p.read_text(encoding="utf-8")
        fm = parse_frontmatter(content)
        if fm:
            fm['_source_path'] = str(p)
            fm['_slug'] = p.stem
            companies.append(fm)
    return companies


def load_people() -> list:
    """Load all people files from data/people/*.md"""
    people = []
    for path in glob.glob(str(DATA_DIR / "people" / "*.md")):
        p = Path(path)
        content = p.read_text(encoding="utf-8")
        fm = parse_frontmatter(content)
        if fm:
            fm['_source_path'] = str(p)
            fm['_slug'] = p.stem
            people.append(fm)
    return people


# ─── BUILD GRAPH ───────────────────────────────────────────────────────────

def slugify(text: str) -> str:
    return re.sub(r'[^\w\-]', '-', text.lower()).strip('-')


def extract_country(location: str) -> str:
    """Extract country from location string."""
    location = re.sub(r'\s*\([^)]*\)', '', location)
    parts = [p.strip() for p in location.split(',')]
    if len(parts) >= 2:
        return parts[-1]
    return parts[0] if parts else ""


def build_graph(jobs, companies, people):
    """Build a Cytoscape-compatible graph structure."""
    nodes = []
    edges = []
    node_ids = set()

    def add_node(node_id, label, node_type, **data):
        if node_id not in node_ids:
            node_ids.add(node_id)
            nodes.append({"id": node_id, "label": label, "type": node_type, **data})

    def add_edge(source, target, edge_type):
        if source in node_ids and target in node_ids:
            edges.append({"source": source, "target": target, "type": edge_type})

    # ── PHASE 1: Create ALL nodes first ──

    # Job nodes
    for job in jobs:
        job_id = f"job-{job['_slug']}"
        add_node(
            job_id,
            job.get("job_title", "Unknown Job"),
            "job",
            company=job.get("company", ""),
            field=job.get("job_field", ""),
            location=job.get("location", ""),
            posted_date=job.get("posted_date", ""),
            match_score=job.get("match_score", "medium"),
            status=job.get("status", "not-applied"),
            month_year=job.get("_month_year", ""),
            day=job.get("_day", ""),
            date_key=job.get("_date_key", ""),
            url=job.get("job_url", "")
        )

    # Company nodes
    for comp in companies:
        comp_id = f"company-{comp['_slug']}"
        add_node(
            comp_id,
            comp.get("name", "Unknown Company"),
            "company",
            industry=comp.get("industry", ""),
            size=comp.get("company_size", ""),
            location=comp.get("location", ""),
            field=comp.get("field", ""),
            website=comp.get("website", "")
        )

    # People nodes
    for person in people:
        person_id = f"person-{person['_slug']}"
        add_node(
            person_id,
            person.get("name", "Unknown Person"),
            "person",
            company=person.get("company", ""),
            role=person.get("role", ""),
            field=person.get("field", ""),
            connection_status=person.get("connection_status", "not-connected")
        )

    # Meta nodes (days, months, fields, countries) - ensure they exist
    for job in jobs:
        if job.get("_date_key"):
            add_node(f"day-{job['_date_key']}", job["_date_key"], "day", date_key=job["_date_key"])
        if job.get("_month_year"):
            add_node(f"month-{job['_month_year']}", job["_month_year"], "month", month_year=job["_month_year"])
        if job.get("job_field"):
            add_node(f"field-{slugify(job['job_field'])}", job["job_field"], "field")
        country = extract_country(job.get("location", ""))
        if country:
            add_node(f"country-{slugify(country)}", country, "country")

    # ── PHASE 2: Create ALL edges now that all nodes exist ──

    for job in jobs:
        job_id = f"job-{job['_slug']}"

        if job.get("company"):
            comp_id = f"company-{slugify(job['company'])}"
            add_edge(job_id, comp_id, "belongs_to")

        if job.get("job_field"):
            field_id = f"field-{slugify(job['job_field'])}"
            add_edge(job_id, field_id, "in_field")

        if job.get("_date_key"):
            day_id = f"day-{job['_date_key']}"
            add_edge(job_id, day_id, "posted_on")

        if job.get("_month_year"):
            month_id = f"month-{job['_month_year']}"
            add_edge(job_id, month_id, "posted_in")

        country = extract_country(job.get("location", ""))
        if country:
            country_id = f"country-{slugify(country)}"
            add_edge(job_id, country_id, "in_country")

    for person in people:
        person_id = f"person-{person['_slug']}"
        if person.get("company"):
            comp_id = f"company-{slugify(person['company'])}"
            add_edge(person_id, comp_id, "works_at")
        if person.get("field"):
            field_id = f"field-{slugify(person['field'])}"
            add_edge(person_id, field_id, "in_field")

    return {"nodes": nodes, "edges": edges}


# ─── STATS ─────────────────────────────────────────────────────────────────

def compute_stats(jobs, companies, people):
    stats = {
        "total_jobs": len(jobs),
        "total_companies": len(companies),
        "total_people": len(people),
        "high_match_jobs": sum(1 for j in jobs if j.get("match_score") == "high"),
        "medium_match_jobs": sum(1 for j in jobs if j.get("match_score") == "medium"),
        "low_match_jobs": sum(1 for j in jobs if j.get("match_score") == "low"),
        "applied_jobs": sum(1 for j in jobs if j.get("applied") is True),
        "not_applied_jobs": sum(1 for j in jobs if j.get("applied") is False),
        "remote_jobs": sum(1 for j in jobs if "remote" in j.get("location", "").lower()),
    }

    field_counts = {}
    for j in jobs:
        f = j.get("job_field", "Unknown")
        field_counts[f] = field_counts.get(f, 0) + 1
    stats["jobs_by_field"] = field_counts

    company_counts = {}
    for j in jobs:
        c = j.get("company", "Unknown")
        company_counts[c] = company_counts.get(c, 0) + 1
    stats["jobs_by_company"] = company_counts

    month_counts = {}
    for j in jobs:
        m = j.get("_month_year", "Unknown")
        month_counts[m] = month_counts.get(m, 0) + 1
    stats["jobs_by_month"] = month_counts

    day_counts = {}
    for j in jobs:
        d = j.get("_date_key", "Unknown")
        day_counts[d] = day_counts.get(d, 0) + 1
    stats["jobs_by_day"] = day_counts

    return stats


# ─── HTML GENERATION ───────────────────────────────────────────────────────

def generate_html(graph, stats, jobs, companies, people):
    nodes_json = json.dumps(graph["nodes"])
    edges_json = json.dumps(graph["edges"])
    stats_json = json.dumps(stats)
    jobs_json = json.dumps(jobs)

    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>LinkedIn Matcher Dashboard</title>
<script src="https://unpkg.com/cytoscape@3.26.0/dist/cytoscape.min.js"></script>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    background: #0f172a;
    color: #e2e8f0;
    height: 100vh;
    overflow: hidden;
  }}
  .layout {{
    display: grid;
    grid-template-columns: 260px 1fr;
    grid-template-rows: 50px 1fr;
    height: 100vh;
  }}
  .header {{
    grid-column: 1 / -1;
    background: #1e293b;
    border-bottom: 1px solid #334155;
    display: flex;
    align-items: center;
    padding: 0 20px;
    justify-content: space-between;
  }}
  .header h1 {{ font-size: 16px; color: #38bdf8; }}
  .header .stats-row {{
    display: flex;
    gap: 20px;
    font-size: 12px;
  }}
  .header .stat {{ color: #94a3b8; }}
  .header .stat strong {{ color: #e2e8f0; margin-left: 4px; }}
  .sidebar {{
    background: #1e293b;
    border-right: 1px solid #334155;
    overflow-y: auto;
    padding: 15px;
  }}
  .sidebar h3 {{
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    color: #64748b;
    margin: 15px 0 8px;
  }}
  .sidebar h3:first-child {{ margin-top: 0; }}
  .filter-group {{
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin-bottom: 10px;
  }}
  .filter-chip {{
    background: #334155;
    border: 1px solid #475569;
    border-radius: 12px;
    padding: 4px 10px;
    font-size: 11px;
    cursor: pointer;
    transition: all 0.2s;
    color: #cbd5e1;
  }}
  .filter-chip:hover {{ background: #475569; }}
  .filter-chip.active {{
    background: #38bdf8;
    color: #0f172a;
    border-color: #38bdf8;
    font-weight: 600;
  }}
  .filter-chip .count {{
    margin-left: 4px;
    opacity: 0.7;
  }}
  .main {{
    display: grid;
    grid-template-rows: 1fr 200px;
    overflow: hidden;
  }}
  #graph {{
    background: #0f172a;
    position: relative;
  }}
  .panel {{
    background: #1e293b;
    border-top: 1px solid #334155;
    overflow-y: auto;
    padding: 15px;
  }}
  .panel h3 {{
    font-size: 12px;
    color: #64748b;
    text-transform: uppercase;
    margin-bottom: 10px;
  }}
  .table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 12px;
  }}
  .table th {{
    text-align: left;
    padding: 6px 10px;
    color: #64748b;
    font-weight: 500;
    border-bottom: 1px solid #334155;
  }}
  .table td {{
    padding: 6px 10px;
    border-bottom: 1px solid #1e293b;
    color: #cbd5e1;
  }}
  .table tr:hover td {{ background: #334155; }}
  .badge {{
    display: inline-block;
    padding: 2px 8px;
    border-radius: 10px;
    font-size: 10px;
    font-weight: 600;
    text-transform: uppercase;
  }}
  .badge-high {{ background: #22c55e33; color: #22c55e; }}
  .badge-medium {{ background: #f59e0b33; color: #f59e0b; }}
  .badge-low {{ background: #ef444433; color: #ef4444; }}
  .badge-applied {{ background: #38bdf833; color: #38bdf8; }}
  .badge-not-applied {{ background: #64748b33; color: #94a3b8; }}
  .info-box {{
    position: absolute;
    top: 10px;
    right: 10px;
    background: #1e293bee;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 12px;
    max-width: 280px;
    font-size: 12px;
    display: none;
    z-index: 10;
  }}
  .info-box.visible {{ display: block; }}
  .info-box h4 {{ color: #38bdf8; margin-bottom: 6px; }}
  .info-box p {{ margin: 3px 0; color: #94a3b8; }}
  .info-box a {{ color: #38bdf8; }}
  .legend {{
    position: absolute;
    bottom: 10px;
    left: 10px;
    background: #1e293bee;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 10px;
    font-size: 11px;
  }}
  .legend-item {{
    display: flex;
    align-items: center;
    gap: 6px;
    margin: 4px 0;
  }}
  .legend-dot {{
    width: 10px;
    height: 10px;
    border-radius: 50%;
  }}
  .view-tabs {{
    display: flex;
    gap: 8px;
    margin-bottom: 12px;
  }}
  .view-tab {{
    background: #334155;
    border: 1px solid #475569;
    border-radius: 6px;
    padding: 6px 14px;
    font-size: 12px;
    cursor: pointer;
    color: #94a3b8;
  }}
  .view-tab.active {{
    background: #38bdf8;
    color: #0f172a;
    font-weight: 600;
  }}
  #table-view {{ display: none; }}
  #table-view.visible {{ display: block; }}
  #graph-view {{ display: block; }}
  #graph-view.hidden {{ display: none; }}
  .search-box {{
    width: 100%;
    padding: 6px 10px;
    border: 1px solid #334155;
    border-radius: 6px;
    background: #0f172a;
    color: #e2e8f0;
    font-size: 12px;
    margin-bottom: 10px;
  }}
  .search-box::placeholder {{ color: #64748b; }}
  .clear-btn {{
    background: #ef4444;
    color: white;
    border: none;
    border-radius: 6px;
    padding: 6px 12px;
    font-size: 11px;
    cursor: pointer;
    margin-top: 10px;
    width: 100%;
  }}
  .clear-btn:hover {{ background: #dc2626; }}
  .cy-container {{ width: 100%; height: 100%; }}
</style>
</head>
<body>
<div class="layout">
  <div class="header">
    <h1>LinkedIn Matcher Dashboard</h1>
    <div class="stats-row">
      <span class="stat">Jobs:<strong id="stat-jobs">{stats['total_jobs']}</strong></span>
      <span class="stat">High Match:<strong id="stat-high">{stats['high_match_jobs']}</strong></span>
      <span class="stat">Applied:<strong id="stat-applied">{stats['applied_jobs']}</strong></span>
      <span class="stat">Companies:<strong>{stats['total_companies']}</strong></span>
      <span class="stat">People:<strong>{stats['total_people']}</strong></span>
    </div>
  </div>

  <div class="sidebar">
    <h3>Search</h3>
    <input type="text" class="search-box" id="searchInput" placeholder="Search jobs, companies...">

    <h3>Views</h3>
    <div class="view-tabs">
      <div class="view-tab active" onclick="switchView('graph')">Graph</div>
      <div class="view-tab" onclick="switchView('table')">Table</div>
    </div>

    <h3>Filter by Field</h3>
    <div class="filter-group" id="fieldFilters"></div>

    <h3>Filter by Company</h3>
    <div class="filter-group" id="companyFilters"></div>

    <h3>Filter by Month</h3>
    <div class="filter-group" id="monthFilters"></div>

    <h3>Filter by Day</h3>
    <div class="filter-group" id="dayFilters"></div>

    <h3>Filter by Country</h3>
    <div class="filter-group" id="countryFilters"></div>

    <button class="clear-btn" onclick="clearFilters()">Clear All Filters</button>
  </div>

  <div class="main">
    <div id="graph-view">
      <div id="graph" class="cy-container"></div>
      <div class="info-box" id="infoBox">
        <h4 id="infoTitle">Node</h4>
        <div id="infoBody"></div>
      </div>
      <div class="legend">
        <div class="legend-item"><div class="legend-dot" style="background:#22c55e"></div>Job (High Match)</div>
        <div class="legend-item"><div class="legend-dot" style="background:#f59e0b"></div>Job (Medium Match)</div>
        <div class="legend-item"><div class="legend-dot" style="background:#ef4444"></div>Job (Low Match)</div>
        <div class="legend-item"><div class="legend-dot" style="background:#3b82f6"></div>Company</div>
        <div class="legend-item"><div class="legend-dot" style="background:#a855f7"></div>Field</div>
        <div class="legend-item"><div class="legend-dot" style="background:#f97316"></div>Person</div>
        <div class="legend-item"><div class="legend-dot" style="background:#64748b"></div>Day / Month / Country</div>
      </div>
    </div>

    <div id="table-view">
      <div class="panel">
        <h3>Jobs</h3>
        <table class="table" id="jobsTable">
          <thead><tr>
            <th>Date</th><th>Company</th><th>Title</th><th>Location</th><th>Field</th><th>Match</th><th>Status</th>
          </tr></thead>
          <tbody id="jobsTableBody"></tbody>
        </table>
      </div>
    </div>
  </div>
</div>

<script>
const nodes = {nodes_json};
const edges = {edges_json};
const stats = {stats_json};
const allJobs = {jobs_json};

let cy;
let activeFilters = {{ field: null, company: null, month: null, day: null, country: null, search: null }};

const colors = {{
  job_high: '#22c55e',
  job_medium: '#f59e0b',
  job_low: '#ef4444',
  job_applied: '#38bdf8',
  company: '#3b82f6',
  field: '#a855f7',
  person: '#f97316',
  day: '#64748b',
  month: '#64748b',
  country: '#14b8a6'
}};

function getNodeColor(node) {{
  if (node.type === 'job') {{
    if (node.status === 'applied') return colors.job_applied;
    if (node.match_score === 'high') return colors.job_high;
    if (node.match_score === 'medium') return colors.job_medium;
    return colors.job_low;
  }}
  return colors[node.type] || '#94a3b8';
}}

function initGraph() {{
  cy = cytoscape({{
    container: document.getElementById('graph'),
    elements: [
      ...nodes.map(n => ({{ data: {{ ...n }} }})),
      ...edges.map(e => ({{ data: {{ ...e }} }}))
    ],
    style: [
      {{ selector: 'node', style: {{ 'background-color': '#475569', 'label': 'data(label)', 'width': 12, 'height': 12, 'font-size': '10px', 'color': '#94a3b8', 'text-valign': 'bottom', 'text-halign': 'center', 'text-margin-y': 4 }} }},
      {{ selector: 'node[type="job"]', style: {{ 'width': 18, 'height': 18, 'background-color': ele => getNodeColor(ele.data()) }} }},
      {{ selector: 'node[type="company"]', style: {{ 'width': 24, 'height': 24, 'background-color': colors.company }} }},
      {{ selector: 'node[type="field"]', style: {{ 'width': 20, 'height': 20, 'background-color': colors.field, 'shape': 'diamond' }} }},
      {{ selector: 'node[type="person"]', style: {{ 'width': 14, 'height': 14, 'background-color': colors.person, 'shape': 'triangle' }} }},
      {{ selector: 'node[type="day"], node[type="month"], node[type="country"]', style: {{ 'width': 16, 'height': 16, 'background-color': colors.day, 'shape': 'rectangle' }} }},
      {{ selector: 'edge', style: {{ 'width': 1, 'line-color': '#334155', 'opacity': 0.4 }} }},
      {{ selector: ':selected', style: {{ 'border-width': 3, 'border-color': '#38bdf8' }} }}
    ],
    layout: {{ name: 'cose', padding: 20, componentSpacing: 80, nodeRepulsion: 4000, idealEdgeLength: 60, animate: false }},
    wheelSensitivity: 0.2,
    minZoom: 0.1,
    maxZoom: 3
  }});

  cy.on('tap', 'node', function(evt) {{
    const node = evt.target.data();
    showInfo(node);
    highlightConnected(node.id);
  }});

  cy.on('tap', function(evt) {{
    if (evt.target === cy) clearHighlight();
  }});
}}

function highlightConnected(nodeId) {{
  const connected = cy.elements().bfs({{ roots: '#' + nodeId, directed: false }}).connectedNodes();
  const connectedEdges = connected.connectedEdges();
  cy.elements().not(connected).not(connectedEdges).animate({{ style: {{ opacity: 0.1 }} }}, 200);
  connected.animate({{ style: {{ opacity: 1 }} }}, 200);
  connectedEdges.animate({{ style: {{ opacity: 0.8, 'line-color': '#38bdf8' }} }}, 200);
}}

function clearHighlight() {{
  cy.elements().animate({{ style: {{ opacity: 1, 'line-color': '#334155' }} }}, 200);
  document.getElementById('infoBox').classList.remove('visible');
}}

function showInfo(node) {{
  const box = document.getElementById('infoBox');
  const title = document.getElementById('infoTitle');
  const body = document.getElementById('infoBody');
  title.textContent = node.label || node.id;
  let html = `<p><strong>Type:</strong> ${{node.type}}</p>`;
  if (node.type === 'job') {{
    html += `<p><strong>Company:</strong> ${{node.company}}</p>`;
    html += `<p><strong>Field:</strong> ${{node.field}}</p>`;
    html += `<p><strong>Location:</strong> ${{node.location}}</p>`;
    html += `<p><strong>Match:</strong> ${{node.match_score}}</p>`;
    html += `<p><strong>Status:</strong> ${{node.status}}</p>`;
    if (node.url) html += `<p><a href="${{node.url}}" target="_blank">View on LinkedIn ↗</a></p>`;
  }} else if (node.type === 'company') {{
    html += `<p><strong>Industry:</strong> ${{node.industry}}</p>`;
    html += `<p><strong>Size:</strong> ${{node.size}}</p>`;
    html += `<p><strong>Location:</strong> ${{node.location}}</p>`;
  }} else if (node.type === 'person') {{
    html += `<p><strong>Company:</strong> ${{node.company}}</p>`;
    html += `<p><strong>Role:</strong> ${{node.role}}</p>`;
    html += `<p><strong>Connection:</strong> ${{node.connection_status}}</p>`;
  }} else if (node.type === 'field') {{
    html += `<p>Click to see all jobs in this field</p>`;
  }} else if (node.type === 'day') {{
    html += `<p>Click to see all jobs posted on this day</p>`;
  }} else if (node.type === 'month') {{
    html += `<p>Click to see all jobs posted this month</p>`;
  }} else if (node.type === 'country') {{
    html += `<p>Click to see all jobs in this country</p>`;
  }}
  body.innerHTML = html;
  box.classList.add('visible');
}}

function applyFilters() {{
  let visibleIds = new Set(nodes.map(n => n.id));

  if (activeFilters.field) {{
    const jobIds = new Set(nodes.filter(n => n.type === 'job' && n.field === activeFilters.field).map(n => n.id));
    const fieldId = 'field-' + activeFilters.field.toLowerCase().replace(/[^\\w-]/g, '-');
    visibleIds = new Set([...visibleIds].filter(id => jobIds.has(id) || id === fieldId));
  }}
  if (activeFilters.company) {{
    const jobIds = new Set(nodes.filter(n => n.type === 'job' && n.company === activeFilters.company).map(n => n.id));
    const compId = 'company-' + activeFilters.company.toLowerCase().replace(/[^\\w-]/g, '-');
    visibleIds = new Set([...visibleIds].filter(id => jobIds.has(id) || id === compId));
  }}
  if (activeFilters.month) {{
    const jobIds = new Set(nodes.filter(n => n.type === 'job' && n.month_year === activeFilters.month).map(n => n.id));
    const monthId = 'month-' + activeFilters.month;
    visibleIds = new Set([...visibleIds].filter(id => jobIds.has(id) || id === monthId));
  }}
  if (activeFilters.day) {{
    const jobIds = new Set(nodes.filter(n => n.type === 'job' && n.date_key === activeFilters.day).map(n => n.id));
    const dayId = 'day-' + activeFilters.day;
    visibleIds = new Set([...visibleIds].filter(id => jobIds.has(id) || id === dayId));
  }}
  if (activeFilters.country) {{
    const jobIds = new Set(nodes.filter(n => n.type === 'job' && n.location && n.location.toLowerCase().includes(activeFilters.country.toLowerCase())).map(n => n.id));
    const countryId = 'country-' + activeFilters.country.toLowerCase().replace(/[^\\w-]/g, '-');
    visibleIds = new Set([...visibleIds].filter(id => jobIds.has(id) || id === countryId));
  }}
  if (activeFilters.search) {{
    const term = activeFilters.search.toLowerCase();
    const jobIds = new Set(nodes.filter(n => n.type === 'job' && (n.label.toLowerCase().includes(term) || (n.company && n.company.toLowerCase().includes(term)))).map(n => n.id));
    visibleIds = new Set([...visibleIds].filter(id => jobIds.has(id)));
  }}

  cy.nodes().forEach(node => {{
    if (visibleIds.has(node.id())) {{
      node.style('opacity', 1);
      node.connectedEdges().style('opacity', 0.4);
    }} else {{
      node.style('opacity', 0.05);
      node.connectedEdges().style('opacity', 0.05);
    }}
  }});

  updateTable([...visibleIds].map(id => nodes.find(n => n.id === id)).filter(n => n && n.type === 'job'));
}}

function updateTable(jobNodes) {{
  const tbody = document.getElementById('jobsTableBody');
  tbody.innerHTML = jobNodes.map(j => `
    <tr>
      <td>${{j.posted_date}}</td>
      <td>${{j.company}}</td>
      <td><a href="${{j.url || '#'}}" target="_blank">${{j.label}}</a></td>
      <td>${{j.location}}</td>
      <td>${{j.field}}</td>
      <td><span class="badge badge-${{j.match_score}}">${{j.match_score}}</span></td>
      <td><span class="badge badge-${{j.status}}">${{j.status}}</span></td>
    </tr>
  `).join('');
}}

function buildFilters() {{
  const fields = Object.entries(stats.jobs_by_field).sort((a, b) => b[1] - a[1]);
  document.getElementById('fieldFilters').innerHTML = fields.map(([f, c]) =>
    `<div class="filter-chip" onclick="toggleFilter('field', '${{f.replace(/'/g, "\\'")}}')">${{f}}<span class="count">${{c}}</span></div>`
  ).join('');

  const companies = Object.entries(stats.jobs_by_company).sort((a, b) => b[1] - a[1]).slice(0, 20);
  document.getElementById('companyFilters').innerHTML = companies.map(([c, count]) =>
    `<div class="filter-chip" onclick="toggleFilter('company', '${{c.replace(/'/g, "\\'")}}')">${{c}}<span class="count">${{count}}</span></div>`
  ).join('');

  const months = Object.entries(stats.jobs_by_month).sort();
  document.getElementById('monthFilters').innerHTML = months.map(([m, c]) =>
    `<div class="filter-chip" onclick="toggleFilter('month', '${{m}}')">${{m}}<span class="count">${{c}}</span></div>`
  ).join('');

  const days = Object.entries(stats.jobs_by_day).sort();
  document.getElementById('dayFilters').innerHTML = days.map(([d, c]) =>
    `<div class="filter-chip" onclick="toggleFilter('day', '${{d}}')">${{d}}<span class="count">${{c}}</span></div>`
  ).join('');

  const countries = {{}};
  allJobs.forEach(j => {{
    const loc = j.location || '';
    const parts = loc.replace(/\\s*\\([^)]*\\)/g, '').split(',').map(s => s.trim());
    if (parts.length >= 2) {{
      const country = parts[parts.length - 1];
      countries[country] = (countries[country] || 0) + 1;
    }}
  }});
  const countryList = Object.entries(countries).sort((a, b) => b[1] - a[1]);
  document.getElementById('countryFilters').innerHTML = countryList.map(([c, count]) =>
    `<div class="filter-chip" onclick="toggleFilter('country', '${{c.replace(/'/g, "\\'")}}')">${{c}}<span class="count">${{count}}</span></div>`
  ).join('');
}}

function toggleFilter(type, value) {{
  const group = type === 'field' ? 'fieldFilters' : type === 'company' ? 'companyFilters' : type === 'month' ? 'monthFilters' : type === 'day' ? 'dayFilters' : 'countryFilters';
  const chips = document.getElementById(group).querySelectorAll('.filter-chip');
  
  if (activeFilters[type] === value) {{
    activeFilters[type] = null;
    chips.forEach(c => c.classList.remove('active'));
  }} else {{
    activeFilters[type] = value;
    chips.forEach(c => {{ c.classList.remove('active'); }});
    const target = [...chips].find(c => c.textContent.includes(value));
    if (target) target.classList.add('active');
  }}
  applyFilters();
}}

function clearFilters() {{
  activeFilters = {{ field: null, company: null, month: null, day: null, country: null, search: null }};
  document.querySelectorAll('.filter-chip').forEach(c => c.classList.remove('active'));
  document.getElementById('searchInput').value = '';
  applyFilters();
  clearHighlight();
}}

function switchView(view) {{
  document.getElementById('graph-view').classList.toggle('hidden', view !== 'graph');
  document.getElementById('table-view').classList.toggle('visible', view === 'table');
  document.querySelectorAll('.view-tab').forEach(t => t.classList.toggle('active', t.textContent.toLowerCase().includes(view)));
}}

document.getElementById('searchInput').addEventListener('input', (e) => {{
  activeFilters.search = e.target.value || null;
  applyFilters();
}});

// Init
initGraph();
buildFilters();
updateTable(nodes.filter(n => n.type === 'job'));
</script>
</body>
</html>
'''
    return html


# ─── MAIN ──────────────────────────────────────────────────────────────────

def main():
    print("Loading database...")
    jobs = load_jobs()
    companies = load_companies()
    people = load_people()

    print(f"Loaded: {len(jobs)} jobs, {len(companies)} companies, {len(people)} people")

    print("Building graph...")
    graph = build_graph(jobs, companies, people)

    print("Computing stats...")
    stats = compute_stats(jobs, companies, people)

    print("Generating HTML dashboard...")
    html = generate_html(graph, stats, jobs, companies, people)
    OUTPUT_FILE.write_text(html, encoding="utf-8")

    print(f"Dashboard generated: {OUTPUT_FILE.absolute()}")
    print(f"Open it in your browser to explore the graph.")


if __name__ == "__main__":
    main()
