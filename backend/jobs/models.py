from django.db import models
from skills.models import Skill

class Job(models.Model):
    title = models.CharField(max_length=255)
    company = models.CharField(max_length=255)
    location = models.CharField(max_length=255, default='India')
    description = models.TextField()
    posted_date = models.DateTimeField(null=True, blank=True)
    source= models.CharField(max_length=50, default='adzuma')
    job_url = models.URLField(max_length=1000, null=True, blank=True)

    skills = models.ManyToManyField(Skill, related_name='jobs', blank=True)

    class Meta:
        unique_together= ('title', 'company')

    def __str__(self):
        return f"{self.title} at {self.company}"