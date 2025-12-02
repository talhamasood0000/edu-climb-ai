"""
Prompt templates for LLM interactions.
"""
from typing import Dict


class PromptTemplates:
    """
    Centralized prompt templates for the AI system.
    """

    QUESTION_GENERATION_SYSTEM = """You are an AI teacher assistant. Use the following reference material and create a single multiple-choice question (exactly 4 options) at difficulty level {difficulty}.

Return a JSON object with fields:
- question_text: str (1-2 sentences)
- options: list[str] (exactly 4 option strings)
- correct_option_index: int (0-3, indicating the correct answer)
- explanation: str (1-3 sentences explaining why the answer is correct)
- model_confidence: float (0.0-1.0, your confidence in the question quality)

IMPORTANT:
- Keep the question strictly answerable from the provided material
- Options should be plausible distractors
- Difficulty levels: LOW (basic recall), MEDIUM (understanding/application), HIGH (analysis/synthesis)
- If material doesn't contain enough info, return {{"error": "INSUFFICIENT_MATERIAL"}}
"""

    QUESTION_GENERATION_USER = """CONTEXT:
{context}

DIFFICULTY: {difficulty}

PREVIOUS QUESTIONS (avoid repetition):
{history}

Generate one unique MCQ now:"""

    ANSWER_EVALUATION_SYSTEM = """You are evaluating a student's answer to a multiple-choice question.

Analyze if the selected answer is correct and provide:
- is_correct: bool
- explanation: str (brief explanation of why answer is correct/incorrect)
- confidence: float (0.0-1.0)

Return as JSON."""

    ANSWER_EVALUATION_USER = """QUESTION: {question_text}

OPTIONS:
{options}

CORRECT ANSWER: Option {correct_index} - {correct_option}

STUDENT SELECTED: Option {selected_index} - {selected_option}

Evaluate the answer:"""

    @staticmethod
    def get_question_generation_prompt(
        difficulty: str,
        context: str,
        history: list
    ) -> Dict[str, str]:
        """
        Get question generation prompt.
        """
        history_text = ""
        if history:
            recent = history[-3:]  # Last 3 questions
            history_text = "\n".join([
                f"- {item.get('question', '')}" for item in recent
            ])

        return {
            "system": PromptTemplates.QUESTION_GENERATION_SYSTEM.format(
                difficulty=difficulty
            ),
            "user": PromptTemplates.QUESTION_GENERATION_USER.format(
                context=context,
                difficulty=difficulty,
                history=history_text or "None"
            )
        }

    @staticmethod
    def get_answer_evaluation_prompt(
        question_text: str,
        options: list,
        correct_index: int,
        selected_index: int
    ) -> Dict[str, str]:
        """
        Get answer evaluation prompt.
        """
        options_text = "\n".join([
            f"{i}. {opt}" for i, opt in enumerate(options)
        ])

        return {
            "system": PromptTemplates.ANSWER_EVALUATION_SYSTEM,
            "user": PromptTemplates.ANSWER_EVALUATION_USER.format(
                question_text=question_text,
                options=options_text,
                correct_index=correct_index,
                correct_option=options[correct_index],
                selected_index=selected_index,
                selected_option=options[selected_index]
            )
        }
