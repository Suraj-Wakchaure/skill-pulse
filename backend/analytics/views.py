from rest_framework.decorators import api_view
from rest_framework import status
from rest_framework.response import Response
from analytics.services import analyze_skill_gap
from django.db.models import Count

@api_view(['POST'])
def skill_gap_api(request):
    data = request.data
    user_skills = data.get('skills', [])
    target_role = data.get('role', "").strip()

    if not target_role:
        return Response(
            {
                "success": False, 
                "error": "Target role is required" 
            },
                status=status.HTTP_400_BAD_REQUEST
           
      )

    result = analyze_skill_gap(user_skills, target_role)

    if not result.get("success"):
        return Response(
            result,
            status=status.HTTP_404_NOT_FOUND
        )
    
    return Response(
        {
            "success": True,
            "data": result
        },
            status=status.HTTP_200_OK
    )



from jobs.models import Job
from skills.models import Skill, Category

@api_view(['GET'])
def get_stats_api(request):
    total_jobs = Job.objects.count()
    unique_skills = Skill.objects.count()
    total_categories = Category.objects.count()

    total_skill_mentions = Job.skills.through.objects.count()
    avg_skills_per_job = round(total_skill_mentions / total_jobs, 1) if total_jobs > 0 else 0.0

    return Response({
        "success": True,
        "data": {
            "totalJobs": total_jobs,
            "uniqueSkills": unique_skills,
            "totalCategories": total_categories,
            "avgSkillsPerJob": avg_skills_per_job,
            "sources": ["Adzuna"]
        }
    }, status=status.HTTP_200_OK)

@api_view(['GET'])
def get_top_skills_api(request):
    total_jobs = Job.objects.count()

    top_skills_qs = (
        Skill.objects.annotate(job_count=Count('jobs'))
        .filter(job_count__gt=0)
        .order_by('-job_count')[:10]
    )

    data = []
    for rank, skill in enumerate(top_skills_qs, 1):
        percentage = (skill.job_count / total_jobs * 100) if total_jobs > 0 else 0.0
        data.append({
            "rank": rank,
            "skill": skill.name,
            "jobs": skill.job_count,
            "percentage": f"{percentage:.1f}%"
        })

    return Response({
        "success": True,
        "data": data
    }, status=status.HTTP_200_OK)



@api_view(['GET'])
def get_categories_api(request):
    total_mentions = Job.skills.through.objects.count()

    categories_qs = (
        Category.objects.annotate(mentions=Count('skills__jobs'))
        .filter(mentions__gt=0)
        .order_by('-mentions')
    )

    data = []
    for cat in categories_qs:
        percentage = (cat.mentions / total_mentions * 100) if total_mentions > 0 else 0.0
        data.append({
            "category": cat.name,
            "mentions": cat.mentions,
            "percentage": f"{percentage:.1f}%"
        })

    return Response({
        "success": True,
        "data": data
    }, status=status.HTTP_200_OK)