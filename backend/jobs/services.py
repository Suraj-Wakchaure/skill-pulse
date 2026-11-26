import os
import requests
import time
from skills.services import extract_skills_with_ai
from skills.models import Category, Skill
from jobs.models import Job
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

ADZUNA_APP_ID= os.getenv('ADZUNA_APP_ID')
ADZUNA_APP_KEY=os.getenv('ADZUNA_APP_KEY')

def fetch_adzuna_jobs(keyword='developer', results_per_page=10, where='india'):
    if not ADZUNA_APP_ID or not ADZUNA_APP_KEY:
        print("⚠️ Warning: ADZUNA_APP_ID or ADZUNA_APP_KEY is missing in .env")
        return []
    
    url = "https://api.adzuna.com/v1/api/jobs/in/search/1"

    params = {
        'app_id': ADZUNA_APP_ID,
        'app_key': ADZUNA_APP_KEY,
        'results_per_page': results_per_page,
        'what': keyword,
        'where': where,
        'max_days_old': 30,
        'category': 'it-jobs'
    }

    try:
        response =  requests.get(url, params=params, timeout=12)
        if response.status_code != 200:
            print(f"Adzuna API returned error code {response.status_code}")
            return []
        
        data =  response.json()
        raw_jobs = data.get('results', [])
        structured_jobs = []

        for job in raw_jobs:
            posted_date = None
            if job.get('created'):
                try:
                    posted_date = datetime.fromisoformat(job['created'].replace('Z', '+00:00'))
                except Exception:
                    pass

            structured_jobs.append(
                {
                    'title': job.get('title', 'N/A').strip(),
                    'company': job.get('company', {}).get('display_name', 'Confidential').strip(),
                    'location': job.get('location', {}).get('display_name', 'India').strip(),
                    'description': job.get('description', '').strip(),
                    'posted_date': posted_date,
                    'source': 'Adzuna',
                    'job_url': job.get('redirect_url', '')
                }
            )
        return structured_jobs
    except Exception as e:
        print(f"Error connecting to Adzuna API: {e}")
        return []


# 10 Core Tech Domains to ensure rich, diverse market data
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

def ingest_diverse_jobs(limit_per_domain=3):
    """
    Loops through core tech domains, fetches real jobs from Adzuna,
    extracts skills with Groq AI, and saves everything to PostgreSQL.
    """
    print(f"\n🚀 Starting Diverse Ingestion ({len(CORE_TECH_DOMAINS)} domains, {limit_per_domain} jobs each)...")
    
    total_saved = 0
    total_skipped = 0

    # Fetch existing categories from DB for dynamic prompt guidance
    existing_categories = list(Category.objects.values_list('name', flat=True))

    for domain in CORE_TECH_DOMAINS:
        print(f"\n📡 Fetching jobs for: '{domain}'...")
        raw_jobs = fetch_adzuna_jobs(keyword=domain, results_per_page=limit_per_domain)

        if not raw_jobs:
            print(f"   ↳ No jobs found for {domain}")
            continue

        for job_data in raw_jobs:
            title = job_data['title']
            company = job_data['company']

            # 1. Save or get the job (avoids duplicates)
            job, created = Job.objects.get_or_create(
                title=title,
                company=company,
                defaults={
                    'location': job_data['location'],
                    'description': job_data['description'],
                    'posted_date': job_data['posted_date'],
                    'source': job_data['source'],
                    'job_url': job_data['job_url']
                }
            )

            # Skip AI if job already has skills (saves API tokens!)
            if not created and job.skills.exists():
                print(f"   • [SKIP] {title} @ {company} (Already processed)")
                total_skipped += 1
                continue

            # 2. Extract technical skills using AI
            extracted = extract_skills_with_ai(job_data['description'], existing_categories=existing_categories)
            if not extracted:
                print(f"   • {title} @ {company} (No tech skills found)")
                continue

            # 3. Save categories and skills, attach to job
            skill_names = []
            for item in extracted:
                cat_name = item['category']
                category = Category.objects.filter(name__iexact=cat_name).first()
                if not category:
                    category = Category.objects.create(name=cat_name)
                    if cat_name not in existing_categories:
                        existing_categories.append(cat_name)

                skill, _ = Skill.objects.get_or_create(
                    name=item['name'],
                    defaults={'category': category}
                )
                if not skill.category:
                    skill.category = category
                    skill.save()

                job.skills.add(skill)
                skill_names.append(skill.name)

            print(f"   [SAVED] {title} @ {company}")
            print(f"     Skills: {', '.join(skill_names[:6])}...")
            total_saved += 1

            # Polite 1-second pause between AI calls
            time.sleep(1)

    print("\n" + "="*60)
    print(f"Ingestion Complete!")
    print(f"   New Jobs Saved: {total_saved}")
    print(f"   Jobs Skipped:   {total_skipped}")
    print(f"   Total Jobs in PostgreSQL:   {Job.objects.count()}")
    print(f"   Total Skills in PostgreSQL: {Skill.objects.count()}")
    print(f"   Total Categories:           {Category.objects.count()}")
    print("="*60 + "\n")