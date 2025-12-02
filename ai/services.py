"""
AI services for question generation and answer evaluation.
"""
import json
import logging
from typing import Dict, Optional
from django.conf import settings
from django.utils import timezone

from langchain_groq import ChatGroq
from langchain.schema import SystemMessage, HumanMessage

from .vector_store import VectorStoreManager
from .prompts import PromptTemplates

logger = logging.getLogger(__name__)


class QuestionGenerationService:
    """
    Service for generating MCQ questions using LangChain + Groq.
    """

    def __init__(self):
        self.llm = ChatGroq(
            api_key=settings.GROQ_API_KEY,
            model_name=settings.GROQ_MODEL_NAME,
            temperature=0.7,
        )
        self.vector_store = VectorStoreManager()

    def generate_question(
        self,
        topic_id: int,
        difficulty: str = 'MEDIUM',
        history: Optional[list] = None
    ) -> Dict:
        """
        Generate a single MCQ question.
        """
        try:
            # Get relevant context from vector store
            query = f"Generate {difficulty.lower()} difficulty question"
            context = self.vector_store.get_chunks_for_context(
                topic_id=topic_id,
                query=query,
                difficulty=difficulty,
                history=history or []
            )

            if not context:
                raise ValueError("No context available for question generation")

            # Get prompts
            prompts = PromptTemplates.get_question_generation_prompt(
                difficulty=difficulty,
                context=context,
                history=history or []
            )

            # Call LLM
            messages = [
                SystemMessage(content=prompts['system']),
                HumanMessage(content=prompts['user'])
            ]

            response = self.llm.invoke(messages)
            response_text = response.content

            # Parse JSON response
            # Try to extract JSON from markdown code blocks if present
            if '```json' in response_text:
                response_text = response_text.split('```json')[1].split('```')[0].strip()
            elif '```' in response_text:
                response_text = response_text.split('```')[1].split('```')[0].strip()

            question_data = json.loads(response_text)

            # Check for error
            if 'error' in question_data:
                raise ValueError(f"LLM error: {question_data['error']}")

            # Validate response structure
            required_fields = [
                'question_text', 'options', 'correct_option_index',
                'explanation', 'model_confidence'
            ]
            for field in required_fields:
                if field not in question_data:
                    raise ValueError(f"Missing required field: {field}")

            # Validate options
            if not isinstance(question_data['options'], list) or len(question_data['options']) != 4:
                raise ValueError("Options must be a list of exactly 4 strings")

            # Validate correct_option_index
            if not isinstance(question_data['correct_option_index'], int) or \
               not 0 <= question_data['correct_option_index'] < 4:
                raise ValueError("correct_option_index must be an integer between 0 and 3")

            return question_data

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM response as JSON: {str(e)}")
            logger.error(f"Response was: {response_text}")
            raise ValueError("Invalid JSON response from LLM")
        except Exception as e:
            logger.error(f"Error generating question: {str(e)}")
            raise


class AnswerEvaluationService:
    """
    Service for evaluating student answers.
    """

    def __init__(self):
        self.llm = ChatGroq(
            api_key=settings.GROQ_API_KEY,
            model_name=settings.GROQ_MODEL_NAME,
            temperature=0.3,
        )

    def evaluate_answer(
        self,
        question_text: str,
        options: list,
        correct_index: int,
        selected_index: int
    ) -> Dict:
        """
        Evaluate a student's answer.

        Simple evaluation: compare selected_index with correct_index.
        Can be enhanced with LLM for more nuanced evaluation.
        """
        is_correct = (selected_index == correct_index)

        return {
            'is_correct': is_correct,
            'explanation': f"The correct answer is option {correct_index}: {options[correct_index]}",
            'confidence': 1.0  # Deterministic evaluation
        }


class AdaptiveDifficultyService:
    """
    Service for managing adaptive difficulty adjustment.
    """

    DIFFICULTY_ORDER = ['LOW', 'MEDIUM', 'HIGH']

    @staticmethod
    def get_next_difficulty(
        current_difficulty: str,
        is_correct: bool,
        model_confidence: float
    ) -> str:
        """
        Determine next difficulty level based on answer correctness and confidence.
        """
        current_index = AdaptiveDifficultyService.DIFFICULTY_ORDER.index(current_difficulty)

        if is_correct and model_confidence > settings.CONFIDENCE_THRESHOLD:
            # Increase difficulty
            next_index = min(current_index + 1, len(AdaptiveDifficultyService.DIFFICULTY_ORDER) - 1)
        elif not is_correct:
            # Decrease difficulty
            next_index = max(current_index - 1, 0)
        else:
            # Keep same difficulty (correct but low confidence)
            next_index = current_index

        return AdaptiveDifficultyService.DIFFICULTY_ORDER[next_index]


def generate_question(exam_attempt):
    """
    Main function to generate a question for an exam attempt.
    """
    from core.models import QuestionInstance

    service = QuestionGenerationService()

    # Get topic from exam
    topic = exam_attempt.exam.topic

    # Generate question
    question_data = service.generate_question(
        topic_id=topic.id,
        difficulty=exam_attempt.current_difficulty,
        history=exam_attempt.history
    )

    # Create QuestionInstance
    question = QuestionInstance.objects.create(
        exam_attempt=exam_attempt,
        question_text=question_data['question_text'],
        options=question_data['options'],
        correct_option_index=question_data['correct_option_index'],
        difficulty=exam_attempt.current_difficulty,
        model_confidence=question_data['model_confidence'],
        explanation=question_data.get('explanation', ''),
        ai_generated=True
    )

    return question


def evaluate_answer(question_instance, selected_option_index: int):
    """
    Main function to evaluate an answer to a question.
    """
    from core.models import AnswerAttempt

    service = AnswerEvaluationService()
    adaptive_service = AdaptiveDifficultyService()

    # Evaluate answer
    evaluation = service.evaluate_answer(
        question_text=question_instance.question_text,
        options=question_instance.options,
        correct_index=question_instance.correct_option_index,
        selected_index=selected_option_index
    )

    # Calculate score
    score_awarded = 1.0 if evaluation['is_correct'] else 0.0

    # Create AnswerAttempt
    answer_attempt = AnswerAttempt.objects.create(
        question_instance=question_instance,
        selected_option_index=selected_option_index,
        is_correct=evaluation['is_correct'],
        score_awarded=score_awarded
    )

    # Update ExamAttempt
    exam_attempt = question_instance.exam_attempt

    # Update score
    exam_attempt.score += score_awarded

    # Update difficulty for next question
    next_difficulty = adaptive_service.get_next_difficulty(
        current_difficulty=exam_attempt.current_difficulty,
        is_correct=evaluation['is_correct'],
        model_confidence=question_instance.model_confidence
    )
    exam_attempt.current_difficulty = next_difficulty

    # Update history
    history_entry = {
        'question_id': question_instance.id,
        'question': question_instance.question_text,
        'selected': selected_option_index,
        'correct': question_instance.correct_option_index,
        'is_correct': evaluation['is_correct'],
        'difficulty': question_instance.difficulty,
        'timestamp': timezone.now().isoformat()
    }
    exam_attempt.history.append(history_entry)

    exam_attempt.save()

    return answer_attempt
