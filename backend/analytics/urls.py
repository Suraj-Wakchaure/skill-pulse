from django.urls import path
from .views import skill_gap_api, get_stats_api, get_top_skills_api, get_categories_api

urlpatterns=[
    path('skill-gap/', skill_gap_api, name='skill-gap-api'),
    path('stats/', get_stats_api, name='stats-api'),
    path('skills/top/', get_top_skills_api, name='top-skills-api'),
    path('categories/', get_categories_api, name='categories-api'),
]