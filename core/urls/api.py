"""
Core API URLs.
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from core.views import (
    TopicViewSet, ExamViewSet, ExamAttemptViewSet, QuestionInstanceViewSet
)

router = DefaultRouter()
router.register(r'topics', TopicViewSet, basename='topic')
router.register(r'exams', ExamViewSet, basename='exam')
router.register(r'attempts', ExamAttemptViewSet, basename='attempt')
router.register(r'questions', QuestionInstanceViewSet, basename='question')

urlpatterns = [
    path('', include(router.urls)),
]
