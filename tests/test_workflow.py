"""
End-to-end workflow tests for the complete exam flow.
"""
import pytest
from unittest.mock import patch, MagicMock
import json
from django.contrib.auth import get_user_model
from core.models import Topic, Exam, ExamAttempt, QuestionInstance
from ingest.models import Document
from ai.models import DocumentChunk

User = get_user_model()


@pytest.mark.django_db
class TestCompleteExamWorkflow:
    """End-to-end tests for complete exam workflow."""

    @patch('ai.services.ChatGroq')
    @patch('ai.services.VectorStoreManager')
    def test_complete_student_exam_flow(self, mock_vector_store, mock_llm, authenticated_student_client, topic, teacher_user):
        """Test complete student exam workflow from start to finish."""

        # Setup: Create chunks for the topic
        document = Document.objects.create(
            topic=topic,
            uploaded_by=teacher_user,
            title="Python Guide",
            text="Python content",
            status='DONE'
        )

        DocumentChunk.objects.create(
            document=document,
            topic=topic,
            text="Python is a programming language.",
            chunk_index=0,
            embedding=[0.1] * 384
        )

        # Create exam
        exam = Exam.objects.create(
            topic=topic,
            created_by=teacher_user,
            title="Python Quiz",
            settings={'max_questions': 3}
        )

        # Mock vector store
        mock_vector_instance = MagicMock()
        mock_vector_instance.get_chunks_for_context.return_value = "Python is great."
        mock_vector_store.return_value = mock_vector_instance

        # Step 1: Start exam attempt
        response = authenticated_student_client.post(
            '/api/attempts/',
            {'exam': exam.id},
            format='json'
        )
        assert response.status_code == 201
        attempt_id = response.data['id']
        assert response.data['status'] == 'IN_PROGRESS'
        assert response.data['current_difficulty'] == 'MEDIUM'

        # Step 2: Get first question (MEDIUM)
        mock_response = MagicMock()
        mock_response.content = json.dumps({
            "question_text": "What is Python?",
            "options": ["Language", "Snake", "Tool", "Framework"],
            "correct_option_index": 0,
            "explanation": "Python is a programming language.",
            "model_confidence": 0.9
        })
        mock_llm_instance = MagicMock()
        mock_llm_instance.invoke.return_value = mock_response
        mock_llm.return_value = mock_llm_instance

        response = authenticated_student_client.post(
            f'/api/attempts/{attempt_id}/next_question/'
        )
        assert response.status_code == 200
        question1_id = response.data['id']
        assert response.data['difficulty'] == 'MEDIUM'

        # Step 3: Answer first question correctly
        response = authenticated_student_client.post(
            f'/api/questions/{question1_id}/answer/',
            {'selected_option_index': 0},
            format='json'
        )
        assert response.status_code == 200
        assert response.data['is_correct'] is True
        assert response.data['score_awarded'] == 1.0

        # Verify difficulty increased to HIGH
        attempt = ExamAttempt.objects.get(id=attempt_id)
        assert attempt.current_difficulty == 'HIGH'
        assert attempt.score == 1.0

        # Step 4: Get second question (HIGH)
        mock_response.content = json.dumps({
            "question_text": "What is object-oriented programming?",
            "options": ["A paradigm", "A language", "A tool", "A library"],
            "correct_option_index": 0,
            "explanation": "OOP is a programming paradigm.",
            "model_confidence": 0.85
        })

        response = authenticated_student_client.post(
            f'/api/attempts/{attempt_id}/next_question/'
        )
        assert response.status_code == 200
        question2_id = response.data['id']
        assert response.data['difficulty'] == 'HIGH'

        # Step 5: Answer second question incorrectly
        response = authenticated_student_client.post(
            f'/api/questions/{question2_id}/answer/',
            {'selected_option_index': 1},  # Wrong answer
            format='json'
        )
        assert response.status_code == 200
        assert response.data['is_correct'] is False

        # Verify difficulty decreased to MEDIUM
        attempt.refresh_from_db()
        assert attempt.current_difficulty == 'MEDIUM'
        assert attempt.score == 1.0  # Only first question was correct

        # Step 6: Get third question (MEDIUM)
        mock_response.content = json.dumps({
            "question_text": "What is a list in Python?",
            "options": ["Data structure", "Function", "Class", "Module"],
            "correct_option_index": 0,
            "explanation": "A list is a data structure.",
            "model_confidence": 0.8
        })

        response = authenticated_student_client.post(
            f'/api/attempts/{attempt_id}/next_question/'
        )
        assert response.status_code == 200
        question3_id = response.data['id']

        # Step 7: Answer third question correctly
        response = authenticated_student_client.post(
            f'/api/questions/{question3_id}/answer/',
            {'selected_option_index': 0},
            format='json'
        )
        assert response.status_code == 200
        assert response.data['is_correct'] is True

        # Step 8: Finish exam
        response = authenticated_student_client.post(
            f'/api/attempts/{attempt_id}/finish/'
        )
        assert response.status_code == 200
        assert response.data['status'] == 'FINISHED'

        # Step 9: Get results
        response = authenticated_student_client.get(
            f'/api/attempts/{attempt_id}/results/'
        )
        assert response.status_code == 200
        assert response.data['status'] == 'FINISHED'
        assert response.data['score'] == 2.0  # 2 out of 3 correct
        assert len(response.data['questions']) == 3

    @patch('ingest.tasks.VectorStoreManager')
    @patch('ingest.tasks.DocumentProcessor')
    def test_complete_teacher_workflow(self, mock_processor, mock_vector_store, authenticated_teacher_client):
        """Test complete teacher workflow from topic creation to exam setup."""

        # Mock document processor
        mock_processor.extract_text_from_file.return_value = "Python is great"
        mock_processor.chunk_text.return_value = ["Chunk 1", "Chunk 2"]

        # Mock vector store
        mock_vector_instance = MagicMock()
        mock_vector_instance.generate_embedding.return_value = [0.1] * 384
        mock_vector_store.return_value = mock_vector_instance

        # Step 1: Create topic
        response = authenticated_teacher_client.post(
            '/api/topics/',
            {'title': 'Django Basics', 'description': 'Learn Django'},
            format='json'
        )
        assert response.status_code == 201
        topic_id = response.data['id']
        topic_slug = response.data['slug']

        # Step 2: Upload document
        response = authenticated_teacher_client.post(
            '/api/documents/',
            {
                'topic': topic_id,
                'title': 'Django Introduction',
                'text': 'Django is a web framework for Python.'
            },
            format='json'
        )
        assert response.status_code == 201
        document_id = response.data['id']

        # Step 3: Check ingestion status
        response = authenticated_teacher_client.get(
            f'/api/topics/{topic_slug}/ingest_status/'
        )
        assert response.status_code == 200
        assert 'status_breakdown' in response.data

        # Step 4: Create exam
        response = authenticated_teacher_client.post(
            '/api/exams/',
            {
                'topic': topic_id,
                'title': 'Django Quiz',
                'description': 'Test your Django knowledge',
                'settings': {'max_questions': 10}
            },
            format='json'
        )
        assert response.status_code == 201
        exam_id = response.data['id']

        # Step 5: List exams for the topic
        response = authenticated_teacher_client.get(
            f'/api/exams/?topic={topic_id}'
        )
        assert response.status_code == 200
        assert len(response.data['results']) >= 1

    def test_multiple_students_same_exam(self, authenticated_student_client, exam, student_user):
        """Test multiple students can take the same exam independently."""
        from django.contrib.auth import get_user_model
        from rest_framework.test import APIClient

        User = get_user_model()

        # Create another student
        student2 = User.objects.create_user(
            username='student2',
            password='pass123',
            is_teacher=False
        )

        # Student 1 starts exam
        response = authenticated_student_client.post(
            '/api/attempts/',
            {'exam': exam.id},
            format='json'
        )
        assert response.status_code == 201
        attempt1_id = response.data['id']

        # Student 2 starts exam
        client2 = APIClient()
        client2.force_authenticate(user=student2)

        response = client2.post(
            '/api/attempts/',
            {'exam': exam.id},
            format='json'
        )
        assert response.status_code == 201
        attempt2_id = response.data['id']

        # Verify attempts are different
        assert attempt1_id != attempt2_id

        # Verify each student can only see their own attempt
        response = authenticated_student_client.get('/api/attempts/')
        student1_attempts = [a['id'] for a in response.data['results']]
        assert attempt1_id in student1_attempts
        assert attempt2_id not in student1_attempts

    def test_student_multiple_attempts_same_exam(self, authenticated_student_client, exam):
        """Test student can take multiple attempts of same exam."""

        # First attempt
        response = authenticated_student_client.post(
            '/api/attempts/',
            {'exam': exam.id},
            format='json'
        )
        assert response.status_code == 201
        attempt1_id = response.data['id']

        # Finish first attempt
        authenticated_student_client.post(f'/api/attempts/{attempt1_id}/finish/')

        # Second attempt
        response = authenticated_student_client.post(
            '/api/attempts/',
            {'exam': exam.id},
            format='json'
        )
        assert response.status_code == 201
        attempt2_id = response.data['id']

        # Verify both attempts exist
        assert attempt1_id != attempt2_id

        response = authenticated_student_client.get('/api/attempts/')
        attempt_ids = [a['id'] for a in response.data['results']]
        assert attempt1_id in attempt_ids
        assert attempt2_id in attempt_ids


