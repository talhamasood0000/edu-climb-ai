"""
Pytest configuration and fixtures.
"""
import pytest
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model

User = get_user_model()


@pytest.fixture
def api_client():
    """API client fixture."""
    return APIClient()


@pytest.fixture
def teacher_user(db):
    """Create a teacher user."""
    return User.objects.create_user(
        username='teacher',
        email='teacher@example.com',
        password='testpass123',
        is_teacher=True
    )


@pytest.fixture
def student_user(db):
    """Create a student user."""
    return User.objects.create_user(
        username='student',
        email='student@example.com',
        password='testpass123',
        is_teacher=False
    )


@pytest.fixture
def authenticated_teacher_client(api_client, teacher_user):
    """Authenticated API client for teacher."""
    api_client.force_authenticate(user=teacher_user)
    return api_client


@pytest.fixture
def authenticated_student_client(api_client, student_user):
    """Authenticated API client for student."""
    api_client.force_authenticate(user=student_user)
    return api_client


@pytest.fixture
def topic(teacher_user):
    """Create a sample topic."""
    from core.models import Topic
    return Topic.objects.create(
        title='Python Programming',
        description='Learn Python basics',
        created_by=teacher_user,
        processed=True
    )


@pytest.fixture
def exam(topic, teacher_user):
    """Create a sample exam."""
    from core.models import Exam
    return Exam.objects.create(
        topic=topic,
        created_by=teacher_user,
        title='Python Basics Quiz',
        description='Test your Python knowledge',
        settings={'max_questions': 10}
    )
