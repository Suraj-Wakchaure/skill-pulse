# 📘 SkillPulse Documentation: Step 4 — Skill Gap Analyzer & AI Mentor Engine

This document details the mathematical algorithms, data processing pipeline, historical debugging iterations, and dual-engine AI architecture inside **`backend/analytics/services.py`** and **`backend/skills/services.py`**.

---

## 1. High-Level System Architecture

The Skill Gap Analyzer compares a candidate's self-reported technical competencies against real-time labor market postings stored in PostgreSQL. It outputs an accurate match percentage, prioritized missing skills, hiring employer benchmarks, and a step-by-step career roadmap.

```mermaid
flowchart TD
    A["User Inputs: Target Role & Current Skills"] --> B["1. Graduated Tiered Query Engine"]
    B -->|Tier 1: Exact Phrase| C["Matched Relational Jobs"]
    B -->|Tier 2: Strict AND Domain Keywords| C
    B -->|Tier 3: Specific OR Domain Keywords| C
    B -->|Tier 4: Broadest Fallback| C
    
    C --> D["2. Skill Aggregation (collections.Counter)"]
    D --> E["3. Mathematical Demand % Calculation"]
    D --> F["4. Dynamic Priority Classification (Critical/High/Med/Low)"]
    D --> G["5. Realistic Competency Match Score %"]
    
    E & F & G --> H["6. Context Synthesis & Prompt Assembly"]
    H --> I["7. Google Gemini 2.5 Flash (1,000,000 TPM Bandwidth)"]
    I --> J["JSON Response to Frontend Client"]
```

---

## 2. Iteration History: Previous Logic, Bugs, and Production Solutions

Documenting the architectural evolution from prototype flaws to production-grade solutions is critical for academic defense and engineering evaluation.

### A. Failure 1: The "Developer" Stop-Word Pollution
* **The Bug:** When searching for `"Django Backend Developer"`, no job had that exact multi-word string. The legacy fallback executed:
  ```python
  # Old Legacy Code:
  for w in target_role.split():
      query |= Q(title__icontains=w)  # Django OR Backend OR Developer
  ```
* **The Problem:** The generic token `"Developer"` matched nearly every job posting in PostgreSQL. A search for a Django developer pulled in **"Android Developer"**, **".NET Full Stack Developer"**, and **"Angular Developer"**.
* **The Consequence:** Irrelevant skills like `.NET Core` and `Android` appeared in the missing skills list, all with an identical, diluted demand rate of 14.3%.
* **The Solution — Graduated Tiered Search:**
  1. We defined a domain-aware stop-word set:
     $$\text{ROLE\_STOP\_WORDS} = \{\text{'developer', 'engineer', 'architect', 'specialist', 'analyst', 'lead', 'senior', 'junior', \dots}\}$$
  2. Domain keywords are isolated (e.g. `['django', 'backend']`).
  3. The query executes a 4-tier waterfall:
     - **Tier 1 (Exact):** `title__icontains="Django Backend Developer"`
     - **Tier 2 (Strict AND):** `Q(title__icontains="django") & Q(title__icontains="backend")`
     - **Tier 3 (Specific OR):** `Q(title__icontains="django") | Q(title__icontains="backend")`
     - **Tier 4 (Fallback):** All tokens (only reached if the role was entirely generic, like `"Software Developer"`).

```mermaid
flowchart TD
    Q["Search Role: 'Django Backend Developer'"] --> T1{"Tier 1: Exact Phrase?"}
    T1 -- Found --> R1["Return Exact Matches"]
    T1 -- 0 Jobs --> T2{"Tier 2: Domain AND ('django' & 'backend')"}
    T2 -- Found --> R2["Return Pure Backend Jobs"]
    T2 -- 0 Jobs --> T3{"Tier 3: Domain OR ('django' | 'backend')"}
    T3 -- Found --> R3["Return Related Backend Jobs"]
    T3 -- 0 Jobs --> T4["Tier 4: Broadest Token Fallback"]
    T4 --> R4["Return Fallback Jobs"]
```

---

### B. Failure 2: Groq Output Rate Limit (Error 429 & Truncation)
* **The Bug:** Groq's free tier on `qwen/qwen3.8-27b` enforces a strict **1,000 Output Tokens Per Minute (OTPM)** rate ceiling.
* **The Problem:** A comprehensive, multi-phase technical roadmap requires ~1,000 to 1,500 tokens of Markdown. Setting `max_tokens=1500` triggered:
  ```text
  Error 429: Request too large for model qwen/qwen3.8-27b on output tokens per minute (OTPM): Limit 1000, Requested 1198.
  ```
  Lowering `max_tokens` to 600 caused the roadmap to truncate abruptly mid-sentence (e.g., stopping at `"3. Kubernetes (K8s) Why it matters..."`).
* **The Solution — Multi-Model AI Orchestration:**
  We decoupled the AI responsibilities across two specialized LLM engines:
  1. **Groq LPU (`qwen/qwen3.8-27b`):** Dedicated exclusively to **Skill Extraction** in `skills/services.py`. JSON extraction produces small payloads (~150 tokens) at sub-second speeds (~200ms per job).
  2. **Google Gemini 2.5 Flash:** Dedicated exclusively to **AI Roadmap Generation** in `analytics/services.py`. Offers a massive **1,000,000 tokens/minute** free-tier limit, completely eliminating truncation and 429 rate limit errors.

