# CI/CD Pipeline Documentation

## Overview

This project uses **GitHub Actions** for continuous integration and continuous deployment. The CI/CD pipeline automatically runs tests, linting, and security checks on every commit and pull request.

## GitHub Actions Workflows

### 1. Main CI/CD Pipeline (`.github/workflows/ci.yml`)

**Latest Action Versions:**
- `actions/checkout@v4`
- `actions/setup-python@v5`
- `actions/upload-artifact@v4`
- `docker/setup-buildx-action@v4`
- `codecov/codecov-action@v4`

Runs on:
- Push to `main`, `develop`, and `claude/**` branches
- Pull requests to `main` and `develop`

#### Jobs:

**a) Lint Job**
- Runs code formatting checks with Black
- Runs import sorting checks with isort
- Runs code linting with Flake8
- Detects syntax errors and undefined names

**b) Test Job**
- Sets up PostgreSQL (with pgvector extension)
- Sets up Redis
- Installs Python dependencies
- Runs database migrations
- Executes pytest with coverage reporting
- Uploads coverage reports to Codecov
- Archives HTML coverage reports

**c) Security Job**
- Checks dependencies for known vulnerabilities (Safety)
- Runs security linting (Bandit)
- Generates security reports

**d) Docker Build Job**
- Tests Docker image build
- Validates Docker configuration

**e) Notify Job**
- Summarizes results from all jobs
- Always runs (even if other jobs fail)

### 2. PR Linting Workflow (`.github/workflows/lint-pr.yml`)

Runs on pull requests to:
- Validate commit messages
- Check PR title follows semantic conventions
- Auto-label PRs based on files changed

## Configuration Files

### Linting & Formatting

**`.flake8` / `setup.cfg`**
- Max line length: 120
- Ignores conflicts with Black
- Per-file ignore rules for migrations and tests
- Max complexity: 10

**`pyproject.toml`** (Black & isort)
- Black: 120 character line length
- isort: Black-compatible profile
- Excludes migrations and generated files

**`.pre-commit-config.yaml`**
- Pre-commit hooks for local development
- Runs before each commit
- Same checks as CI pipeline

**`.editorconfig`**
- Maintains consistent coding styles
- Works across different editors/IDEs

### Dependencies

**`requirements-dev.txt`**
Development-only dependencies:
- Code formatters (Black, isort)
- Linters (Flake8, pylint, mypy)
- Security tools (Bandit, Safety)
- Pre-commit hooks
- Extended testing tools

### GitHub Configuration

**`.github/dependabot.yml`**
- Automated dependency updates
- Weekly schedule
- Separate updates for Python, Docker, GitHub Actions

**`.github/labeler.yml`**
- Auto-labels PRs based on changed files
- Labels: documentation, tests, ci/cd, dependencies, etc.

**`.github/PULL_REQUEST_TEMPLATE.md`**
- Standard PR template
- Checklist for contributors

**`.github/ISSUE_TEMPLATE/`**
- Bug report template
- Feature request template

## Running Checks Locally

### Install Development Dependencies

```bash
pip install -r requirements.txt -r requirements-dev.txt
```

### Code Formatting

**Format all files with Black:**
```bash
black .
```

**Sort imports with isort:**
```bash
isort .
```

**Format both in one command:**
```bash
black . && isort .
```

### Linting

**Run Flake8:**
```bash
flake8 .
```

**Run pylint:**
```bash
pylint core/ ingest/ ai/
```

**Run mypy (type checking):**
```bash
mypy .
```

### Security Checks

**Check dependencies for vulnerabilities:**
```bash
safety check
```

**Run security linting:**
```bash
bandit -r . -ll
```

### Run All Checks

**Using pre-commit:**
```bash
# Install hooks
pre-commit install

# Run on all files
pre-commit run --all-files

# Run on staged files only (automatic on commit)
git commit
```

### Testing

**Run tests:**
```bash
pytest
```

**Run with coverage:**
```bash
pytest --cov=. --cov-report=html --cov-report=term
```

**Run specific tests:**
```bash
pytest tests/test_auth.py -v
```

**Run tests in parallel:**
```bash
pytest -n auto
```

## CI/CD Pipeline Flow

```mermaid
graph TD
    A[Push/PR] --> B{Branch Check}
    B -->|main/develop/claude/**| C[Run CI Pipeline]
    B -->|PR| D[Run PR Lint]

    C --> E[Lint Job]
    C --> F[Test Job]
    C --> G[Security Job]
    C --> H[Docker Build Job]

    E --> I[Black Check]
    E --> J[isort Check]
    E --> K[Flake8 Check]

    F --> L[Setup Services]
    F --> M[Run Migrations]
    F --> N[Run Tests]
    F --> O[Upload Coverage]

    G --> P[Safety Check]
    G --> Q[Bandit Check]

    H --> R[Build Docker Image]

    I --> S[Notify Job]
    J --> S
    K --> S
    O --> S
    P --> S
    Q --> S
    R --> S

    D --> T[Validate Commits]
    D --> U[Check PR Title]
    D --> V[Auto Label]
```

## Environment Variables in CI

The CI pipeline uses the following environment variables:

```env
DJANGO_SECRET_KEY=test-secret-key-for-ci
DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
POSTGRES_DB=test_db
POSTGRES_USER=test_user
POSTGRES_PASSWORD=test_password
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
REDIS_URL=redis://localhost:6379/0
GROQ_API_KEY=test-key-not-used-in-mocked-tests
```