@pytest.mark.django_db
class TestEdgeCases:
    """Tests for edge cases and error handling."""

    def test_cannot_start_exam_on_unprocessed_topic(self, authenticated_student_client, teacher_user):
        """Test cannot start exam if topic is not processed."""
        # Create unprocessed topic
        topic = Topic.objects.create(
            title='Unprocessed Topic',
            created_by=teacher_user,
            processed=False
        )

        exam = Exam.objects.create(
            topic=topic,
            created_by=teacher_user,
            title='Test Exam'
        )

        response = authenticated_student_client.post(
            '/api/attempts/',
            {'exam': exam.id},
            format='json'
        )
        assert response.status_code == 400

    def test_cannot_answer_question_twice(self, authenticated_student_client, exam, student_user):
        """Test cannot answer the same question twice."""
        attempt = ExamAttempt.objects.create(exam=exam, student=student_user)

        question = QuestionInstance.objects.create(
            exam_attempt=attempt,
            question_text="Test?",
            options=["A", "B", "C", "D"],
            correct_option_index=0,
            difficulty='MEDIUM',
            model_confidence=0.8
        )

        # First answer
        response = authenticated_student_client.post(
            f'/api/questions/{question.id}/answer/',
            {'selected_option_index': 0},
            format='json'
        )
        assert response.status_code == 200

        # Second answer attempt
        response = authenticated_student_client.post(
            f'/api/questions/{question.id}/answer/',
            {'selected_option_index': 1},
            format='json'
        )
        assert response.status_code == 400
        assert 'already answered' in response.data['error'].lower()

    def test_cannot_get_question_for_finished_exam(self, authenticated_student_client, exam, student_user):
        """Test cannot get next question for finished exam."""
        attempt = ExamAttempt.objects.create(
            exam=exam,
            student=student_user,
            status='FINISHED'
        )

        response = authenticated_student_client.post(
            f'/api/attempts/{attempt.id}/next_question/'
        )
        assert response.status_code == 400
        assert 'finished' in response.data['error'].lower()

    def test_cannot_answer_question_from_other_student(self, api_client, exam, student_user):
        """Test student cannot answer questions from another student's attempt."""
        from django.contrib.auth import get_user_model

        User = get_user_model()

        # Create two students
        student1 = student_user
        student2 = User.objects.create_user(
            username='student2',
            password='pass123',
            is_teacher=False
        )

        # Student 1's attempt and question
        attempt = ExamAttempt.objects.create(exam=exam, student=student1)
        question = QuestionInstance.objects.create(
            exam_attempt=attempt,
            question_text="Test?",
            options=["A", "B", "C", "D"],
            correct_option_index=0,
            difficulty='MEDIUM',
            model_confidence=0.8
        )

        # Student 2 tries to answer student 1's question
        api_client.force_authenticate(user=student2)
        response = api_client.post(
            f'/api/questions/{question.id}/answer/',
            {'selected_option_index': 0},
            format='json'
        )
        assert response.status_code == 403
