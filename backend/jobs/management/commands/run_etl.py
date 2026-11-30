import time
from datetime import datetime, timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from jobs.models import Job
from skills.models import Skill, Category
from jobs.services import fetch_adzuna_jobs, CORE_TECH_DOMAINS
from skills.services import extract_skills_with_ai


class Command(BaseCommand):
    help = "Automated ETL Pipeline: Fetches live jobs from Adzuna, extracts skills via AI (Groq/Gemini), and synchronizes with PostgreSQL."

    def add_arguments(self, parser):
        parser.add_argument(
            '--limit',
            type=int,
            default=3,
            help='Number of jobs to fetch per domain (default: 3)'
        )
        parser.add_argument(
            '--domains',
            type=str,
            default='all',
            help='Comma-separated list of domains to ingest, or "all"'
        )
        parser.add_argument(
            '--cleanup',
            action='store_true',
            help='Purge expired job postings older than 30 days'
        )

    def handle(self, *args, **options):
        start_time = time.time()
        limit = options['limit']
        domains_arg = options['domains'].strip()
        do_cleanup = options['cleanup']

        self.stdout.write(self.style.MIGRATE_HEADING("\n" + "=" * 65))
        self.stdout.write(self.style.MIGRATE_HEADING("SKILLPULSE AUTOMATED ETL PIPELINE"))
        self.stdout.write(self.style.MIGRATE_HEADING("=" * 65))

        # 1. Stale Job Cleanup (Optional)
        if do_cleanup:
            self.stdout.write(self.style.WARNING("\n🧹 Checking for expired job postings (> 30 days)..."))
            cutoff_date = timezone.now() - timedelta(days=30)
            deleted_count, _ = Job.objects.filter(posted_date__lt=cutoff_date).delete()
            self.stdout.write(self.style.SUCCESS(f"   Purged {deleted_count} expired postings."))

        # 2. Determine target domains
        if domains_arg.lower() == 'all':
            target_domains = CORE_TECH_DOMAINS
        else:
            target_domains = [d.strip() for d in domains_arg.split(',') if d.strip()]

        self.stdout.write(f"\nIngesting from {len(target_domains)} domains (limit: {limit} jobs/domain)...")

        total_saved = 0
        total_skipped = 0
        existing_categories = list(Category.objects.values_list('name', flat=True))

        for domain in target_domains:
            self.stdout.write(f"\nSearching Adzuna for: '{domain}'...")
            raw_jobs = fetch_adzuna_jobs(keyword=domain, results_per_page=limit)

            if not raw_jobs:
                self.stdout.write(self.style.NOTICE(f"   No new postings found for '{domain}'."))
                continue

            for job_data in raw_jobs:
                title = job_data['title']
                company = job_data['company']

                # Idempotent storage: get or create to prevent duplicates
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

                # Skip re-processing if job already has skills attached (saves LLM tokens)
                if not created and job.skills.exists():
                    self.stdout.write(f"   • [SKIP] {title[:40]} @ {company} (Already categorized)")
                    total_skipped += 1
                    continue

                # AI Extraction: Groq LPU primary, Gemini fallback
                extracted = extract_skills_with_ai(
                    job_data['description'],
                    existing_categories=existing_categories
                )

                if not extracted:
                    self.stdout.write(f"   • {title[:40]} @ {company} (No tech skills extracted)")
                    continue

                # Relate extracted skills and categories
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

                self.stdout.write(self.style.SUCCESS(f"✔[SAVED] {title[:35]} @ {company}"))
                self.stdout.write(f"     Skills ({len(skill_names)}): {', '.join(skill_names[:5])}...")
                total_saved += 1

                # Polite pause to avoid bursting API limits
                time.sleep(1)

        elapsed = round(time.time() - start_time, 2)

        self.stdout.write("\n" + "=" * 65)
        self.stdout.write(self.style.SUCCESS(f"ETL PIPELINE COMPLETED IN {elapsed}s"))
        self.stdout.write(f"   • New Jobs Ingested:    {total_saved}")
        self.stdout.write(f"   • Duplicate Skipped:    {total_skipped}")
        self.stdout.write(f"   • Total DB Jobs:        {Job.objects.count()}")
        self.stdout.write(f"   • Total Unique Skills:  {Skill.objects.count()}")
        self.stdout.write(f"   • Total Categories:     {Category.objects.count()}")
        self.stdout.write("=" * 65 + "\n")
