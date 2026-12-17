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
backend/    Django project (API)
docs/       Requirements and design documents
  srs/        Software Requirements Specification (v2.1)
  research/   Initial research notes
```

## Documentation

- [SRS v2.1](docs/srs/Hospital_Patient_Management_System_SRS_v2.1.pdf)

## Local setup (backend)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements/local.txt
cp .env.example .env          # then fill in real values
python manage.py check
```

The database (PostgreSQL in Docker) is added in Step 5. See [docs/implementation-log.md](docs/implementation-log.md) for how and why each step was built.
