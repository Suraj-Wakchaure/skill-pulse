# 📘 SkillPulse Documentation: Step 7 — Automated ETL Pipeline & Scheduled Ingestion

This document details the architecture, CLI commands, deduplication logic, and AI extraction engine behind the automated ETL pipeline located at **`backend/jobs/management/commands/run_etl.py`**.

---

## 1. High-Level ETL Architecture

The pipeline executes a full **Extract, Transform, Load (ETL)** cycle:
1. **Extract:** Fetches live hiring posts across tech sectors from the Adzuna API.
2. **Transform (Deduplicate & Classify):** Performs database lookups to prevent duplicate AI calls, then routes raw job descriptions to **Groq LPUs** (`qwen/qwen3.8-27b`) for sub-second technical entity extraction.
3. **Load:** Dynamically creates newly discovered skill categories in PostgreSQL and links skills to job records idempotently.

```mermaid
flowchart TD
    A["Adzuna REST API (Live Market Data)"] --> B["fetch_adzuna_jobs()"]
    B --> C{"Job already exists in PostgreSQL?"}
    
    C -- Yes (Already categorized) --> D["Skip AI Extraction (Save Tokens)"]
    C -- No (New Posting) --> E["Job.objects.get_or_create()"]
    
    E --> F["extract_skills_with_ai() (Groq LPU Primary)"]
    F -->|Failover (if needed)| G["Google Gemini 3.5 Flash-Lite"]
    
    F & G --> H["JSON Taxonomy: [{name, category}]"]
    H --> I{"Category exists in PostgreSQL?"}
    I -- No --> J["Category.objects.create(name=cat_name)\n(Dynamic Domain Discovery)"]
    I -- Yes --> K["Skill.objects.get_or_create()"]
    J --> K
    K --> L["job.skills.add(skill)\n(Relational PostgreSQL Loading)"]
    
    L --> M["Updated Platform Stats & Market Aggregates"]
```

---

## 2. Command Line Interface (CLI) Specification

The ETL pipeline is wrapped as a native Django management command:

```bash
python manage.py run_etl [OPTIONS]
```

### Supported Arguments:
| Argument | Type | Default | Description |
| :--- | :---: | :---: | :--- |
| `--domains` | `str` | `"all"` | Comma-separated list of search queries (e.g. `"Backend Developer, AI Engineer"`), or `"all"` to run all 10 core anchors. |
| `--limit` | `int` | `3` | Number of postings to fetch per domain from Adzuna. |
| `--cleanup` | `flag` | `False` | Purges expired job postings older than 30 days to keep PostgreSQL lean. |

### Usage Examples:
```powershell
# 1. Quick targeted run for backend and full stack roles:
python manage.py run_etl --domains "Backend Developer,Full Stack Developer" --limit 2

# 2. Comprehensive ingestion across all 10 core domains:
python manage.py run_etl --domains all --limit 3

# 3. Nightly ingestion with automatic stale data cleanup:
python manage.py run_etl --domains all --limit 5 --cleanup
```

---

## 3. Verified Execution Log (Live Test)

During end-to-end integration testing, the command completed in **23.5 seconds** across 10 diverse technology domains:

```text
=================================================================
  🚀 SKILLPULSE AUTOMATED ETL PIPELINE
=================================================================

Ingesting from 10 domains (limit: 2 jobs/domain)...

🔍 Searching Adzuna for: 'Frontend Developer'...
✔ [SAVED] Frontend Developer @ Deccan AI
     Skills (4): React, JavaScript, HTML, CSS...
✔ [SAVED] Frontend Developer @ Developer Bazaar Technologies
     Skills (4): HTML, CSS, JavaScript, React...

🔍 Searching Adzuna for: 'Backend Developer'...
✔ [SAVED] Backend Developer @ Weekday AI
     Skills (3): Node.js, TypeScript, AWS Lambda...
   • [SKIP] Backend Developer @ Trigent Software Private Limited (Already categorized)

🔍 Searching Adzuna for: 'DevOps Engineer'...
✔ [SAVED] DevOps Engineer @ Kooe Private Limited
     Skills (3): Terraform, GitHub Actions, Infrastructure as Code...

🔍 Searching Adzuna for: 'Machine Learning Engineer'...
✔ [SAVED] Machine Learning Engineer @ Amgen
     Skills (5): Python, Machine Learning, MLOps, Predictive Modeling, Forecasting...

🔍 Searching Adzuna for: 'Android Developer'...
✔ [SAVED] Android Developer @ Kuku FM
     Skills (4): Android, Kotlin, Java, REST API...

=================================================================
✨ ETL PIPELINE COMPLETED IN 23.5s
   • New Jobs Ingested:    7
   • Duplicate Skipped:    6 (Zero token waste)
   • Total DB Jobs:        32
   • Total Unique Skills:  56
   • Total Categories:     10
=================================================================
```

---

## 4. Key Engineering Innovations

### A. Idempotent Deduplication (Token Preservation)
Every posting is stored using `Job.objects.get_or_create(title=..., company=...)`. If a job is already in PostgreSQL and has skills associated with it, the AI extraction step is bypassed immediately:
```python
if not created and job.skills.exists():
    total_skipped += 1
    continue
```
This guarantees that re-running the ETL will never burn AI API quotas on redundant data.

### B. Dynamic Category Discovery
The taxonomy is not locked to a static list. If an employer demands skills in a new field (e.g. `Blockchain`, `IoT`, `Cybersecurity`), the AI extracts it, and the command executes:
```python
category = Category.objects.filter(name__iexact=cat_name).first()
if not category:
    category = Category.objects.create(name=cat_name)
```
This dynamically created categories like `Blockchain` in PostgreSQL, which immediately appear in the frontend's **"Demand by Domain"** pills.

### C. Multi-Model AI Orchestration
* **Extraction:** Groq LPU (`qwen/qwen3.8-27b`) processes JSON in ~200ms per job.
* **Fallback:** Google Gemini 3.5 Flash-Lite steps in if Groq experiences network downtime.

---

## 5. Production Scheduling Blueprint (GitHub Actions Cron)

In production, this command is triggered nightly via **GitHub Actions** (`.github/workflows/nightly_etl.yml`), running at 2:00 AM UTC without requiring manual intervention:

```yaml
name: Nightly Labor Market ETL Pipeline

on:
  schedule:
    - cron: '0 2 * * *'  # Runs every night at 2:00 AM UTC
  workflow_dispatch:      # Allows manual trigger from GitHub UI

jobs:
  run-etl:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout Repository
        uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.10'

      - name: Install Dependencies
        run: |
          pip install -r backend/requirements.txt

      - name: Execute ETL Pipeline
        env:
          DATABASE_URL: ${{ secrets.DATABASE_URL }}
          ADZUNA_APP_ID: ${{ secrets.ADZUNA_APP_ID }}
          ADZUNA_APP_KEY: ${{ secrets.ADZUNA_APP_KEY }}
          GROQ_API_KEY: ${{ secrets.GROQ_API_KEY }}
          GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}
        run: |
          cd backend
          python manage.py run_etl --domains all --limit 5 --cleanup
```
