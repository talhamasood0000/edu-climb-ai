# Testing Documentation

## Overview

The test suite contains **71 comprehensive tests** covering all aspects of the adaptive MCQ exam backend system.

## Test Structure

```
tests/
├── __init__.py
├── test_auth.py           # Authentication & JWT (8 tests)
├── test_topics.py         # Topic management (5 tests)
├── test_exams.py          # Exam & attempts (7 tests)
├── test_documents.py      # Document ingestion (12 tests)
├── test_ai_services.py    # AI services & vector store (20 tests)
├── test_permissions.py    # Role-based access control (12 tests)
└── test_workflow.py       # End-to-end workflows (7 tests)
```

## Test Coverage by Category

### 1. Authentication Tests (`test_auth.py`) - 8 tests

**User Registration:**
- ✅ Register student account
- ✅ Register teacher account
- ✅ Password mismatch validation

**JWT Authentication:**
- ✅ Obtain JWT access/refresh tokens
- ✅ Refresh expired access token
- ✅ Token authentication workflow

### 2. Topic Management Tests (`test_topics.py`) - 5 tests

**Topic CRUD:**
- ✅ Create topic as teacher
- ✅ Prevent students from creating topics
- ✅ List topics (filtered by role)
- ✅ Get topic details
- ✅ Teachers see only own topics
- ✅ Students see only processed topics

### 3. Exam & Attempt Tests (`test_exams.py`) - 7 tests

**Exam Management:**
- ✅ Create exam as teacher
- ✅ Prevent students from creating exams
- ✅ List all exams

**Exam Attempts:**
- ✅ Start exam attempt (student)
- ✅ List own attempts only
- ✅ Finish exam attempt
- ✅ Verify status transitions (IN_PROGRESS → FINISHED)

### 4. Document Ingestion Tests (`test_documents.py`) - 12 tests

**Document Model:**
- ✅ Create document with text
- ✅ Create document with file
- ✅ Document status tracking

**Document API:**
- ✅ Upload document as teacher
- ✅ Prevent student uploads
- ✅ List documents by topic
- ✅ Get document processing status

**Text Processing:**
- ✅ Text chunking algorithm
- ✅ Chunk overlap validation

**Celery Tasks:**
- ✅ Process document with text content
- ✅ Create document chunks with embeddings
- ✅ Error handling and failure states
- ✅ Check topic processed status

### 5. AI Services Tests (`test_ai_services.py`) - 20 tests

**Vector Store:**
- ✅ Generate embeddings (384-dimensional)
- ✅ Search similar chunks by cosine similarity
- ✅ Format chunks as LLM context

**Question Generation:**
- ✅ Generate valid MCQ structure
- ✅ Parse JSON responses from LLM
- ✅ Handle markdown-wrapped JSON
- ✅ Error handling for insufficient material
- ✅ Validate question data structure

**Answer Evaluation:**
- ✅ Evaluate correct answers
- ✅ Evaluate incorrect answers
- ✅ Generate explanations

**Adaptive Difficulty:**
- ✅ Increase difficulty (LOW → MEDIUM → HIGH)
- ✅ Decrease difficulty on incorrect answers
- ✅ Maintain difficulty with low confidence
- ✅ Respect min/max difficulty bounds

**Integration Tests:**
- ✅ Generate question creates QuestionInstance
- ✅ Evaluate answer creates AnswerAttempt
- ✅ Update exam attempt score
- ✅ Adjust difficulty based on performance
- ✅ Add answers to attempt history

### 6. Permission Tests (`test_permissions.py`) - 12 tests

**Teacher Permissions:**
- ✅ Create topics
- ✅ Upload documents
- ✅ Create exams
- ✅ View all exam attempts

**Student Permissions:**
- ✅ Cannot create topics
- ✅ Cannot upload documents
- ✅ Cannot create exams
- ✅ Can view processed topics
- ✅ Can start exam attempts
- ✅ Can only view own attempts

**Unauthenticated Access:**
- ✅ Blocked from topics
- ✅ Blocked from exams
- ✅ Blocked from attempts
- ✅ Can register (public endpoint)
- ✅ Can get JWT token (public endpoint)

### 7. End-to-End Workflow Tests (`test_workflow.py`) - 7 tests

**Complete Student Exam Flow:**
- ✅ Start exam attempt
- ✅ Generate and answer 3 questions
- ✅ Adaptive difficulty adjustment (MEDIUM → HIGH → MEDIUM)
- ✅ Score tracking (2/3 correct)
- ✅ Finish exam
- ✅ View final results with history

**Complete Teacher Workflow:**
- ✅ Create topic
- ✅ Upload document
- ✅ Check ingestion status
- ✅ Create exam
- ✅ List exams by topic

**Multi-User Scenarios:**
- ✅ Multiple students take same exam independently
- ✅ Student takes multiple attempts of same exam

**Edge Cases:**
- ✅ Cannot start exam on unprocessed topic
- ✅ Cannot answer question twice
- ✅ Cannot get questions from finished exam
- ✅ Cannot answer other student's questions

## Test Technologies & Patterns

### Testing Stack
- **pytest**: Test runner
- **pytest-django**: Django integration
- **factory-boy**: Test data factories (via conftest)
- **unittest.mock**: Mocking external dependencies

### Mocking Strategy
Tests mock external dependencies to ensure:
- **Fast execution** (no real LLM API calls)
- **Deterministic results** (no network variance)
- **Cost efficiency** (no API billing)

