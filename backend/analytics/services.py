# For analyzing labor market data, matching skills, and generating roadmaps

import os
import re
from collections import Counter
from django.db.models import Q
from dotenv import load_dotenv
from google import genai
from groq import Groq
from jobs.models import Job
from skills.models import Skill

load_dotenv()

# Initialize AI Clients
GEMINI_KEY = os.getenv("GEMINI_API_KEY")
gemini_client = genai.Client(api_key=GEMINI_KEY) if GEMINI_KEY else None

GROQ_KEY = os.getenv("GROQ_API_KEY")
groq_client = Groq(api_key=GROQ_KEY) if GROQ_KEY else None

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

Keep it motivating, structured, and complete. Ensure all sections finish cleanly without truncation.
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


def get_matching_jobs(target_role):
    """
    Tiered Graduated Search:
    Tier 1: Exact phrase match
    Tier 2: Strict AND match across domain keywords (ignoring generic stop words)
    Tier 3: OR match across domain keywords
    Tier 4: Broad fallback on all tokens
    """
    # Tier 1: Exact Phrase Match
    exact_match = Job.objects.filter(
        title__icontains=target_role,
        skills__isnull=False
    ).distinct()
    if exact_match.exists():
        return exact_match

    # Extract words
    tokens = [w.lower() for w in re.findall(r'\b\w+\b', target_role)]
    domain_terms = [w for w in tokens if w not in ROLE_STOP_WORDS and len(w) > 1]
    search_terms = domain_terms if domain_terms else tokens

    # Tier 2: Strict AND match on domain keywords (e.g. 'django' AND 'backend')
    and_query = Q()
    for term in search_terms:
        and_query &= Q(title__icontains=term)
    and_matches = Job.objects.filter(and_query, skills__isnull=False).distinct()
    if and_matches.exists():
        return and_matches

    # Tier 3: OR match on domain keywords (e.g. 'django' OR 'backend')
    or_query = Q()
    for term in search_terms:
        or_query |= Q(title__icontains=term)
    or_matches = Job.objects.filter(or_query, skills__isnull=False).distinct()
    if or_matches.exists():
        return or_matches

    # Tier 4: Broadest fallback on all original tokens
    fallback_query = Q()
    for token in tokens:
        fallback_query |= Q(title__icontains=token)
    return Job.objects.filter(fallback_query, skills__isnull=False).distinct()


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

    