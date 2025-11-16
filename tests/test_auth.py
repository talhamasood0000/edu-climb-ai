"""
Tests for authentication endpoints.
"""
import pytest
from django.urls import reverse
from rest_framework import status


@pytest.mark.django_db
class TestUserRegistration:
    """Tests for user registration."""

    def test_register_student(self, api_client):
        """Test student registration."""
        url = reverse('user-register')
        data = {
            'username': 'newstudent',
            'email': 'student@test.com',
            'password': 'testpass123',
            'password2': 'testpass123',
            'is_teacher': False
        }
        response = api_client.post(url, data)
        assert response.status_code == status.HTTP_201_CREATED
        assert 'username' in response.data
        assert response.data['is_teacher'] is False

    def test_register_teacher(self, api_client):
        """Test teacher registration."""
        url = reverse('user-register')
        data = {
            'username': 'newteacher',
            'email': 'teacher@test.com',
            'password': 'testpass123',
            'password2': 'testpass123',
            'is_teacher': True
        }
        response = api_client.post(url, data)
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['is_teacher'] is True

    def test_register_password_mismatch(self, api_client):
        """Test registration with mismatched passwords."""
        url = reverse('user-register')
        data = {
            'username': 'testuser',
            'email': 'test@test.com',
            'password': 'testpass123',
            'password2': 'different123',
            'is_teacher': False
        }
        response = api_client.post(url, data)
        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
class TestJWTAuthentication:
    """Tests for JWT token authentication."""

    def test_obtain_token(self, api_client, student_user):
        """Test obtaining JWT token."""
        url = reverse('token_obtain_pair')
        data = {
            'username': 'student',
            'password': 'testpass123'
        }
        response = api_client.post(url, data)
        assert response.status_code == status.HTTP_200_OK
        assert 'access' in response.data
        assert 'refresh' in response.data

    def test_refresh_token(self, api_client, student_user):
        """Test refreshing JWT token."""
        # First get tokens
        url = reverse('token_obtain_pair')
        data = {
            'username': 'student',
            'password': 'testpass123'
        }
        response = api_client.post(url, data)
        refresh_token = response.data['refresh']

        # Then refresh
        url = reverse('token_refresh')
        data = {'refresh': refresh_token}
        response = api_client.post(url, data)
        assert response.status_code == status.HTTP_200_OK
        assert 'access' in response.data