---

### C. Failure 3: False 0% Match Score Due to Arbitrary Slicing
* **The Bug:** Previously, the match score was calculated as:
  ```python
  top_10_market_skills = [s for s, count in skill_counter.most_common(10)]
  matched_count = sum(1 for s in top_10_market_skills if s.lower() in user_skills_clean)
  match_score = round((matched_count / len(top_10_market_skills)) * 100)
  ```
* **The Problem:** When 15+ different technologies tied at 1 job match each (14.3%), Python and Django randomly fell outside the top-10 slice due to dictionary ordering. Even though the user entered `Python` and `SQL`, `matched_count` evaluated to 0, outputting an inaccurate `Match Score: 0%`.
* **The Solution — Competency Ratio Formula:**
  We transitioned to an objective competency ratio that accounts for the candidate's verified skills against the core required stack:
  $$\text{Total Relevant Stack} = |\text{Skills You Have}| + |\text{Top 5 Missing Skills}|$$
  $$\text{Match Score} = \text{round}\left( \frac{|\text{Skills You Have}|}{\max(\text{Total Relevant Stack}, 1)} \times 100 \right)$$
  If a user possesses 2 key foundational technologies out of a 7-skill stack, their match score realistically displays **29%**, encouraging progression rather than displaying 0%.

---

## 3. Mathematical Formulas & Core Calculations

### A. Market Demand Percentage
For every skill required across the matching jobs:
$$\text{Demand Percentage} = \left( \frac{\text{Jobs Requiring Skill}}{\text{Total Matching Jobs Analyzed}} \right) \times 100$$

### B. Dynamic Urgency Tiers
Missing skills are dynamically categorized based on real market penetration:

| Demand Percentage | Priority Tier | Recommended Learning Timeline |
| :--- | :--- | :--- |
| $\ge 40\%$ | **CRITICAL** | 6 – 8 Weeks |
| $20\% \le \text{Demand} < 40\%$ | **HIGH** | 4 – 6 Weeks |
| $10\% \le \text{Demand} < 20\%$ | **MEDIUM** | 2 – 4 Weeks |
| $< 10\%$ | **LOW** | 1 – 2 Weeks |

---

## 4. DRF API Specification (`POST /api/skill-gap/`)

* **Endpoint:** `/api/skill-gap/`
* **Method:** `POST`
* **Controller:** `analytics.views.skill_gap_api`
* **Service:** `analytics.services.analyze_skill_gap`

### Request Payload:
```json
{
  "role": "Django Backend Developer",
  "skills": ["React", "Python", "SQL"]
}
```

### Verified Response Payload:
```json
{
  "success": true,
  "data": {
    "success": true,
    "target_role": "Django Backend Developer",
    "total_jobs_analyzed": 5,
    "match_percentage": 29,
    "skills_you_have": [
      "Python",
      "SQL"
    ],
    "skills_missing": [
      {
        "skill": "Django",
        "percentage": 80.0,
        "priority": "CRITICAL",
        "estimated_time": "6-8 weeks",
        "learn_order": 1
      },
      {
        "skill": "PostgreSQL",
        "percentage": 60.0,
        "priority": "CRITICAL",
        "estimated_time": "6-8 weeks",
        "learn_order": 2
      },
      {
        "skill": "Docker",
        "percentage": 40.0,
        "priority": "CRITICAL",
        "estimated_time": "6-8 weeks",
        "learn_order": 3
      },
      {
        "skill": "RESTful APIs",
        "percentage": 40.0,
        "priority": "CRITICAL",
        "estimated_time": "6-8 weeks",
        "learn_order": 4
      },
      {
        "skill": "Redis",
        "percentage": 20.0,
        "priority": "HIGH",
        "estimated_time": "4-6 weeks",
        "learn_order": 5
      }
    ],
    "top_companies": [
      "Tech Innovations Ltd",
      "Global Enterprise Systems"
    ],
    "ai_roadmap": "# 🚀 Django Backend Developer Career Roadmap\n\n..."
  }
}
```

---

## 5. Architectural Summary Table

| Concern | Prototype (Legacy) | Production Architecture (Current) |
| :--- | :--- | :--- |
| **Search Fallback** | Unfiltered word OR search (polluted by "Developer") | 4-Tier Graduated Search with Role Stop-Word Stripping |
| **Skill Extraction** | Single model, subject to rate limits | Groq LPU (`qwen-27b`) primary + Gemini failover |
| **Career Roadmap** | Groq (OTPM 1,000 token limit $\rightarrow$ truncated text) | Google Gemini 2.5 Flash (1,000,000 TPM bandwidth) |
| **Match Score** | Arbitrary top-10 slice (false 0% scores) | Dynamic competency ratio against core stack |
| **Token Safety** | Shared single key quota | Decoupled quotas preventing mutual exhaustion |
