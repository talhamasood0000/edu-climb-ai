"""
Tests for AI services including vector store, question generation, and answer evaluation.
"""
import pytest
from unittest.mock import patch, MagicMock
import json
from ai.vector_store import VectorStoreManager
from ai.services import (
    QuestionGenerationService,
    AnswerEvaluationService,
    AdaptiveDifficultyService,
    generate_question,
    evaluate_answer
)
from ai.models import DocumentChunk
from core.models import QuestionInstance, AnswerAttempt


class TestVectorStoreManager:
    """Tests for vector store operations."""

    @patch('ai.vector_store.SentenceTransformer')
    def test_generate_embedding(self, mock_transformer):
        """Test embedding generation."""
        # Mock the transformer
        mock_model = MagicMock()
        mock_model.encode.return_value = MagicMock(tolist=lambda: [0.1] * 384)
        mock_transformer.return_value = mock_model

        vector_store = VectorStoreManager()
        embedding = vector_store.generate_embedding("Test text")

        assert len(embedding) == 384
        assert all(isinstance(x, float) for x in embedding)

    @pytest.mark.django_db
    @patch('ai.vector_store.SentenceTransformer')
    def test_search_similar_chunks(self, mock_transformer, topic, teacher_user):
        """Test searching for similar chunks."""
        from ingest.models import Document

        # Create a document and chunks
        document = Document.objects.create(
            topic=topic,
            uploaded_by=teacher_user,
            title="Test Doc",
            text="Test content"
        )

        # Create chunks with embeddings
        for i in range(5):
            DocumentChunk.objects.create(
                document=document,
                topic=topic,
                text=f"Test chunk {i}",
                chunk_index=i,
                embedding=[0.1 + i * 0.01] * 384
            )

        # Mock the transformer
        mock_model = MagicMock()
        mock_model.encode.return_value = MagicMock(tolist=lambda: [0.1] * 384)
        mock_transformer.return_value = mock_model

        vector_store = VectorStoreManager()
        chunks = vector_store.search_similar_chunks(topic.id, "test query", top_k=3)

        assert len(chunks) <= 3

    @pytest.mark.django_db
    @patch('ai.vector_store.SentenceTransformer')
    def test_get_chunks_for_context(self, mock_transformer, topic, teacher_user):
        """Test getting chunks formatted as context."""
        from ingest.models import Document

        # Create a document and chunks
        document = Document.objects.create(
            topic=topic,
            uploaded_by=teacher_user,
            title="Test Doc",
            text="Test content"
        )

        DocumentChunk.objects.create(
            document=document,
            topic=topic,
            text="Python is a programming language.",
            chunk_index=0,
            embedding=[0.1] * 384
        )

        # Mock the transformer
        mock_model = MagicMock()
        mock_model.encode.return_value = MagicMock(tolist=lambda: [0.1] * 384)
        mock_transformer.return_value = mock_model

        vector_store = VectorStoreManager()
        context = vector_store.get_chunks_for_context(topic.id, "python")

        assert isinstance(context, str)
        assert "[Context" in context or context == ""


