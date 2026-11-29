from django.db import models
from django.contrib.auth.models import User

class LearningPath(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE,related_name='learning_paths')
    target_role = models.CharField(max_length=255)
    progress = models.IntegerField(default=0)
    steps = models.JSONField(default=list)
    completed_steps = models.JSONField(default=list, blank=True)
    ai_roadmap = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username}'s path to {self.target_role} ({self.progress}%)"