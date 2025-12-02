"""
Tests for permissions and role-based access control.
"""
import pytest
from rest_framework import status
from core.models import Topic, Exam, ExamAttempt
from ingest.models import Document


@pytest.mark.django_db
class TestTeacherPermissions:
    """Tests for teacher-only permissions."""

    def test_teacher_can_create_topic(self, authenticated_teacher_client):
        """Test teacher can create topics."""
        url = '/api/topics/'
        data = {'title': 'New Topic', 'description': 'Test'}
        response = authenticated_teacher_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_201_CREATED

    def test_teacher_can_upload_document(self, authenticated_teacher_client, topic):
        """Test teacher can upload documents."""
        url = '/api/documents/'
        data = {
            'topic': topic.id,
            'title': 'Test Doc',
            'text': 'Content'
        }
        response = authenticated_teacher_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_201_CREATED

    def test_teacher_can_create_exam(self, authenticated_teacher_client, topic):
        """Test teacher can create exams."""
        url = '/api/exams/'
        data = {
            'topic': topic.id,
            'title': 'Test Exam',
            'description': 'Test',
            'settings': {}
        }
        response = authenticated_teacher_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_201_CREATED

    def test_teacher_can_view_all_attempts(self, authenticated_teacher_client, exam, student_user):
        """Test teacher can view all exam attempts."""
        # Create an attempt
        ExamAttempt.objects.create(exam=exam, student=student_user)

        url = '/api/attempts/'
        response = authenticated_teacher_client.get(url)
        assert response.status_code == status.HTTP_200_OK


@pytest.mark.django_db
class TestStudentPermissions:
    """Tests for student permissions."""

    def test_student_cannot_create_topic(self, authenticated_student_client):
        """Test student cannot create topics."""
        url = '/api/topics/'
        data = {'title': 'New Topic', 'description': 'Test'}
        response = authenticated_student_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_student_cannot_upload_document(self, authenticated_student_client, topic):
        """Test student cannot upload documents."""
        url = '/api/documents/'
        data = {
            'topic': topic.id,
            'title': 'Test Doc',
            'text': 'Content'
        }
        response = authenticated_student_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_student_cannot_create_exam(self, authenticated_student_client, topic):
        """Test student cannot create exams."""
        url = '/api/exams/'
        data = {
            'topic': topic.id,
            'title': 'Test Exam',
            'description': 'Test'
        }
        response = authenticated_student_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_student_can_view_processed_topics(self, authenticated_student_client, topic):
        """Test student can view processed topics."""
        url = '/api/topics/'
        response = authenticated_student_client.get(url)
        assert response.status_code == status.HTTP_200_OK

    def test_student_can_start_exam_attempt(self, authenticated_student_client, exam):
        """Test student can start exam attempts."""
        url = '/api/attempts/'
        data = {'exam': exam.id}
        response = authenticated_student_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_201_CREATED

    def test_student_can_only_view_own_attempts(self, authenticated_student_client, exam, student_user, teacher_user):
        """Test student can only see their own attempts."""
        # Create student's own attempt
        ExamAttempt.objects.create(exam=exam, student=student_user)

        # Create another student
        from django.contrib.auth import get_user_model
        User = get_user_model()
        other_student = User.objects.create_user(
            username='other_student',
            password='pass123',
            is_teacher=False
        )

        # Create another exam for context
        other_exam = Exam.objects.create(
            topic=exam.topic,
            created_by=teacher_user,
            title='Other Exam'
        )
        ExamAttempt.objects.create(exam=other_exam, student=other_student)

        url = '/api/attempts/'
        response = authenticated_student_client.get(url)
        assert response.status_code == status.HTTP_200_OK

        # Should only see own attempt
        for attempt in response.data['results']:
            assert attempt['student']['id'] == student_user.id


@pytest.mark.django_db
class TestUnauthenticatedAccess:
    """Tests for unauthenticated access."""

    def test_cannot_access_topics_without_auth(self, api_client):
        """Test cannot access topics without authentication."""
        url = '/api/topics/'
        response = api_client.get(url)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_cannot_access_exams_without_auth(self, api_client):
        """Test cannot access exams without authentication."""
        url = '/api/exams/'
        response = api_client.get(url)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_cannot_start_attempt_without_auth(self, api_client, exam):
        """Test cannot start exam attempt without authentication."""
        url = '/api/attempts/'
        data = {'exam': exam.id}
        response = api_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_can_register_without_auth(self, api_client):
        """Test registration endpoint is public."""
        url = '/api/auth/register/'
        data = {
            'username': 'newuser',
            'email': 'new@test.com',
            'password': 'pass123',
            'password2': 'pass123',
            'is_teacher': False
        }
        response = api_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_201_CREATED

    def test_can_get_token_without_auth(self, api_client, student_user):
        """Test token endpoint is public."""
        url = '/api/auth/token/'
        data = {
            'username': 'student',
            'password': 'testpass123'
        }
        response = api_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_200_OK