class TestQuestionGenerationService:
    """Tests for question generation."""

    @patch('ai.services.ChatGroq')
    @patch('ai.services.VectorStoreManager')
    def test_generate_question_success(self, mock_vector_store, mock_llm):
        """Test successful question generation."""
        # Mock vector store
        mock_vector_instance = MagicMock()
        mock_vector_instance.get_chunks_for_context.return_value = "Python is a programming language."
        mock_vector_store.return_value = mock_vector_instance

        # Mock LLM response
        mock_response = MagicMock()
        mock_response.content = json.dumps({
            "question_text": "What is Python?",
            "options": ["A language", "A snake", "A tool", "A framework"],
            "correct_option_index": 0,
            "explanation": "Python is a programming language.",
            "model_confidence": 0.9
        })

        mock_llm_instance = MagicMock()
        mock_llm_instance.invoke.return_value = mock_response
        mock_llm.return_value = mock_llm_instance

        service = QuestionGenerationService()
        question_data = service.generate_question(topic_id=1, difficulty='MEDIUM')

        assert question_data['question_text'] == "What is Python?"
        assert len(question_data['options']) == 4
        assert question_data['correct_option_index'] == 0
        assert 0 <= question_data['model_confidence'] <= 1

    @patch('ai.services.ChatGroq')
    @patch('ai.services.VectorStoreManager')
    def test_generate_question_with_markdown_json(self, mock_vector_store, mock_llm):
        """Test question generation with JSON in markdown code block."""
        # Mock vector store
        mock_vector_instance = MagicMock()
        mock_vector_instance.get_chunks_for_context.return_value = "Test content"
        mock_vector_store.return_value = mock_vector_instance

        # Mock LLM response with markdown
        mock_response = MagicMock()
        mock_response.content = """```json
{
    "question_text": "Test question?",
    "options": ["A", "B", "C", "D"],
    "correct_option_index": 1,
    "explanation": "Test explanation",
    "model_confidence": 0.8
}
```"""

        mock_llm_instance = MagicMock()
        mock_llm_instance.invoke.return_value = mock_response
        mock_llm.return_value = mock_llm_instance

        service = QuestionGenerationService()
        question_data = service.generate_question(topic_id=1, difficulty='LOW')

        assert question_data['question_text'] == "Test question?"
        assert question_data['correct_option_index'] == 1

    @patch('ai.services.ChatGroq')
    @patch('ai.services.VectorStoreManager')
    def test_generate_question_insufficient_material(self, mock_vector_store, mock_llm):
        """Test handling of insufficient material error."""
        # Mock vector store
        mock_vector_instance = MagicMock()
        mock_vector_instance.get_chunks_for_context.return_value = "Test"
        mock_vector_store.return_value = mock_vector_instance

        # Mock LLM error response
        mock_response = MagicMock()
        mock_response.content = json.dumps({"error": "INSUFFICIENT_MATERIAL"})

        mock_llm_instance = MagicMock()
        mock_llm_instance.invoke.return_value = mock_response
        mock_llm.return_value = mock_llm_instance

        service = QuestionGenerationService()

        with pytest.raises(ValueError, match="INSUFFICIENT_MATERIAL"):
            service.generate_question(topic_id=1, difficulty='HIGH')

    @patch('ai.services.VectorStoreManager')
    def test_generate_question_no_context(self, mock_vector_store):
        """Test error when no context is available."""
        # Mock vector store with no context
        mock_vector_instance = MagicMock()
        mock_vector_instance.get_chunks_for_context.return_value = ""
        mock_vector_store.return_value = mock_vector_instance

        service = QuestionGenerationService()

        with pytest.raises(ValueError, match="No context available"):
            service.generate_question(topic_id=1, difficulty='MEDIUM')


class TestAnswerEvaluationService:
    """Tests for answer evaluation."""

    def test_evaluate_correct_answer(self):
        """Test evaluation of correct answer."""
        service = AnswerEvaluationService()

        result = service.evaluate_answer(
            question_text="What is 2+2?",
            options=["3", "4", "5", "6"],
            correct_index=1,
            selected_index=1
        )

        assert result['is_correct'] is True
        assert result['confidence'] == 1.0

    def test_evaluate_incorrect_answer(self):
        """Test evaluation of incorrect answer."""
        service = AnswerEvaluationService()

        result = service.evaluate_answer(
            question_text="What is 2+2?",
            options=["3", "4", "5", "6"],
            correct_index=1,
            selected_index=2
        )

        assert result['is_correct'] is False
        assert 'explanation' in result


class TestAdaptiveDifficultyService:
    """Tests for adaptive difficulty adjustment."""

    def test_increase_difficulty_correct_high_confidence(self):
        """Test difficulty increases on correct answer with high confidence."""
        next_diff = AdaptiveDifficultyService.get_next_difficulty(
            current_difficulty='LOW',
            is_correct=True,
            model_confidence=0.9
        )
        assert next_diff == 'MEDIUM'

    def test_increase_difficulty_from_medium_to_high(self):
        """Test difficulty increases from MEDIUM to HIGH."""
        next_diff = AdaptiveDifficultyService.get_next_difficulty(
            current_difficulty='MEDIUM',
            is_correct=True,
            model_confidence=0.8
        )
        assert next_diff == 'HIGH'

    def test_maintain_difficulty_at_max(self):
        """Test difficulty stays at HIGH when already at maximum."""
        next_diff = AdaptiveDifficultyService.get_next_difficulty(
            current_difficulty='HIGH',
            is_correct=True,
            model_confidence=0.9
        )
        assert next_diff == 'HIGH'

    def test_decrease_difficulty_incorrect(self):
        """Test difficulty decreases on incorrect answer."""
        next_diff = AdaptiveDifficultyService.get_next_difficulty(
            current_difficulty='MEDIUM',
            is_correct=False,
            model_confidence=0.8
        )
        assert next_diff == 'LOW'

    def test_maintain_difficulty_at_min(self):
        """Test difficulty stays at LOW when already at minimum."""
        next_diff = AdaptiveDifficultyService.get_next_difficulty(
            current_difficulty='LOW',
            is_correct=False,
            model_confidence=0.5
        )
        assert next_diff == 'LOW'

    def test_maintain_difficulty_correct_low_confidence(self):
        """Test difficulty maintained on correct answer with low confidence."""
        next_diff = AdaptiveDifficultyService.get_next_difficulty(
            current_difficulty='MEDIUM',
            is_correct=True,
            model_confidence=0.5
        )
        assert next_diff == 'MEDIUM'


