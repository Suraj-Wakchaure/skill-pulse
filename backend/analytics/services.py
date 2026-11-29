#for analysing the data

import os
from collections import Counter
from django.db.models import Q
from groq import Groq
from dotenv import load_dotenv
from jobs.models import Job
from skills.models import Skill


load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))



def generate_ai_roadmap(target_role, user_skills, missing_skills, top_companies=None):
    if not missing_skills:
        return "You already possess all the top skills for this role"
    
    important_skills = [s for s in missing_skills if s['priority'] != 'LOW' ]

    
    candidates = important_skills if important_skills else missing_skills    


    top_missing = [f"{s['skill']} ({s['priority']} priority)" for s in candidates[:5]]

    companies_text = f"Active Hiring Companies: {', '.join(top_companies)}" if top_companies else ""

    prompt = f"""
Act as an expert technical career mentor.
Target Role: {target_role} 
{companies_text}
User's Current Skills: {', '.join(user_skills) if user_skills else 'Beginner (No skills listed)'}
Top Missing Skills (Market Demand): {', '.join(top_missing)}

Write a concise, practical, step-by-step learning roadmap in clean Markdown.
For each missing skill:
1. **Why it matters** for a {target_role}
2. **When to learn it** (e.g. Immediate priority, After mastering X)
3. **Recommended free project or practice goal**

Keep it motivating, structured, and easy to read. Do not cut off mid-sentence.
"""
    try:
        response = client.chat.completions.create(
            model="qwen/qwen3.8-27b",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=800
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        print(f"Error generating AI roadmap: {e}")
        return "AI Roadmap generation is currently unavailable. Please focus on the priority skills listed above."


def analyze_skill_gap(user_skills, target_role):
    if not target_role:
        return {"success": False, "error": "Target role is required."}

    matching_jobs = Job.objects.filter(
        title__icontains=target_role,
        skills__isnull=False
    ).distinct()

    #if not matching jobs? then search for any keyword in the role
    if not matching_jobs.exists():
        words = [w for w in target_role.split() if len(w)>1]
    
        query = Q()

        for w in words:
            query |= Q(title__icontains=w)
        matching_jobs = Job.objects.filter(query, skills__isnull=False).distinct()

    total_jobs = matching_jobs.count()

    #get all skills from the matched jobs
    all_skills_in_jobs = list(matching_jobs.values_list('skills__name', flat=True))

    skill_counter = Counter(all_skills_in_jobs)

    #get top 5 companies with matching job role
    top_companies = list(
        matching_jobs.exclude(company__in = ['Confidential', 'N/A', '']).values_list('company', flat=True).distinct()[:5]
    )

    #compare skills
    user_skills_clean = [s.strip().lower() for s in user_skills if s.strip()]

    skills_you_have = []
    missing_skills = []


    for skill_name, count in skill_counter.items():
        #get percentage for each skill using formula: (how many jobs demand this skill/ Total jobs) * 100
        percentage = round((count/total_jobs) * 100, 1)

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
            }
            )
    #sort skills in high to low demand percentage
    missing_skills.sort(key=lambda x: x['percentage'],  reverse=True)

    #assign a learning order for each skill
    for idx, item in enumerate(missing_skills, 1):
        item['learn_order'] = idx

    #calculate top 10 skills and based on that calculate the match score with the user input skills(%)

    top_10_market_skills = [s for s, count in skill_counter.most_common(10)]
    matched_count = sum(1 for s in top_10_market_skills if s.lower() in user_skills_clean)

    match_score = round((matched_count/ len(top_10_market_skills)) * 100) if top_10_market_skills else 0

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
    