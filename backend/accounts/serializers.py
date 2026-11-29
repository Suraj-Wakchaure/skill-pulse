from rest_framework import serializers
from .models import LearningPath

class LearningPathSerializer(serializers.ModelSerializer):
    class Meta:
        model =  LearningPath
        fields = [
            'id', 'target_role', 'progress', 'steps', 'completed_steps', 'ai_roadmap', 'created_at'
        ]
        read_only_fields=['id', 'created_at']



