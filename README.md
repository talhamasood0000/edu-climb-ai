# Adaptive MCQ Exam Backend

[![CI/CD Pipeline](https://github.com/talhamasood0000/edu-climb-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/talhamasood0000/edu-climb-ai/actions/workflows/ci.yml)
[![Python Version](https://img.shields.io/badge/python-3.11-blue.svg)](https://www.python.org/downloads/)
[![Django Version](https://img.shields.io/badge/django-5.0-green.svg)](https://www.djangoproject.com/)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

An AI-driven adaptive multiple-choice question (MCQ) examination system. Teachers upload topic documents, which are processed into embeddings. Students take exams where AI generates questions of increasing complexity based on their performance.

## Features

- **Role-based Authentication**: JWT-based auth with teacher and student roles
- **Document Ingestion**: Upload PDFs, DOCX, or text files; automatic text extraction and chunking
- **Vector Search**: pgvector-based semantic search for relevant content
- **AI Question Generation**: LangChain + Groq Cloud LLM for dynamic MCQ generation
- **Adaptive Difficulty**: Questions adjust difficulty based on student performance
- **Background Processing**: Celery + Redis for async document processing
- **RESTful API**: Comprehensive DRF-based API with Swagger documentation

## Tech Stack

- **Backend**: Python 3.11, Django 5.0, Django REST Framework
- **Database**: PostgreSQL 15 with pgvector extension
- **AI/ML**: LangChain, Langraph, Groq Cloud, Sentence Transformers
- **Task Queue**: Celery + Redis
- **Deployment**: Docker, docker-compose
- **Testing**: pytest, pytest-django

## Project Structure

```
edu-climb-ai/
├── config/              # Django project settings
│   ├── settings.py
│   ├── urls.py
│   ├── celery.py
│   └── wsgi.py
├── core/                # Core models (User, Topic, Exam, etc.)
│   ├── models.py
│   ├── views.py
│   ├── serializers.py
│   ├── permissions.py
│   └── urls/
├── ingest/              # Document ingestion & processing
│   ├── models.py        # Document model
│   ├── processors.py    # Text extraction
│   └── tasks.py         # Celery tasks
├── ai/                  # AI & vector operations
│   ├── models.py        # DocumentChunk model
│   ├── vector_store.py  # Vector search
│   ├── prompts.py       # LLM prompts
│   └── services.py      # Question generation
├── tests/               # Test suite
├── docker/              # Docker configurations
├── Dockerfile
├── docker-compose.yml
├── Makefile
└── requirements.txt
```

## Quick Start

### Prerequisites

- Docker and docker-compose installed
- Groq API key ([Get one here](https://console.groq.com))

### Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd edu-climb-ai
   ```

2. **Create environment file**
   ```bash
   cp .env.example .env
   ```

3. **Update `.env` with your settings**
   ```env
   GROQ_API_KEY=your-groq-api-key-here
   DJANGO_SECRET_KEY=your-secret-key
   POSTGRES_PASSWORD=secure-password
   ```

4. **Build and start services**
   ```bash
   make build
   make up
   ```

5. **Run migrations**
   ```bash
   make migrate
   ```

6. **Create a superuser (optional)**
   ```bash
   make createsuperuser
   ```

7. **Access the application**
   - API: http://localhost:8000
   - Admin: http://localhost:8000/admin
   - API Docs: http://localhost:8000/api/docs/
   - Flower (Celery monitoring): http://localhost:5555 (run `make flower` first)

## API Documentation

### Authentication

#### Register User
```bash
curl -X POST http://localhost:8000/api/auth/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "username": "teacher1",
    "email": "teacher@example.com",
    "password": "securepass123",
    "password2": "securepass123",
    "is_teacher": true
  }'
```

#### Get JWT Token
```bash
curl -X POST http://localhost:8000/api/auth/token/ \
  -H "Content-Type: application/json" \
  -d '{
    "username": "teacher1",
    "password": "securepass123"
  }'
```

Response:
```json
{
  "access": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc..."
}
```

#### Refresh Token
```bash
curl -X POST http://localhost:8000/api/auth/token/refresh/ \
  -H "Content-Type: application/json" \
  -d '{"refresh": "your-refresh-token"}'
```

### Topics (Teacher Only)

#### Create Topic
```bash
curl -X POST http://localhost:8000/api/topics/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Python Programming",
    "description": "Introduction to Python"
  }'
```

#### List Topics
```bash
curl -X GET http://localhost:8000/api/topics/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

#### Get Topic Details
```bash
curl -X GET http://localhost:8000/api/topics/python-programming/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

#### Check Ingestion Status
```bash
curl -X GET http://localhost:8000/api/topics/python-programming/ingest_status/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

### Documents (Teacher Only)

#### Upload Document with File
```bash
curl -X POST http://localhost:8000/api/documents/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -F "topic=1" \
  -F "title=Python Basics" \
  -F "file=@/path/to/document.pdf"
```

#### Upload Document with Text
```bash
curl -X POST http://localhost:8000/api/documents/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "topic": 1,
    "title": "Python Variables",
    "text": "Variables in Python are containers for storing data values..."
  }'
```

#### Get Document Status
```bash
curl -X GET http://localhost:8000/api/documents/1/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

### Exams

#### Create Exam (Teacher)
```bash
curl -X POST http://localhost:8000/api/exams/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "topic": 1,
    "title": "Python Basics Quiz",
    "description": "Test your Python knowledge",
    "settings": {"max_questions": 10}
  }'
```

#### List Exams
```bash
curl -X GET http://localhost:8000/api/exams/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

#### Filter Exams by Topic
```bash
curl -X GET "http://localhost:8000/api/exams/?topic=1" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

### Exam Attempts (Student)

#### Start Exam Attempt
```bash
curl -X POST http://localhost:8000/api/attempts/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"exam": 1}'
```

Response:
```json
{
  "id": 1,
  "exam": 1,
  "exam_title": "Python Basics Quiz",
  "student": {...},
  "status": "IN_PROGRESS",
  "current_difficulty": "MEDIUM",
  "score": 0.0,
  "started_at": "2024-01-15T10:00:00Z"
}
```

#### Get Next Question
```bash
curl -X POST http://localhost:8000/api/attempts/1/next_question/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

Response:
```json
{
  "id": 1,
  "question_text": "What is the output of print(type([]))?",
  "options": [
    "<class 'list'>",
    "<class 'dict'>",
    "<class 'tuple'>",
    "<class 'set'>"
  ],
  "difficulty": "MEDIUM",
  "model_confidence": 0.85,
  "created_at": "2024-01-15T10:01:00Z"
}
```

#### Submit Answer
```bash
curl -X POST http://localhost:8000/api/questions/1/answer/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"selected_option_index": 0}'
```

Response:
```json
{
  "id": 1,
  "question": {...},
  "selected_option_index": 0,
  "is_correct": true,
  "score_awarded": 1.0,
  "answered_at": "2024-01-15T10:02:00Z"
}
```

#### Get Explanation
```bash
curl -X GET http://localhost:8000/api/questions/1/explain/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

#### Finish Exam
```bash
curl -X POST http://localhost:8000/api/attempts/1/finish/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

#### Get Results
```bash
curl -X GET http://localhost:8000/api/attempts/1/results/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

## Makefile Commands

```bash
make help              # Show all available commands
make build             # Build Docker containers
make up                # Start all services
make down              # Stop all services
make logs              # View all logs
make logs-web          # View web service logs
make logs-worker       # View worker logs
make migrate           # Run database migrations
make makemigrations    # Create new migrations
make shell             # Open Django shell
make dbshell           # Open PostgreSQL shell
make test              # Run tests
make test-cov          # Run tests with coverage
make clean             # Clean up containers and volumes
make flower            # Start Celery Flower monitoring
make reindex-topic TOPIC_ID=1  # Reindex a topic
```

## Architecture

### Document Ingestion Flow

1. Teacher uploads document via API
2. Document saved with `PENDING` status
3. Celery task `process_document` triggered:
   - Extract text from file (PDF/DOCX/TXT)
   - Chunk text into ~500 token segments
   - Generate embeddings using Sentence Transformers
   - Store chunks with embeddings in pgvector
4. Document status updated to `DONE`
5. Topic marked as `processed` when all documents complete

### Adaptive Exam Flow

1. Student starts exam attempt
2. System creates `ExamAttempt` with `MEDIUM` difficulty
3. For each question:
   - Retrieve relevant chunks from vector store
   - Generate MCQ using Groq LLM with context
   - Return question to student (without correct answer)
4. Student submits answer:
   - Evaluate correctness
   - Award score
   - Adjust difficulty:
     - Correct + high confidence → increase difficulty
     - Incorrect → decrease difficulty
     - Correct + low confidence → maintain difficulty
5. Continue until exam finished
6. Final results available with complete history

### Adaptive Difficulty Rules

- **LOW → MEDIUM**: Student answers correctly with high model confidence (>0.7)
- **MEDIUM → HIGH**: Student answers correctly with high confidence
- **Decrease**: Student answers incorrectly
- **Maintain**: Student answers correctly but with low confidence

## Testing

Run the test suite:

```bash
make test
```

Run with coverage:

```bash
make test-cov
```

Test specific module:

```bash
docker-compose exec web pytest tests/test_auth.py
```

## Development

### Adding a New Model

1. Add model to appropriate app (`core/models.py`, `ingest/models.py`, or `ai/models.py`)
2. Create migration:
   ```bash
   make makemigrations
   ```
3. Apply migration:
   ```bash
   make migrate
   ```

### Adding a New API Endpoint

1. Create view in `views.py`
2. Add serializer in `serializers.py`
3. Register URL in `urls.py`
4. Add tests in `tests/`

### Customizing Question Generation

Edit prompt templates in `ai/prompts.py`:

```python
QUESTION_GENERATION_SYSTEM = """Your custom system prompt..."""
```

### Modifying Adaptive Logic

Edit `ai/services.py` → `AdaptiveDifficultyService.get_next_difficulty()`

## Troubleshooting

### Migrations not applying
```bash
make down
make up
make migrate
```

### Celery worker not processing tasks
```bash
make logs-worker
```

Check Redis connection:
```bash
docker-compose exec redis redis-cli ping
```

### Vector search not working

Ensure pgvector extension is installed:
```bash
make dbshell
\dx  # List extensions
```

If not present:
```sql
CREATE EXTENSION vector;
```

### LLM errors

Verify Groq API key in `.env`:
```bash
echo $GROQ_API_KEY
```

Check available models in Groq dashboard and update `GROQ_MODEL_NAME`.

## CI/CD & Code Quality

This project uses **GitHub Actions** for continuous integration and deployment.

### Automated Checks

Every push and pull request automatically runs:

✅ **Linting**
- Black (code formatting)
- isort (import sorting)
- Flake8 (code quality)

✅ **Testing**
- Full test suite (71 tests)
- Coverage reporting
- PostgreSQL + Redis services

✅ **Security**
- Dependency vulnerability scanning (Safety)
- Security linting (Bandit)

✅ **Docker**
- Image build validation

### Running Locally

**Install dev dependencies:**
```bash
pip install -r requirements-dev.txt
```

**Format code:**
```bash
black .
isort .
```

**Run linting:**
```bash
flake8 .
```

**Security checks:**
```bash
safety check
bandit -r . -ll
```

**Pre-commit hooks:**
```bash
# Install
pre-commit install

# Run on all files
pre-commit run --all-files
```

### CI/CD Documentation

For detailed CI/CD setup, workflow configuration, and troubleshooting, see [CI_CD.md](CI_CD.md).

## Production Deployment

### Security Checklist

- [ ] Change `DJANGO_SECRET_KEY` and `SIMPLE_JWT_SECRET_KEY`
- [ ] Set `DEBUG=False`
- [ ] Update `ALLOWED_HOSTS`
- [ ] Use strong `POSTGRES_PASSWORD`
- [ ] Store secrets in environment/vault (not `.env`)
- [ ] Enable HTTPS
- [ ] Configure CORS properly
- [ ] Set up monitoring (Sentry, etc.)
- [ ] Regular database backups
- [ ] Rate limiting on API endpoints

### Environment Variables

See `.env.example` for all configuration options.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make changes and add tests
4. Run test suite: `make test`
5. Submit pull request

## License

MIT License

## Support

For issues and questions, please open a GitHub issue.

---

**Built with**: Django • LangChain • Groq • pgvector • Celery