@pytest.mark.django_db
class TestQuestionGenerationIntegration:
    """Integration tests for question generation."""

    @patch('ai.services.ChatGroq')
    @patch('ai.services.VectorStoreManager')
    def test_generate_question_creates_instance(self, mock_vector_store, mock_llm, exam, student_user):
        """Test that generate_question creates a QuestionInstance."""
        from core.models import ExamAttempt

        # Create exam attempt
        attempt = ExamAttempt.objects.create(
            exam=exam,
            student=student_user
        )

        # Mock vector store
        mock_vector_instance = MagicMock()
        mock_vector_instance.get_chunks_for_context.return_value = "Python is great."
        mock_vector_store.return_value = mock_vector_instance

        # Mock LLM
        mock_response = MagicMock()
        mock_response.content = json.dumps({
            "question_text": "What is Python?",
            "options": ["Language", "Snake", "Tool", "Framework"],
            "correct_option_index": 0,
            "explanation": "Python is a programming language.",
            "model_confidence": 0.85
        })
        mock_llm_instance = MagicMock()
        mock_llm_instance.invoke.return_value = mock_response
        mock_llm.return_value = mock_llm_instance

        # Generate question
        question = generate_question(attempt)

        assert question.id is not None
        assert question.exam_attempt == attempt
        assert question.question_text == "What is Python?"
        assert len(question.options) == 4
        assert question.difficulty == 'MEDIUM'


@pytest.mark.django_db
class TestAnswerEvaluationIntegration:
    """Integration tests for answer evaluation."""

    def test_evaluate_answer_creates_answer_attempt(self, exam, student_user):
        """Test that evaluate_answer creates an AnswerAttempt."""
        from core.models import ExamAttempt

        # Create exam attempt and question
        attempt = ExamAttempt.objects.create(
            exam=exam,
            student=student_user,
            current_difficulty='MEDIUM',
            score=0.0
        )

        question = QuestionInstance.objects.create(
            exam_attempt=attempt,
            question_text="What is 2+2?",
            options=["3", "4", "5", "6"],
            correct_option_index=1,
            difficulty='MEDIUM',
            model_confidence=0.9
        )

        # Evaluate correct answer
        answer = evaluate_answer(question, 1)

        assert answer.id is not None
        assert answer.question_instance == question
        assert answer.selected_option_index == 1
        assert answer.is_correct is True
        assert answer.score_awarded == 1.0

    def test_evaluate_answer_updates_attempt_score(self, exam, student_user):
        """Test that evaluation updates exam attempt score."""
        from core.models import ExamAttempt

        attempt = ExamAttempt.objects.create(
            exam=exam,
            student=student_user,
            current_difficulty='MEDIUM',
            score=0.0
        )

        question = QuestionInstance.objects.create(
            exam_attempt=attempt,
            question_text="Test question?",
            options=["A", "B", "C", "D"],
            correct_option_index=2,
            difficulty='MEDIUM',
            model_confidence=0.8
        )

        # Evaluate correct answer
        evaluate_answer(question, 2)

        attempt.refresh_from_db()
        assert attempt.score == 1.0

    def test_evaluate_answer_adjusts_difficulty(self, exam, student_user):
        """Test that evaluation adjusts difficulty."""
        from core.models import ExamAttempt

        attempt = ExamAttempt.objects.create(
            exam=exam,
            student=student_user,
            current_difficulty='MEDIUM',
            score=0.0
        )

        question = QuestionInstance.objects.create(
            exam_attempt=attempt,
            question_text="Test question?",
            options=["A", "B", "C", "D"],
            correct_option_index=0,
            difficulty='MEDIUM',
            model_confidence=0.9
        )

        # Evaluate correct answer with high confidence
        evaluate_answer(question, 0)

        attempt.refresh_from_db()
        assert attempt.current_difficulty == 'HIGH'

    def test_evaluate_answer_adds_to_history(self, exam, student_user):
        """Test that evaluation adds to attempt history."""
        from core.models import ExamAttempt

        attempt = ExamAttempt.objects.create(
            exam=exam,
            student=student_user,
            current_difficulty='LOW',
            score=0.0,
            history=[]
        )

        question = QuestionInstance.objects.create(
            exam_attempt=attempt,
            question_text="Test?",
            options=["A", "B", "C", "D"],
            correct_option_index=1,
            difficulty='LOW',
            model_confidence=0.7
        )

        evaluate_answer(question, 1)

        attempt.refresh_from_db()
        assert len(attempt.history) == 1
        assert attempt.history[0]['question_id'] == question.id
        assert attempt.history[0]['is_correct'] is True
