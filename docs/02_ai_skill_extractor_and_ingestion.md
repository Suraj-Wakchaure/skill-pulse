# 📘 SkillPulse Documentation: Step 2 — AI Skill Extraction & Ingestion Pipeline (Updated)

This document reflects the finalized, tested architecture of our **AI Skill Extraction and Data Ingestion Pipeline**.

---

## 1. End-to-End Pipeline Architecture

```mermaid
flowchart TD
    A["Adzuna REST API (India Tech Jobs)"] -->|"Raw JSON (title, desc, company)"| B["jobs/services.py (Collector)"]
    B -->|"HTML Cleaning & Description"| C["skills/services.py (Groq Qwen 27B)"]
    D[("PostgreSQL: Category Table")] -->|"Existing Categories (Dynamic Prompt Injection)"| C
    C -->|"Valid JSON: [{'name': 'React', 'category': 'Frontend'}]"| E["Sanitization & Type-Safety"]
    E -->|"Category & Skill Upsert"| D
    B -->|"Job Record"| F[("PostgreSQL: Job Table")]
    D -->|"M2M Link: job.skills.add(...)"| F
```

---

## 2. Key Design Decisions & Architectural Upgrades

### A. Dynamic Guided Categorization (No Hardcoded Dictionaries)
* **Problem in old code:** Skills were mapped against hardcoded Python dictionaries. Unrecognized technologies were dumbly dumped into `"Other"`.
* **Our Solution:** 
  1. We merge baseline standard domains (`Frontend`, `Backend`, `Database`, `Cloud`, `DevOps`, etc.) with whatever custom categories already exist in PostgreSQL.
  2. We inject this list directly into the LLM prompt.
  3. The LLM assigns standard domains accurately, while retaining the freedom to create new domains (like `Blockchain` for `Solidity`) dynamically.

### B. Greedy Regex Parsing (`\[.*\]`)
* **Problem:** Non-greedy regex (`.*?`) cuts off prematurely if any nested brackets appear inside the JSON output.
* **Our Solution:** Greedy matching `re.search(r'\[.*\]', content, re.DOTALL)` captures the entire outer JSON array safely.

### C. Type-Safe Sanitization (Defending against `NoneType`)
* We enforce `isinstance(raw_name, str) and isinstance(raw_category, str)` before calling `.strip()`. This prevents crashes if the AI ever outputs `null` or numbers.

### D. Model Selection: `qwen/qwen3.8-27b` on Groq
* **Why Qwen 27B?**
  * World-class coding and technical taxonomy comprehension.
  * Near-instant inference on Groq LPUs (~600-800 tokens/second).
  * 100% adherence to JSON schemas.

---

## 3. Database Ingestion Logic (How skills link to jobs)

```python
for item in extracted_skills:
    # 1. Case-insensitive category matching (prevents duplicate "backend" vs "Backend")
    category = Category.objects.filter(name__iexact=item['category']).first()
    if not category:
        category = Category.objects.create(name=item['category'])
    
    # 2. Get or create the canonical skill
    skill, _ = Skill.objects.get_or_create(name=item['name'], defaults={'category': category})
    if not skill.category:
        skill.category = category
        skill.save()
        
    # 3. Attach skill to the job (Junction table)
    job.skills.add(skill)
```

---

## 4. Next: The Ingestion Command Architecture
Instead of loose manual scripts, we wrap the fetching and extraction pipeline inside a **Django Management Command**:

```bash
python manage.py ingest_jobs --keyword "Python" --limit 10
```

This ensures the entire ETL process runs as a first-class citizen inside the Django framework.
