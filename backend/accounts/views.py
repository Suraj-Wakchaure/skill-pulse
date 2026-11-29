from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth.models import User
from django.contrib.auth import authenticate
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from rest_framework import viewsets
from rest_framework.decorators import action
from .models import LearningPath
from .serializers import LearningPathSerializer
from rest_framework import serializers


def get_tokens_for_user(user):
    refresh = RefreshToken.for_user(user)
    return{
        'refresh': str(refresh),
        'access': str(refresh.access_token)
    }


@api_view(['POST'])
@permission_classes([AllowAny])
def signup_api(request):
    
    data = request.data
    name = data.get('name', '').strip()
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')

    if not name or not email or not password:
        return Response({
            "success": False, 
            "error": "Name, email, and password are required"
        }, status=status.HTTP_400_BAD_REQUEST)
    
    if len(password) < 6:
        return Response({
            "success": False,
            "error": "Password must be at least 6 char longer"
        }, status=status.HTTP_400_BAD_REQUEST)
    

    if User.objects.filter(username=email).exists() or User.objects.filter(email=email).exists():
        return Response({
            "success": False,
            "error": "User with this email already exists."
        }, status=status.HTTP_409_CONFLICT)
    
    user = User.objects.create_user(
        username=email,
        email=email,
        password=password,
        first_name=name
    )

    tokens = get_tokens_for_user(user)

    return Response({
        "success": True,
        "message": "Account created successfully!",
        "tokens": tokens,
        "user":{
            "id": user.id,
            "name": user.first_name,
            "email": user.email
        }
    }, status=status.HTTP_201_CREATED)


@api_view(['POST'])
@permission_classes([AllowAny])
def login_api(request):
    data = request.data
    email = data.get('email', "").strip().lower()
    password = data.get('password', "")

    if not email or not password:
        return Response({
            "success": False,
            "error": "Email and password are required"
        }, status=status.HTTP_400_BAD_REQUEST)

    user = authenticate(username=email, password=password)

    if not user:
        return Response(
            {
                "success": False,
                "error": "Invalid email or password"
            }, status=status.HTTP_401_UNAUTHORIZED
        )

    tokens = get_tokens_for_user(user)

    return Response({
        "success":  True,
        "message": "Login Successful!",
        "tokens": tokens,
        "user": {
            "id": user.id,
            "name": user.first_name,
            "email": user.email
        }
    }, status= status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def me_api(request):

    user = request.user
    return Response({
        "success": True,
        "user": {
            "id": user.id,
            "name": user.first_name,
            "email": user.email
        }
    }, status=status.HTTP_200_OK)




class LearningPathViewSet(viewsets.ModelViewSet):
    serializer_class = LearningPathSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return self.request.user.learning_paths.all()

    
    def perform_create(self, serializer):
        user = self.request.user
        
        if user.learning_paths.count() >= 3:
            raise serializers.ValidationError(
                "You can only have up to 3 learning paths."
            )
        
        missing_skills = self.request.data.get('missing_skills', [])
        steps=[]
        for index, item in enumerate(missing_skills[:5], 1):
            skill = item.get('skill', '')
            priority = item.get('priority', 'HIGH')
            duration = item.get('estimated_time', '4-6 weeks')

            steps.append({
                'id': index,
                'title': f"Master {skill}",
                'description': f"Priority: {priority}. Timeline: {duration}.",
                'skills': [skill],
                'status': 'active' if index == 1 else 'locked',
                'duration': duration
            })
        
        serializer.save(user=user, steps=steps)


    @action(detail=True, methods=['put'])
    def progress(self, request, pk=None):
        """Custom endpoint: PUT /api/paths/{id}/progress/"""
        path = self.get_object()
        
        completed_steps = request.data.get('completed_steps', [])
        progress = request.data.get('progress', 0)

        # Update step statuses in the JSON
        for step in path.steps:
            if step['id'] in completed_steps:
                step['status'] = 'completed'
            elif step['id'] == (max(completed_steps, default=0) + 1):
                step['status'] = 'active'
            else:
                step['status'] = 'locked'

        path.completed_steps = completed_steps
        path.progress = progress
        path.save(update_fields=['steps', 'completed_steps', 'progress', 'updated_at'])

        return Response({
            "success": True, 
            "progress": path.progress,
            "completed_steps": path.completed_steps
        })