**Note:** Tests use mocked external services, so API keys don't need to be real.

## Coverage Reports

Coverage reports are:
1. **Displayed in console** during test run
2. **Uploaded to Codecov** for tracking over time
3. **Archived as HTML** in GitHub Actions artifacts

### Viewing Coverage

**In CI:**
- Check "Test" job logs
- Download HTML coverage artifact
- View on Codecov dashboard

**Locally:**
```bash
pytest --cov=. --cov-report=html
open htmlcov/index.html  # macOS
xdg-open htmlcov/index.html  # Linux
```

## Status Badges

Add to README:

```markdown
![CI Status](https://github.com/talhamasood0000/edu-climb-ai/actions/workflows/ci.yml/badge.svg)
![codecov](https://codecov.io/gh/talhamasood0000/edu-climb-ai/branch/main/graph/badge.svg)
![Python Version](https://img.shields.io/badge/python-3.11-blue.svg)
![Django Version](https://img.shields.io/badge/django-5.0-green.svg)
```

## Branch Protection Rules

Recommended settings for `main` branch:

- ✅ Require pull request reviews (1 approver)
- ✅ Require status checks to pass:
  - Lint
  - Test
  - Security
  - Docker Build
- ✅ Require branches to be up to date
- ✅ Require linear history
- ✅ Include administrators

## Secrets Configuration

### GitHub Secrets Needed

1. **CODECOV_TOKEN** (optional)
   - For uploading coverage to Codecov
   - Get from codecov.io

2. **GROQ_API_KEY** (for integration tests)
   - Only needed if running non-mocked integration tests
   - Add in repository settings → Secrets

### Adding Secrets

```bash
# Via GitHub UI
Settings → Secrets and variables → Actions → New repository secret

# Via GitHub CLI
gh secret set CODECOV_TOKEN
```

## Workflow Triggers

### Automatic Triggers

**Push:**
- Branches: `main`, `develop`, `claude/**`
- Runs: Full CI pipeline

**Pull Request:**
- To: `main`, `develop`
- Runs: Full CI pipeline + PR linting

### Manual Triggers

Enable manual workflow dispatch:

```yaml
on:
  workflow_dispatch:
    inputs:
      environment:
        description: 'Environment to deploy'
        required: true
        default: 'staging'
```

## Debugging Failed CI Runs

### Check Logs

1. Go to Actions tab
2. Select failed workflow run
3. Click on failed job
4. Expand failed step

### Common Issues

**Tests Failing:**
```bash
# Run locally with same environment
docker-compose up -d db redis
python manage.py migrate
pytest
```

**Linting Errors:**
```bash
# Auto-fix most issues
black .
isort .
flake8 .  # Check remaining issues
```

**Import Errors:**
```bash
# Ensure all dependencies installed
pip install -r requirements.txt -r requirements-dev.txt
```

**Migration Errors:**
```bash
# Check for missing migrations
python manage.py makemigrations --check
```

## Best Practices

### Before Committing

1. **Run tests locally:**
   ```bash
   make test
   ```

2. **Run linting:**
   ```bash
   pre-commit run --all-files
   ```

3. **Check coverage:**
   ```bash
   pytest --cov=.
   ```

### Writing Commits

Follow conventional commits:
```
feat: add user authentication
fix: resolve database connection issue
docs: update API documentation
test: add tests for exam workflow
refactor: simplify question generation
```

### Creating PRs

1. Use PR template
2. Fill in all sections
3. Link related issues
4. Add screenshots (if UI changes)
5. Ensure all CI checks pass

## Performance Optimization

### Faster CI Runs

**Cache Dependencies:**
```yaml
- uses: actions/cache@v3
  with:
    path: ~/.cache/pip
    key: ${{ runner.os }}-pip-${{ hashFiles('**/requirements.txt') }}
```

**Parallel Jobs:**
- Lint, Test, Security run in parallel
- Use `pytest -n auto` for parallel test execution

**Reuse Database:**
```bash
pytest --reuse-db  # Configured in pytest.ini
```

## Continuous Deployment

For production deployment, add:

```yaml
deploy:
  name: Deploy to Production
  runs-on: ubuntu-latest
  needs: [lint, test, security]
  if: github.ref == 'refs/heads/main'
  steps:
    - name: Deploy
      run: |
        # Your deployment script
```

## Monitoring & Alerts

### GitHub Notifications

Configure in: Settings → Notifications
- Email on failed workflows
- Slack integration (via GitHub app)

### Status Checks

Monitor:
- Build status
- Test coverage trends
- Dependency vulnerabilities
- Code quality metrics

## Troubleshooting

### Pre-commit Hooks Not Running

```bash
# Reinstall hooks
pre-commit uninstall
pre-commit install

# Update hooks
pre-commit autoupdate
```

### Coverage Not Uploading

```bash
# Check Codecov token
# Ensure .codecov.yml exists
# Verify coverage.xml generated
```

### Docker Build Failing

```bash
# Test locally
docker build -t test .
docker run test python --version
```

## Further Reading

- [GitHub Actions Docs](https://docs.github.com/en/actions)
- [Pre-commit Hooks](https://pre-commit.com/)
- [Black Formatter](https://black.readthedocs.io/)
- [Flake8 Linter](https://flake8.pycqa.org/)
- [pytest Documentation](https://docs.pytest.org/)

---

**Last Updated:** 2024-11-16
**Maintained By:** Development Team
