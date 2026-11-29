from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import login_api, signup_api, me_api
from rest_framework_simplejwt.views import TokenRefreshView
from .views import LearningPathViewSet

router = DefaultRouter()
router.register('paths', LearningPathViewSet, basename='learning-path')

urlpatterns = [
    path('auth/signup/', signup_api, name="auth-signup"),
    path('auth/login/', login_api, name="auth-login"),
    path('auth/me/', me_api, name="auth-me"),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name="token-refresh"),
    path('', include(router.urls)),
]