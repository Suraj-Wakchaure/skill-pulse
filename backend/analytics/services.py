# For analyzing labor market data, matching skills, and generating roadmaps

import os
import re
from collections import Counter
from dotenv import load_dotenv
from google import genai
from jobs.models import Job
from skills.models import Skill

load_dotenv()

# Dedicated Roadmap Engine: Google Gemini 3.5 Flash-Lite
GEMINI_KEY = os.getenv("GEMINI_API_KEY")
gemini_client = genai.Client(api_key=GEMINI_KEY) if GEMINI_KEY else None

# Common role filler words that should not be used as isolated domain anchors
ROLE_STOP_WORDS = {
    'developer', 'engineer', 'architect', 'specialist', 'analyst',
    'programmer', 'lead', 'senior', 'junior', 'intern', 'consultant',
    'associate', 'manager', 'expert', 'practitioner'
}


def generate_ai_roadmap(target_role, user_skills, missing_skills, top_companies=None):
    if not missing_skills:
        return "You already possess all the top skills for this role!"

    important_skills = [s for s in missing_skills if s['priority'] != 'LOW']
    candidates = important_skills if important_skills else missing_skills
    top_missing = [f"{s['skill']} ({s['priority']} priority)" for s in candidates[:5]]

    companies_text = f"Active Hiring Companies: {', '.join(top_companies)}" if top_companies else ""

    prompt = f"""
Act as an expert technical career mentor.
Target Role: {target_role}
{companies_text}
User's Current Skills: {', '.join(user_skills) if user_skills else 'Beginner (No skills listed)'}
Top Missing Skills (Market Demand): {', '.join(top_missing)}

Write a comprehensive, step-by-step career roadmap in clean Markdown.
For each missing skill:
1. **Why it matters** for a {target_role}
2. **When to learn it** (e.g. Immediate priority, After mastering X)
3. **Recommended free project or practice goal**

Formatting rules:
- Use clean headings and bullet points only.
- Do NOT use Markdown pipe tables.
- Keep it motivating, structured, and complete without cutting off mid-sentence.
"""
    # Dedicated Roadmap Engine: Google Gemini 3.5 Flash-Lite (Verified 100% Active & Free)
    if gemini_client:
        try:
            response = gemini_client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt
            )
            if response and response.text:
                return response.text.strip()
        except Exception as e:
            print(f"Gemini roadmap generation error: {e}")

    return "AI Roadmap generation is currently unavailable. Please focus on the priority skills listed above."


def _has_term(text, term):
    """Whole-token case-insensitive match that preserves symbols like C#, C++, .NET."""
    if not text or not term:
        return False
    left = r'' if term[0] == '.' else r'(?<!\w)'
    right = r'(?!\w)' if term[-1].isalnum() else r'(?=[\s,.;:!?/()\[\]]|$)'
    return bool(re.search(left + re.escape(term) + right, text, re.IGNORECASE))


def get_matching_jobs(target_role):
    # Tier 1: Exact Phrase Match
    exact_match = Job.objects.filter(
        title__icontains=target_role,
        skills__isnull=False
    ).distinct()
    if exact_match.exists():
        return exact_match

    # Extract words while preserving symbols like C#, C++, .NET, Node.js
    raw_tokens = [re.sub(r'^[^\w.#+]+|[^\w.#+]+$', '', w.lower()) for w in target_role.split()]
    tokens = [w for w in raw_tokens if len(w) > 1 or w in {'c', 'r'}]
    domain_terms = [w for w in tokens if w not in ROLE_STOP_WORDS]

    all_jobs = list(Job.objects.filter(skills__isnull=False).prefetch_related('skills').distinct())

    if domain_terms:
        # Tier 2: Strict AND match on domain keywords in title
        and_ids = [j.id for j in all_jobs if all(_has_term(j.title, t) for t in domain_terms)]
        if and_ids:
            return Job.objects.filter(id__in=and_ids).distinct()

        # Tier 3: OR match on domain keywords in title
        or_ids = [j.id for j in all_jobs if any(_has_term(j.title, t) for t in domain_terms)]
        if or_ids:
            return Job.objects.filter(id__in=or_ids).distinct()

        # Tier 4: Match domain keywords in extracted skills or job description
        skill_desc_ids = [
            j.id for j in all_jobs
            if any(
                any(_has_term(s.name, t) for s in j.skills.all()) or _has_term(j.description, t)
                for t in domain_terms
            )
        ]
        if skill_desc_ids:
            return Job.objects.filter(id__in=skill_desc_ids).distinct()

        # Stop here: never dilute a specific tech search with unrelated "developer" jobs
        return Job.objects.none()

    # Generic fallback ONLY when user searched only stop-words (e.g. "Senior Developer")
    fallback_ids = [j.id for j in all_jobs if any(_has_term(j.title, t) for t in tokens)]
    return Job.objects.filter(id__in=fallback_ids).distinct()


def analyze_skill_gap(user_skills, target_role):
    if not target_role:
        return {"success": False, "error": "Target role is required."}

    matching_jobs = get_matching_jobs(target_role)
    total_jobs = matching_jobs.count()

    if total_jobs == 0:
        return {
            "success": True,
            "target_role": target_role,
            "total_jobs_analyzed": 0,
            "match_percentage": 0,
            "skills_you_have": [],
            "skills_missing": [],
            "top_companies": [],
            "ai_roadmap": "No current job postings found for this role. Try searching for related roles like 'Backend Developer' or 'Python Developer'."
        }

    # Aggregate skills from matched jobs
    all_skills_in_jobs = list(matching_jobs.values_list('skills__name', flat=True))
    skill_counter = Counter(all_skills_in_jobs)

    # Top companies hiring for this role
    top_companies = list(
        matching_jobs.exclude(company__in=['Confidential', 'N/A', '']).values_list('company', flat=True).distinct()[:5]
    )

    # Clean and compare skills
    user_skills_clean = [s.strip().lower() for s in user_skills if s.strip()]

    skills_you_have = []
    missing_skills = []

    for skill_name, count in skill_counter.items():
        percentage = round((count / total_jobs) * 100, 1)

        if skill_name.lower() in user_skills_clean:
            skills_you_have.append(skill_name)
        else:
            if percentage >= 40:
                priority = 'CRITICAL'
                est_time = "6-8 weeks"
            elif percentage >= 20:
                priority = 'HIGH'
                est_time = "4-6 weeks"
            elif percentage >= 10:
                priority = 'MEDIUM'
                est_time = "2-4 weeks"
            else:
                priority = 'LOW'
                est_time = "1-2 weeks"

            missing_skills.append({
                "skill": skill_name,
                "percentage": percentage,
                "priority": priority,
                "estimated_time": est_time
            })

    # Sort missing skills by demand percentage (highest first)
    missing_skills.sort(key=lambda x: x['percentage'], reverse=True)

    for idx, item in enumerate(missing_skills, 1):
        item['learn_order'] = idx

    # Calculate realistic match percentage based on matched competencies
    total_relevant_skills = len(skills_you_have) + len(missing_skills[:5])
    if total_relevant_skills > 0:
        match_score = round((len(skills_you_have) / total_relevant_skills) * 100)
    else:
        match_score = 0

    ai_roadmap = generate_ai_roadmap(target_role, user_skills, missing_skills, top_companies)

    return {
        "success": True,
        "target_role": target_role,
        "total_jobs_analyzed": total_jobs,
        "match_percentage": match_score,
        "skills_you_have": skills_you_have,
        "skills_missing": missing_skills[:10],
        "top_companies": top_companies,
        "ai_roadmap": ai_roadmap
    }

    