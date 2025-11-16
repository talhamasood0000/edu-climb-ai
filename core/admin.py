"""
Admin configuration for core models.
"""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, Topic, Exam, ExamAttempt, QuestionInstance, AnswerAttempt


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'is_teacher', 'is_staff', 'date_joined')
    list_filter = ('is_teacher', 'is_staff', 'is_superuser')
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Role', {'fields': ('is_teacher',)}),
    )


@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    list_display = ('title', 'slug', 'created_by', 'processed', 'created_at')
    list_filter = ('processed', 'created_at')
    search_fields = ('title', 'description')
    readonly_fields = ('slug', 'created_at', 'updated_at')


@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ('title', 'topic', 'created_by', 'created_at')
    list_filter = ('created_at', 'topic')
    search_fields = ('title', 'description')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(ExamAttempt)
class ExamAttemptAdmin(admin.ModelAdmin):
    list_display = ('id', 'exam', 'student', 'status', 'score', 'started_at')
    list_filter = ('status', 'current_difficulty', 'started_at')
    search_fields = ('student__username', 'exam__title')
    readonly_fields = ('started_at', 'finished_at', 'created_at', 'updated_at')


@admin.register(QuestionInstance)
class QuestionInstanceAdmin(admin.ModelAdmin):
    list_display = ('id', 'exam_attempt', 'difficulty', 'model_confidence', 'created_at')
    list_filter = ('difficulty', 'ai_generated', 'created_at')
    search_fields = ('question_text',)
    readonly_fields = ('created_at',)


@admin.register(AnswerAttempt)
class AnswerAttemptAdmin(admin.ModelAdmin):
    list_display = ('id', 'question_instance', 'is_correct', 'score_awarded', 'answered_at')
    list_filter = ('is_correct', 'answered_at')
    readonly_fields = ('answered_at',)
