"""
Core models for the adaptive MCQ exam system.
"""
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils.text import slugify
from django.conf import settings


class User(AbstractUser):
    """
    Custom user model with role distinction.
    """
    is_teacher = models.BooleanField(default=False)

    class Meta:
        db_table = 'users'
        indexes = [
            models.Index(fields=['email']),
            models.Index(fields=['is_teacher']),
        ]

    def __str__(self):
        return f"{self.username} ({'Teacher' if self.is_teacher else 'Student'})"

    @property
    def role(self):
        return 'teacher' if self.is_teacher else 'student'


class Topic(models.Model):
    """
    A topic that contains documents and can have exams.
    """
    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True, blank=True)
    description = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='topics'
    )
    processed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'topics'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['slug']),
            models.Index(fields=['created_by']),
            models.Index(fields=['processed']),
        ]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
            # Ensure unique slug
            original_slug = self.slug
            counter = 1
            while Topic.objects.filter(slug=self.slug).exists():
                self.slug = f"{original_slug}-{counter}"
                counter += 1
        super().save(*args, **kwargs)


class Exam(models.Model):
    """
    An exam configuration for a specific topic.
    """
    topic = models.ForeignKey(
        Topic,
        on_delete=models.CASCADE,
        related_name='exams'
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_exams'
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    settings = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'exams'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['topic']),
            models.Index(fields=['created_by']),
        ]

    def __str__(self):
        return f"{self.title} - {self.topic.title}"


class ExamAttempt(models.Model):
    """
    A student's attempt at an exam.
    """
    STATUS_CHOICES = [
        ('IN_PROGRESS', 'In Progress'),
        ('FINISHED', 'Finished'),
    ]

    DIFFICULTY_CHOICES = [
        ('LOW', 'Low'),
        ('MEDIUM', 'Medium'),
        ('HIGH', 'High'),
    ]

    exam = models.ForeignKey(
        Exam,
        on_delete=models.CASCADE,
        related_name='attempts'
    )
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='exam_attempts'
    )
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='IN_PROGRESS'
    )
    current_difficulty = models.CharField(
        max_length=10,
        choices=DIFFICULTY_CHOICES,
        default='MEDIUM'
    )
    score = models.FloatField(default=0.0)
    history = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'exam_attempts'
        ordering = ['-started_at']
        indexes = [
            models.Index(fields=['exam']),
            models.Index(fields=['student']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return f"{self.student.username} - {self.exam.title} ({self.status})"


class QuestionInstance(models.Model):
    """
    A generated question instance for an exam attempt.
    """
    DIFFICULTY_CHOICES = [
        ('LOW', 'Low'),
        ('MEDIUM', 'Medium'),
        ('HIGH', 'High'),
    ]

    exam_attempt = models.ForeignKey(
        ExamAttempt,
        on_delete=models.CASCADE,
        related_name='questions'
    )
    question_text = models.TextField()
    options = models.JSONField()  # List of 4 option strings
    correct_option_index = models.IntegerField()  # 0-3
    difficulty = models.CharField(
        max_length=10,
        choices=DIFFICULTY_CHOICES,
        default='MEDIUM'
    )
    model_confidence = models.FloatField(default=0.0)
    ai_generated = models.BooleanField(default=True)
    explanation = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'question_instances'
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['exam_attempt']),
            models.Index(fields=['difficulty']),
        ]

    def __str__(self):
        return f"Q{self.id} - {self.question_text[:50]}..."


class AnswerAttempt(models.Model):
    """
    A student's answer to a question.
    """
    question_instance = models.ForeignKey(
        QuestionInstance,
        on_delete=models.CASCADE,
        related_name='answers'
    )
    selected_option_index = models.IntegerField()
    is_correct = models.BooleanField()
    score_awarded = models.FloatField(default=0.0)
    answered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'answer_attempts'
        ordering = ['answered_at']
        indexes = [
            models.Index(fields=['question_instance']),
            models.Index(fields=['is_correct']),
        ]

    def __str__(self):
        return f"Answer to Q{self.question_instance.id} - {'Correct' if self.is_correct else 'Incorrect'}"
