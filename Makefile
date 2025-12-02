.PHONY: help build up down restart logs migrate makemigrations shell createsuperuser test clean reindex-topic

help:
	@echo "Available commands:"
	@echo ""
	@echo "Docker & Services:"
	@echo "  make build           - Build Docker containers"
	@echo "  make up              - Start all services"
	@echo "  make down            - Stop all services"
	@echo "  make restart         - Restart all services"
	@echo "  make logs            - View logs (all services)"
	@echo "  make logs-web        - View web service logs"
	@echo "  make logs-worker     - View worker service logs"
	@echo "  make flower          - Start Flower monitoring"
	@echo ""
	@echo "Database:"
	@echo "  make migrate         - Run database migrations"
	@echo "  make makemigrations  - Create new migrations"
	@echo "  make dbshell         - Open database shell"
	@echo "  make showmigrations  - Show migration status"
	@echo ""
	@echo "Django:"
	@echo "  make shell           - Open Django shell"
	@echo "  make createsuperuser - Create a superuser"
	@echo "  make collectstatic   - Collect static files"
	@echo "  make check           - Run Django system checks"
	@echo ""
	@echo "Testing:"
	@echo "  make test            - Run tests"
	@echo "  make test-cov        - Run tests with coverage"
	@echo ""
	@echo "Code Quality:"
	@echo "  make format          - Format code (black + isort)"
	@echo "  make lint            - Lint code (flake8)"
	@echo "  make lint-all        - Run all linting checks"
	@echo "  make security        - Run security checks (bandit + safety)"
	@echo "  make pre-commit-install - Install pre-commit hooks"
	@echo "  make pre-commit-run  - Run pre-commit on all files"
	@echo "  make ci-local        - Run full CI pipeline locally"
	@echo ""
	@echo "Utilities:"
	@echo "  make clean           - Clean up containers and volumes"
	@echo "  make dev-setup       - Initial development setup"
	@echo "  make reindex-topic   - Reindex topic (use TOPIC_ID=X)"

build:
	docker-compose build

up:
	docker-compose up -d
	@echo "Services started. Web: http://localhost:8000, Flower: http://localhost:5555"

down:
	docker-compose down

restart:
	docker-compose restart

logs:
	docker-compose logs -f

logs-web:
	docker-compose logs -f web

logs-worker:
	docker-compose logs -f worker

migrate:
	docker-compose exec web python manage.py migrate

makemigrations:
	docker-compose exec web python manage.py makemigrations

shell:
	docker-compose exec web python manage.py shell

dbshell:
	docker-compose exec db psql -U ${POSTGRES_USER:-app} -d ${POSTGRES_DB:-appdb}

createsuperuser:
	docker-compose exec web python manage.py createsuperuser

test:
	docker-compose exec web pytest

test-cov:
	docker-compose exec web pytest --cov=. --cov-report=html --cov-report=term

clean:
	docker-compose down -v
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true

format:
	docker-compose exec web black .
	docker-compose exec web isort .

lint:
	docker-compose exec web flake8 .

lint-all:
	docker-compose exec web black --check .
	docker-compose exec web isort --check-only .
	docker-compose exec web flake8 .

security:
	docker-compose exec web bandit -r . -ll
	docker-compose exec web safety check

pre-commit-install:
	docker-compose exec web pre-commit install

pre-commit-run:
	docker-compose exec web pre-commit run --all-files

ci-local:
	@echo "Running CI checks locally..."
	@make lint-all
	@make test-cov
	@make security

flower:
	docker-compose --profile monitoring up -d flower
	@echo "Flower started at http://localhost:5555"

reindex-topic:
	@if [ -z "$(TOPIC_ID)" ]; then \
		echo "Error: TOPIC_ID is required. Usage: make reindex-topic TOPIC_ID=1"; \
		exit 1; \
	fi
	docker-compose exec web python manage.py shell -c "from ingest.tasks import reindex_topic; reindex_topic.delay($(TOPIC_ID))"

# Development helpers
dev-setup:
	cp .env.example .env
	@echo "Created .env file. Please update with your actual values."
	@echo "Then run: make build && make up"

collectstatic:
	docker-compose exec web python manage.py collectstatic --noinput

check:
	docker-compose exec web python manage.py check

showmigrations:
	docker-compose exec web python manage.py showmigrations
