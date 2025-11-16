"""
Tests for topic endpoints.
"""
import pytest
from django.urls import reverse
from rest_framework import status
from core.models import Topic


@pytest.mark.django_db
class TestTopicAPI:
    """Tests for Topic API."""

    def test_create_topic_as_teacher(self, authenticated_teacher_client):
        """Test creating a topic as a teacher."""
        url = reverse('topic-list')
        data = {
            'title': 'New Topic',
            'description': 'Test description'
        }
        response = authenticated_teacher_client.post(url, data)
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['title'] == 'New Topic'
        assert 'slug' in response.data

    def test_create_topic_as_student_forbidden(self, authenticated_student_client):
        """Test that students cannot create topics."""
        url = reverse('topic-list')
        data = {
            'title': 'New Topic',
            'description': 'Test description'
        }
        response = authenticated_student_client.post(url, data)
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_list_topics_as_student(self, authenticated_student_client, topic):
        """Test listing topics as student (only processed topics)."""
        url = reverse('topic-list')
        response = authenticated_student_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) >= 1

    def test_list_topics_as_teacher(self, authenticated_teacher_client, teacher_user):
        """Test listing topics as teacher (only own topics)."""
        # Create a topic
        Topic.objects.create(
            title='My Topic',
            created_by=teacher_user
        )
        url = reverse('topic-list')
        response = authenticated_teacher_client.get(url)
        assert response.status_code == status.HTTP_200_OK

    def test_get_topic_detail(self, authenticated_student_client, topic):
        """Test retrieving topic details."""
        url = reverse('topic-detail', kwargs={'slug': topic.slug})
        response = authenticated_student_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert response.data['title'] == topic.title