Mocked components:
- `ChatGroq` (Groq LLM API)
- `SentenceTransformer` (embedding model)
- `VectorStoreManager` (in some integration tests)
- `DocumentProcessor` (file extraction)

### Test Fixtures (conftest.py)

```python
@pytest.fixture
def api_client()                    # REST API client
def teacher_user(db)                # Teacher user account
def student_user(db)                # Student user account
def authenticated_teacher_client    # Authenticated teacher client
def authenticated_student_client    # Authenticated student client
def topic(teacher_user)             # Sample topic
def exam(topic, teacher_user)       # Sample exam
```

## Running Tests

### Run All Tests
```bash
make test
# Or with Docker:
docker-compose exec web pytest
```

### Run Specific Test File
```bash
pytest tests/test_auth.py
pytest tests/test_ai_services.py -v
```

### Run Specific Test
```bash
pytest tests/test_auth.py::TestUserRegistration::test_register_student
```

### Run with Coverage
```bash
make test-cov
# Or:
pytest --cov=. --cov-report=html --cov-report=term
```

### Run Tests by Category
```bash
# Authentication tests only
pytest tests/test_auth.py

# Permissions tests only
pytest tests/test_permissions.py

# End-to-end workflows only
pytest tests/test_workflow.py

# AI and vector store tests
pytest tests/test_ai_services.py
```

### Run Tests by Marker
```bash
# Integration tests only
pytest -m integration

# Skip slow tests
pytest -m "not slow"
```

## Test Database

Tests use Django's test database which:
- Creates a fresh database for each test run
- Rolls back transactions after each test
- Uses `pytest-django` for efficient test isolation

Configuration in `pytest.ini`:
```ini
[pytest]
DJANGO_SETTINGS_MODULE = config.settings
addopts = --reuse-db --nomigrations -v
```

## Expected Test Output

When all tests pass, you should see:
```
tests/test_auth.py::TestUserRegistration::test_register_student PASSED
tests/test_auth.py::TestUserRegistration::test_register_teacher PASSED
tests/test_auth.py::TestJWTAuthentication::test_obtain_token PASSED
...
tests/test_workflow.py::TestEdgeCases::test_cannot_answer_question_from_other_student PASSED

================================ 71 passed in X.XXs ================================
```

## Coverage Goals

Target coverage areas:
- ✅ **Models**: 100% (all fields, methods, properties)
- ✅ **Views/APIs**: 95%+ (all endpoints, error cases)
- ✅ **Services**: 90%+ (core business logic)
- ✅ **Tasks**: 85%+ (Celery task execution)
- ✅ **Permissions**: 100% (all access control paths)

## Continuous Integration

For CI/CD pipelines, use:

```yaml
# .github/workflows/test.yml example
- name: Run Tests
  run: |
    docker-compose up -d db redis
    docker-compose run web pytest --cov
```

## Test Data Philosophy

**Principle**: Tests should be **self-contained** and **isolated**.

- Each test creates its own data
- No shared state between tests
- Fixtures provide common setup
- Database rolled back after each test
- Mocks prevent external dependencies

## Troubleshooting Tests

### Import Errors
```bash
# Ensure Django settings are properly configured
export DJANGO_SETTINGS_MODULE=config.settings
```

### Database Errors
```bash
# Recreate test database
pytest --create-db
```

### Slow Tests
```bash
# Use --reuse-db to avoid recreating database
pytest --reuse-db
```

### Debugging Failed Tests
```bash
# Run with verbose output
pytest -vv

# Show print statements
pytest -s

# Stop on first failure
pytest -x

# Drop into debugger on failure
pytest --pdb
```

## Adding New Tests

When adding features, ensure you add tests for:

1. **Model changes**: Test all fields, validators, methods
2. **API endpoints**: Test success cases and error cases
3. **Permissions**: Test role-based access
4. **Business logic**: Test edge cases and error handling
5. **Integration**: Test feature end-to-end

Example test template:

```python
@pytest.mark.django_db
class TestNewFeature:
    """Tests for new feature."""

    def test_success_case(self, authenticated_client):
        """Test the happy path."""
        response = authenticated_client.post('/api/endpoint/', data)
        assert response.status_code == 201

    def test_permission_denied(self, unauthenticated_client):
        """Test unauthorized access."""
        response = unauthenticated_client.post('/api/endpoint/', data)
        assert response.status_code == 401

    def test_validation_error(self, authenticated_client):
        """Test invalid input."""
        response = authenticated_client.post('/api/endpoint/', {})
        assert response.status_code == 400
```

## Test Metrics

Current status:
- **Total tests**: 71
- **Test files**: 7
- **Fixtures**: 7
- **Mocked components**: 4
- **Coverage areas**: 8 (auth, topics, exams, documents, AI, vector, permissions, workflows)

## Best Practices

1. ✅ **Use descriptive test names**: `test_student_cannot_create_topic`
2. ✅ **One assertion per test** (when possible)
3. ✅ **Test edge cases**: empty inputs, wrong types, boundary values
4. ✅ **Mock external dependencies**: APIs, file I/O, network calls
5. ✅ **Use fixtures**: Avoid repetitive setup code
6. ✅ **Test error paths**: Not just success cases
7. ✅ **Keep tests fast**: Mock slow operations
8. ✅ **Make tests independent**: No shared state

---

**Last Updated**: 2024-11-16
**Test Suite Version**: 1.0.0
