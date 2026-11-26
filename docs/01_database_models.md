# 📘 SkillPulse Documentation: Step 1 — Database Models & Architecture

This document serves as your permanent reference manual for the core database architecture of **SkillPulse**.

---

## 1. System Entity Relationship Diagram (ERD)

```mermaid
erDiagram
    CATEGORY ||--o{ SKILL : "one category has many skills"
    JOB }o--o{ SKILL : "jobs have many skills / skills belong to many jobs"

    CATEGORY {
        int id PK
        string name "Unique (e.g., Backend, Frontend, Cloud)"
        text description "Optional"
    }

    SKILL {
        int id PK
        string name "Unique canonical name (e.g., React, Python)"
        int category_id FK "Nullable: links to Category"
        datetime created_at
    }

    JOB {
        int id PK
        string title "Job title (e.g., Django Developer)"
        string company "Hiring organization"
        string location "Geographic location"
        text description "Raw job posting text"
        datetime posted_date "Posting timestamp from source"
        string source "Adzuna, Remotive, JSearch"
        string job_url "Link to original application"
        datetime scraped_at
    }

    JOB_SKILLS_THROUGH {
        int id PK
        int job_id FK
        int skill_id FK
    }

    JOB ||--o{ JOB_SKILLS_THROUGH : contains
    SKILL ||--o{ JOB_SKILLS_THROUGH : referenced_by
```

---

## 2. Field Design Decisions & Why Fields Are `null` / `blank`

In Django:
* **`null=True` (Database level):** Tells PostgreSQL that this column is allowed to store `NULL` values.
* **`blank=True` (Validation / Application level):** Tells Django forms, serializers, and the admin panel that this field is optional when creating or saving an object.

### A. Why is `category` in `Skill` set to `null=True, blank=True`?

```python
category = models.ForeignKey(
    Category, 
    on_delete=models.SET_NULL, 
    null=True, 
    blank=True, 
    related_name='skills'
)
```

1. **New / Unknown Skills from AI:** When the AI scrapes jobs, it may extract a brand-new skill that has not been mapped to any category yet (e.g., `Mojo`, `LangChain`, `Bun`). If `category` was required (`null=False`), the entire background pipeline would crash with a database `IntegrityError`!
2. **Safe Deletion (`on_delete=models.SET_NULL`):** If an administrator deletes the `"DevOps"` category, we do **not** want to delete `Docker`, `Kubernetes`, and `Git` from the database. Instead, those skills stay alive, and only their category becomes `NULL` until reassigned.

### B. Why is `skills` in `Job` set to `blank=True`?

```python
skills = models.ManyToManyField(Skill, related_name='jobs', blank=True)
```

1. **Two-Stage Ingestion Pipeline:** 
   * **Stage 1 (Raw Ingestion):** The collector fetches jobs from Adzuna and saves their titles, companies, and raw descriptions into the database. At this exact moment, **no skills have been extracted yet**.
   * **Stage 2 (AI Extraction):** A worker takes those jobs, sends their descriptions to Groq LLM, parses the returned skills, and attaches them via `.skills.add()`.
   * If `blank=True` was not set, Django would block saving the raw job in Stage 1!

---

## 3. Elaborate Breakdown of Relationships

### Relationship 1: One-to-Many (`Category` $\rightarrow$ `Skill`)

* **What it means:**
  * **One** `Category` can contain **Many** `Skills` (e.g., "Backend" contains Python, Django, Node.js, Go).
  * **One** `Skill` belongs to at most **One** `Category` (e.g., Django belongs to Backend).
* **How PostgreSQL stores this:**
  * In relational theory, the foreign key column is always placed on the **"Many"** side (`Skill`).
  * In the `skills_skill` table in PostgreSQL, a column named `category_id` is created, which references `skills_category.id`.
* **The `related_name='skills'` superpower:**
  * Forward lookup: `skill.category` $\rightarrow$ Returns the `Category` object.
  * Reverse lookup: `category.skills.all()` $\rightarrow$ Returns all skills under that category.

---

### Relationship 2: Many-to-Many (`Job` $\leftrightarrow$ `Skill`)

* **What it means:**
  * **One** `Job` requires **Many** `Skills` (e.g., a "Full Stack Developer" job requires React, Python, Docker, PostgreSQL).
  * **One** `Skill` is required by **Many** `Jobs` (e.g., "Python" is needed by Data Science jobs, Backend jobs, and Automation jobs).
* **How PostgreSQL stores this (The Bridge Table):**
  Relational databases cannot store lists/arrays inside a single row cleanly without violating normalization.
  Therefore, Django automatically generates an intermediate **Junction Table** named `jobs_job_skills`:

| id | job_id (FK to jobs_job) | skill_id (FK to skills_skill) |
|:---|:------------------------|:------------------------------|
| 1  | 101 (Django Dev)        | 1 (Python)                    |
| 2  | 101 (Django Dev)        | 2 (Django)                    |
| 3  | 102 (React Dev)         | 3 (React)                     |
| 4  | 103 (Full Stack)        | 1 (Python)                    |
| 5  | 103 (Full Stack)        | 3 (React)                     |

* **The `related_name='jobs'` superpower:**
  * Forward lookup: `job.skills.all()` $\rightarrow$ Gives you all skills for a job.
  * Reverse lookup: `python_skill.jobs.all()` $\rightarrow$ Gives you all jobs in the market that require Python!
  * Market Demand Count: `python_skill.jobs.count()` $\rightarrow$ Gives you the exact market demand in one fast query!

---

## 4. Deduplication Safeguard (`unique_together`)

In `Job`:
```python
class Meta:
    unique_together = ('title', 'company')
```
* If our scraper collects jobs every week, companies frequently re-post identical jobs.
* This constraint ensures PostgreSQL rejects any attempt to insert a job if a job with the exact same title at the exact same company already exists.

---

## 5. Summary Cheat Sheet for Viva / Interviews

| Concept | Implementation in SkillPulse | Practical Purpose |
|:---|:---|:---|
| **One-to-Many** | `Category` $\rightarrow$ `Skill` (`ForeignKey`) | Groups skills into domains (Frontend, Cloud, AI/ML) |
| **Many-to-Many** | `Job` $\leftrightarrow$ `Skill` (`ManyToManyField`) | Links real-world job requirements with canonical skills |
| **Nullability** | `null=True, blank=True` | Allows saving unknown skills and raw jobs before AI processing |
| **Cascade Behavior**| `on_delete=models.SET_NULL` | Prevents deleting skills when a category is removed |
| **Integrity** | `unique_together = ('title', 'company')` | Prevents duplicate job records from skewing market statistics |
