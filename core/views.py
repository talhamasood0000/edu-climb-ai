"""
Views for core API endpoints.
"""
from rest_framework import viewsets, status, generics, serializers
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.views import TokenObtainPairView
from django.utils import timezone
from django.db.models import Count, Avg

from .models import User, Topic, Exam, ExamAttempt, QuestionInstance, AnswerAttempt
from .serializers import (
    UserRegistrationSerializer, UserSerializer, TopicSerializer,
    ExamSerializer, ExamAttemptSerializer, ExamAttemptDetailSerializer,
    QuestionInstanceSerializer, AnswerAttemptSerializer
)
from .permissions import IsTeacher, IsStudent, IsTeacherOrReadOnly, IsOwnerOrTeacher


class UserRegistrationView(generics.CreateAPIView):
    """
    API endpoint for user registration.
    """
    queryset = User.objects.all()
    permission_classes = [AllowAny]
    serializer_class = UserRegistrationSerializer


class TopicViewSet(viewsets.ModelViewSet):
    """
    API endpoint for managing topics.
    """
    queryset = Topic.objects.all()
    serializer_class = TopicSerializer
    permission_classes = [IsAuthenticated, IsTeacherOrReadOnly]
    lookup_field = 'slug'

    def get_queryset(self):
        queryset = super().get_queryset()
        # Teachers see their own topics, students see all processed topics
        if self.request.user.is_teacher:
            return queryset.filter(created_by=self.request.user)
        return queryset.filter(processed=True)

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=True, methods=['get'])
    def ingest_status(self, request, slug=None):
        """
        Get ingestion status for a topic.
        """
        topic = self.get_object()
        from ingest.models import Document

        documents = Document.objects.filter(topic=topic)
        status_counts = documents.values('status').annotate(count=Count('id'))

        return Response({
            'topic': topic.title,
            'processed': topic.processed,
            'total_documents': documents.count(),
            'status_breakdown': {item['status']: item['count'] for item in status_counts}
        })

    @action(detail=True, methods=['post'], permission_classes=[IsTeacher])
    def reindex(self, request, slug=None):
        """
        Trigger reindexing of all documents in a topic.
        """
        topic = self.get_object()
        from ingest.tasks import reindex_topic

        task = reindex_topic.delay(topic.id)
        return Response({
            'message': 'Reindexing started',
            'task_id': task.id
        })


class ExamViewSet(viewsets.ModelViewSet):
    """
    API endpoint for managing exams.
    """
    queryset = Exam.objects.all()
    serializer_class = ExamSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = super().get_queryset()
        topic_id = self.request.query_params.get('topic', None)
        if topic_id:
            queryset = queryset.filter(topic_id=topic_id)
        return queryset

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAuthenticated(), IsTeacher()]
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class ExamAttemptViewSet(viewsets.ModelViewSet):
    """
    API endpoint for managing exam attempts.
    """
    queryset = ExamAttempt.objects.all()
    serializer_class = ExamAttemptSerializer
    permission_classes = [IsAuthenticated, IsStudent]

    def get_queryset(self):
        queryset = super().get_queryset()
        # Students see only their own attempts
        if not self.request.user.is_teacher:
            queryset = queryset.filter(student=self.request.user)
        # Filter by student ID if provided (for teachers)
        student_id = self.request.query_params.get('student', None)
        if student_id and self.request.user.is_teacher:
            queryset = queryset.filter(student_id=student_id)
        return queryset

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return ExamAttemptDetailSerializer
        return ExamAttemptSerializer

    def perform_create(self, serializer):
        """
        Create a new exam attempt.
        """
        exam = serializer.validated_data['exam']

        # Verify the topic is processed
        if not exam.topic.processed:
            raise serializers.ValidationError({
                'exam': 'Cannot start exam on unprocessed topic.'
            })

        serializer.save(
            student=self.request.user,
            status='IN_PROGRESS',
            current_difficulty='MEDIUM'
        )

    @action(detail=True, methods=['post'])
    def next_question(self, request, pk=None):
        """
        Generate and return the next question for the exam attempt.
        """
        attempt = self.get_object()

        if attempt.status == 'FINISHED':
            return Response(
                {'error': 'Exam attempt is already finished.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Import here to avoid circular imports
        from ai.services import generate_question

        try:
            question = generate_question(attempt)
            serializer = QuestionInstanceSerializer(question)
            return Response(serializer.data)
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=True, methods=['get'])
    def results(self, request, pk=None):
        """
        Get final results for an exam attempt.
        """
        attempt = self.get_object()
        serializer = ExamAttemptDetailSerializer(attempt)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def finish(self, request, pk=None):
        """
        Mark exam attempt as finished.
        """
        attempt = self.get_object()

        if attempt.status == 'FINISHED':
            return Response(
                {'error': 'Exam attempt is already finished.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        attempt.status = 'FINISHED'
        attempt.finished_at = timezone.now()
        attempt.save()

        serializer = ExamAttemptDetailSerializer(attempt)
        return Response(serializer.data)


class QuestionInstanceViewSet(viewsets.ReadOnlyModelViewSet):
    """
    API endpoint for viewing questions.
    """
    queryset = QuestionInstance.objects.all()
    serializer_class = QuestionInstanceSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = super().get_queryset()
        # Students can only see questions from their own attempts
        if not self.request.user.is_teacher:
            queryset = queryset.filter(exam_attempt__student=self.request.user)
        return queryset

    @action(detail=True, methods=['post'])
    def answer(self, request, pk=None):
        """
        Submit an answer to a question.
        """
        question = self.get_object()
        selected_option = request.data.get('selected_option_index')

        if selected_option is None:
            return Response(
                {'error': 'selected_option_index is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Verify student owns this question's attempt
        if question.exam_attempt.student != request.user:
            return Response(
                {'error': 'You do not have permission to answer this question.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Check if already answered
        if question.answers.exists():
            return Response(
                {'error': 'Question already answered.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Import here to avoid circular imports
        from ai.services import evaluate_answer

        try:
            answer_attempt = evaluate_answer(question, selected_option)
            serializer = AnswerAttemptSerializer(answer_attempt)
            return Response(serializer.data)
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=True, methods=['get'])
    def explain(self, request, pk=None):
        """
        Get explanation for the correct answer.
        """
        question = self.get_object()
        return Response({
            'question_id': question.id,
            'explanation': question.explanation,
            'correct_option_index': question.correct_option_index,
            'correct_option': question.options[question.correct_option_index]
        })
