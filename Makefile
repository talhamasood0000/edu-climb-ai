.PHONY: help build up down restart logs migrate makemigrations shell createsuperuser test clean reindex-topic

help:
	@echo "Available commands:"
	@echo "  make build           - Build Docker containers"
	@echo "  make up              - Start all services"
	@echo "  make down            - Stop all services"
	@echo "  make restart         - Restart all services"
	@echo "  make logs            - View logs (all services)"
	@echo "  make logs-web        - View web service logs"
	@echo "  make logs-worker     - View worker service logs"
	@echo "  make migrate         - Run database migrations"
	@echo "  make makemigrations  - Create new migrations"
	@echo "  make shell           - Open Django shell"
	@echo "  make dbshell         - Open database shell"
	@echo "  make createsuperuser - Create a superuser"
	@echo "  make test            - Run tests"
	@echo "  make test-cov        - Run tests with coverage"
	@echo "  make clean           - Clean up containers and volumes"
	@echo "  make format          - Format code with black"
	@echo "  make lint            - Lint code with flake8"
	@echo "  make flower          - Start Flower monitoring"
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

lint:
	docker-compose exec web flake8 .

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
