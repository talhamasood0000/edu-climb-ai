"""
Serializers for core models.
"""
from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from .models import User, Topic, Exam, ExamAttempt, QuestionInstance, AnswerAttempt


class UserRegistrationSerializer(serializers.ModelSerializer):
    """
    Serializer for user registration.
    """
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True, required=True)
    is_teacher = serializers.BooleanField(default=False)

    class Meta:
        model = User
        fields = ('username', 'email', 'password', 'password2', 'is_teacher')

    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError({"password": "Password fields didn't match."})
        return attrs

    def create(self, validated_data):
        validated_data.pop('password2')
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password'],
            is_teacher=validated_data.get('is_teacher', False)
        )
        return user


class UserSerializer(serializers.ModelSerializer):
    """
    Serializer for user details.
    """
    role = serializers.ReadOnlyField()

    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'is_teacher', 'role', 'date_joined')
        read_only_fields = ('id', 'date_joined')


class TopicSerializer(serializers.ModelSerializer):
    """
    Serializer for Topic model.
    """
    created_by = UserSerializer(read_only=True)
    document_count = serializers.SerializerMethodField()
    exam_count = serializers.SerializerMethodField()

    class Meta:
        model = Topic
        fields = (
            'id', 'title', 'slug', 'description', 'created_by',
            'processed', 'created_at', 'updated_at',
            'document_count', 'exam_count'
        )
        read_only_fields = ('id', 'slug', 'processed', 'created_at', 'updated_at')

    def get_document_count(self, obj):
        return obj.documents.count()

    def get_exam_count(self, obj):
        return obj.exams.count()


class ExamSerializer(serializers.ModelSerializer):
    """
    Serializer for Exam model.
    """
    created_by = UserSerializer(read_only=True)
    topic_title = serializers.CharField(source='topic.title', read_only=True)
    attempt_count = serializers.SerializerMethodField()

    class Meta:
        model = Exam
        fields = (
            'id', 'topic', 'topic_title', 'created_by', 'title',
            'description', 'settings', 'created_at', 'updated_at',
            'attempt_count'
        )
        read_only_fields = ('id', 'created_at', 'updated_at')

    def get_attempt_count(self, obj):
        return obj.attempts.count()


class QuestionInstanceSerializer(serializers.ModelSerializer):
    """
    Serializer for QuestionInstance model.
    """
    class Meta:
        model = QuestionInstance
        fields = (
            'id', 'question_text', 'options', 'difficulty',
            'model_confidence', 'created_at'
        )
        read_only_fields = ('id', 'created_at')


class QuestionInstanceDetailSerializer(serializers.ModelSerializer):
    """
    Detailed serializer for QuestionInstance (includes correct answer).
    """
    class Meta:
        model = QuestionInstance
        fields = (
            'id', 'question_text', 'options', 'correct_option_index',
            'difficulty', 'model_confidence', 'explanation', 'created_at'
        )
        read_only_fields = ('id', 'created_at')


class AnswerAttemptSerializer(serializers.ModelSerializer):
    """
    Serializer for AnswerAttempt model.
    """
    question = QuestionInstanceDetailSerializer(source='question_instance', read_only=True)

    class Meta:
        model = AnswerAttempt
        fields = (
            'id', 'question', 'selected_option_index',
            'is_correct', 'score_awarded', 'answered_at'
        )
        read_only_fields = ('id', 'is_correct', 'score_awarded', 'answered_at')


class ExamAttemptSerializer(serializers.ModelSerializer):
    """
    Serializer for ExamAttempt model.
    """
    student = UserSerializer(read_only=True)
    exam_title = serializers.CharField(source='exam.title', read_only=True)
    question_count = serializers.SerializerMethodField()

    class Meta:
        model = ExamAttempt
        fields = (
            'id', 'exam', 'exam_title', 'student', 'started_at',
            'finished_at', 'status', 'current_difficulty', 'score',
            'history', 'question_count'
        )
        read_only_fields = (
            'id', 'student', 'started_at', 'finished_at',
            'status', 'current_difficulty', 'score', 'history'
        )

    def get_question_count(self, obj):
        return obj.questions.count()


class ExamAttemptDetailSerializer(serializers.ModelSerializer):
    """
    Detailed serializer for ExamAttempt with all questions and answers.
    """
    student = UserSerializer(read_only=True)
    exam = ExamSerializer(read_only=True)
    questions = QuestionInstanceDetailSerializer(many=True, read_only=True)

    class Meta:
        model = ExamAttempt
        fields = (
            'id', 'exam', 'student', 'started_at', 'finished_at',
            'status', 'current_difficulty', 'score', 'history', 'questions'
        )
        read_only_fields = fields
