# 📘 SkillPulse Documentation: Step 3 — Job Fetching & Diverse Ingestion

This document details the architecture, design decisions, and future scaling plans for **Job Fetching and Diverse Market Ingestion** in SkillPulse.

---

## 1. The Adzuna Job Collector (`jobs/services.py`)

### A. The Endpoint
* **URL:** `https://api.adzuna.com/v1/api/jobs/in/search/1`
  * `in/` indicates India-based tech jobs.
  * `search/1` represents page 1 of results.

### B. Parameters Explained
| Parameter | Purpose | Example |
| :--- | :--- | :--- |
| `app_id` & `app_key` | Authentication credentials | Loaded securely from `.env` |
| `what` | Search keyword / role query | `"Backend Developer"`, `"React"` |
| `where` | Geographical filter | `"india"`, `"pune"`, `"bangalore"` |
| `results_per_page` | Pagination limit | `10` or `20` (prevents downloading massive payloads) |
| `max_days_old` | Freshness filter | `30` (only jobs posted in the last 30 days) |
| `category` | High-level vertical | `'it-jobs'` |
| `timeout=12` | Network safety | Prevents server hang if external API or WiFi drops |

### C. Date Conversion (ISO 8601 $\rightarrow$ Python `datetime`)
* **Raw Adzuna format:** `"2026-11-20T02:42:57Z"` (plain string).
* **Converted format:** Python timezone-aware `datetime` object (`2026-11-20 02:42:57+00:00`).
* **Why:** PostgreSQL requires native timestamp datatypes to perform date filtering (`posted_date__gte=...`) and chronological trend charting.

---

## 2. Diverse Ingestion Strategy (`ingest_diverse_jobs`)

### A. Why not a single search keyword?
If an ingestion pipeline only searches for `"Python"`, 100% of the database will be Python jobs. Market dashboards would show misleading statistics, and non-Python career tracks (like Mobile or Frontend) would have zero market data.

### B. The 10 Core Tech Domains
To guarantee diverse market representation across the tech landscape, the pipeline iterates through 10 distinct career tracks:

```python
CORE_TECH_DOMAINS = [
    "Full Stack Developer",
    "Frontend Developer",
    "Backend Developer",
    "Data Analyst",
    "Data Engineer",
    "DevOps Engineer",
    "Machine Learning Engineer",
    "Cloud Architect",
    "Android Developer",
    "Cybersecurity Analyst",
]
```

### C. The 5-Step Ingestion Cycle
For each domain:
1. **Fetch:** Pull $N$ jobs from Adzuna (e.g., $N=3$ yields 30 total jobs).
2. **Deduplicate:** Query `Job.objects.get_or_create(title=title, company=company)`. If the job exists and already has skills, skip AI extraction to save Groq API tokens.
3. **Extract:** If new or unextracted, pass description to `extract_skills_with_ai(desc)`.
4. **Upsert:** Case-insensitively match or create the `Category`, create the `Skill`, and save.
5. **Associate:** Add skills to the job via `job.skills.add(skill)` in the Many-to-Many bridge table.

---

## 3. Automation & Scaling Roadmap

### Phase 1: Interactive Function (Current)
* Invoked directly via `ingest_diverse_jobs(limit_per_domain=3)` in the Django shell.
* Fast, transparent, and easy to monitor in real-time.

### Phase 2: Django Management Command
* Encapsulate into `python manage.py ingest_jobs --limit 5` for terminal execution.

### Phase 3: Automated Weekly Scheduling (GitHub Actions / Cron)
* Execute on a Sunday midnight cron schedule to continually refresh market trends.
* Store historical snapshots for week-over-week trend momentum calculations.

### Phase 4: Dynamic Role Expansion (Optional)
* Use the LLM to dynamically generate 3-5 sub-roles for each broad domain (e.g., expanding `"Data Science"` into `"Data Analyst"`, `"BI Developer"`, and `"ML Engineer"`).
