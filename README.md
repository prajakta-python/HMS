# Hospital Patient Management System

A multi-tenant healthcare SaaS application for hospitals. Each hospital (tenant) has fully isolated data, users and configuration. The initial markets are the USA and India.

## Tech stack

- **Backend:** Python, Django, Django REST Framework
- **Database:** PostgreSQL (with Row-Level Security for tenant isolation)
- **Auth:** JWT
- **Background jobs and cache:** Celery, Redis
- **Infrastructure:** Docker, AWS, GitHub Actions
- **Frontend (minimal):** Electron, React, TypeScript

## Project structure

```text
backend/              Django project (API)
  config/settings/      base.py, local.py, production.py
  requirements/         base.txt, local.txt, production.txt
  .env.example          template for backend/.env (secrets, database)
docs/                 Requirements and design documents
  srs/                  Software Requirements Specification (v2.1)
  research/             Initial research notes
  implementation-log.md How and why each step was built
docker-compose.yml    Local services (PostgreSQL)
```

## Documentation

- [SRS v2.1](docs/srs/Hospital_Patient_Management_System_SRS_v2.1.pdf)
- [Implementation log](docs/implementation-log.md): every build step with its reasons and how to verify it

## Local setup

**Requirements:** Python 3.13, Docker with Docker Compose.

```bash
# 1. Python environment and packages
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements/local.txt

# 2. Environment variables: copy the template, then replace every "change-me"
cp .env.example .env

# 3. Start PostgreSQL (runs on localhost:5435)
cd ..
docker compose up -d
docker compose ps             # wait for "healthy"

# 4. Check that Django can reach the database
cd backend
python manage.py check --database default
```

Do not run `migrate` yet: the custom user model must be created before the first migration.

## Everyday commands

| Task | Command (from project root) |
|---|---|
| Start the database | `docker compose up -d` |
| Stop the database (data is kept) | `docker compose stop` |
| Database logs | `docker compose logs postgres` |
| SQL console | `docker compose exec postgres psql -U hms_user -d hms_db` |
| Activate Python environment | `source backend/.venv/bin/activate` |
