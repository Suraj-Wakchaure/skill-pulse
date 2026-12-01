# 📘 SkillPulse Documentation: Step 5 — Analytics & Aggregation APIs

This document details the RESTful analytical endpoints built using Django REST Framework (DRF) and PostgreSQL aggregations. These APIs power the Dashboard, Market Insights, Leaderboards, and Landing Page visualizations.

---

## 1. Overview of Analytics Endpoints

| Endpoint | Method | Controller | Purpose |
| :--- | :--- | :--- | :--- |
| **`/api/stats/`** | `GET` | `analytics.views.get_stats_api` | High-level summary metrics (jobs, unique skills, categories, avg skills/job) |
| **`/api/skills/top/`** | `GET` | `analytics.views.get_top_skills_api` | Top 10 in-demand skills ranked by market demand % and job mentions |
| **`/api/categories/`** | `GET` | `analytics.views.get_categories_api` | Skill category market share breakdown across relational tables |
| **`/api/skill-gap/`** | `POST` | `analytics.views.skill_gap_api` | Deep personalized gap analysis & AI career roadmap generation |

---

## 2. API Reference & Live Verified Outputs

### A. System Stats API: `GET /api/stats/`
* **Route:** `/api/stats/`
* **Method:** `GET`
* **Aggregation Logic:** Uses direct database-level SQL `COUNT(*)` via Django ORM and queries the Many-to-Many intermediate table (`Job.skills.through`) to compute average skills per job without loading rows into memory.

#### Live Response (`HTTP 200 OK`):
```json
{
  "success": true,
  "data": {
    "totalJobs": 22,
    "uniqueSkills": 42,
    "totalCategories": 10,
    "avgSkillsPerJob": 2.5,
    "sources": [
      "Adzuna"
    ]
  }
}
```

---

### B. Global Top Skills API: `GET /api/skills/top/`
* **Route:** `/api/skills/top/`
* **Method:** `GET`
* **Aggregation Logic:** 
  ```python
  Skill.objects.annotate(job_count=Count('jobs')).filter(job_count__gt=0).order_by('-job_count')[:10]
  ```
  PostgreSQL executes a `LEFT OUTER JOIN` between `skills` and `jobs_skills`, groups by skill ID, and filters out unassigned skills.

#### Live Response (`HTTP 200 OK`):
```json
{
  "success": true,
  "data": [
    { "rank": 1, "skill": "AWS", "jobs": 4, "percentage": "18.2%" },
    { "rank": 2, "skill": "React", "jobs": 3, "percentage": "13.6%" },
    { "rank": 3, "skill": "Java", "jobs": 2, "percentage": "9.1%" },
    { "rank": 4, "skill": "Microsoft Azure", "jobs": 2, "percentage": "9.1%" },
    { "rank": 5, "skill": "TypeScript", "jobs": 2, "percentage": "9.1%" },
    { "rank": 6, "skill": "Android", "jobs": 2, "percentage": "9.1%" },
    { "rank": 7, "skill": "Django", "jobs": 2, "percentage": "9.1%" },
    { "rank": 8, "skill": "Python", "jobs": 2, "percentage": "9.1%" },
    { "rank": 9, "skill": "Kotlin", "jobs": 2, "percentage": "9.1%" },
    { "rank": 10, "skill": "CI/CD", "jobs": 2, "percentage": "9.1%" }
  ]
}
```

---

### C. Skill Categories Breakdown API: `GET /api/categories/`
* **Route:** `/api/categories/`
* **Method:** `GET`
* **Aggregation Logic:**
  ```python
  Category.objects.annotate(mentions=Count('skills__jobs')).filter(mentions__gt=0).order_by('-mentions')
  ```
  Executes a three-way relational join (`Category` $\to$ `Skill` $\to$ `Job_Skills`), aggregating market mentions across entire tech domains.

#### Live Response (`HTTP 200 OK`):
```json
{
  "success": true,
  "data": [
    { "category": "Backend", "mentions": 10, "percentage": "18.2%" },
    { "category": "Cloud", "mentions": 9, "percentage": "16.4%" },
    { "category": "Frontend", "mentions": 8, "percentage": "14.5%" },
    { "category": "Devops", "mentions": 6, "percentage": "10.9%" },
    { "category": "Mobile", "mentions": 6, "percentage": "10.9%" },
    { "category": "Cybersecurity", "mentions": 5, "percentage": "9.1%" },
    { "category": "Ai/Ml", "mentions": 5, "percentage": "9.1%" },
    { "category": "Database", "mentions": 4, "percentage": "7.3%" },
    { "category": "Qa/Testing", "mentions": 1, "percentage": "1.8%" },
    { "category": "Blockchain", "mentions": 1, "percentage": "1.8%" }
  ]
}
```

---

## 3. MCA Viva & Technical Defense Insights

1. **Relational Aggregations vs In-Memory Loops:**
   * *Question:* "Why use Django ORM `annotate(Count())` instead of fetching all records and counting in Python?"
   * *Answer:* In-memory counting is $O(N)$ on network transfer and memory, failing when dataset scales to 100,000+ jobs. Django's `annotate(Count('jobs'))` delegates the aggregation directly to PostgreSQL's query optimizer using indexed foreign keys, returning only the final grouped rows in milliseconds.

2. **Catalog Count vs Market Mentions:**
   * *Question:* "What is the difference between unique skills and category mentions?"
   * *Answer:* Unique skills represent the catalog volume (e.g. 5 skills under Frontend), whereas category mentions reflect market demand frequency (e.g., 8 job postings required frontend skills, representing 14.5% of total market hiring demand).
