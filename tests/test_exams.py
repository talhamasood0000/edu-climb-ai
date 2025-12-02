"""
Tests for exam and exam attempt functionality.
"""
import pytest
from django.urls import reverse
from rest_framework import status
from core.models import ExamAttempt


@pytest.mark.django_db
class TestExamAPI:
    """Tests for Exam API."""

    def test_create_exam_as_teacher(self, authenticated_teacher_client, topic):
        """Test creating an exam as a teacher."""
        url = reverse('exam-list')
        data = {
            'topic': topic.id,
            'title': 'New Exam',
            'description': 'Test exam',
            'settings': {'max_questions': 10}
        }
        response = authenticated_teacher_client.post(url, data)
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['title'] == 'New Exam'

    def test_create_exam_as_student_forbidden(self, authenticated_student_client, topic):
        """Test that students cannot create exams."""
        url = reverse('exam-list')
        data = {
            'topic': topic.id,
            'title': 'New Exam',
            'description': 'Test exam'
        }
        response = authenticated_student_client.post(url, data)
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_list_exams(self, authenticated_student_client, exam):
        """Test listing exams."""
        url = reverse('exam-list')
        response = authenticated_student_client.get(url)
        assert response.status_code == status.HTTP_200_OK


@pytest.mark.django_db
class TestExamAttemptAPI:
    """Tests for Exam Attempt API."""

    def test_start_exam_attempt(self, authenticated_student_client, exam, student_user):
        """Test starting an exam attempt."""
        url = reverse('attempt-list')
        data = {'exam': exam.id}
        response = authenticated_student_client.post(url, data)
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['status'] == 'IN_PROGRESS'
        assert response.data['current_difficulty'] == 'MEDIUM'

    def test_list_own_attempts(self, authenticated_student_client, exam, student_user):
        """Test listing student's own attempts."""
        # Create an attempt
        ExamAttempt.objects.create(
            exam=exam,
            student=student_user
        )
        url = reverse('attempt-list')
        response = authenticated_student_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) >= 1

    def test_finish_exam_attempt(self, authenticated_student_client, exam, student_user):
        """Test finishing an exam attempt."""
        # Create an attempt
        attempt = ExamAttempt.objects.create(
            exam=exam,
            student=student_user
        )
        url = reverse('attempt-finish', kwargs={'pk': attempt.id})
        response = authenticated_student_client.post(url)
        assert response.status_code == status.HTTP_200_OK

        # Verify status changed
        attempt.refresh_from_db()
        assert attempt.status == 'FINISHED'
        assert attempt.finished_at is not None
