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
  apps/                 our Django apps (business code)
    core/                 shared code: health check, base utilities
  config/               project configuration
    settings/             base.py, local.py, production.py, test.py
    urls.py               root URLs (/admin/, /api/v1/, /api/docs/)
  requirements/         base.txt, local.txt, production.txt
  pyproject.toml        settings for ruff and pytest
  .env.example          template for backend/.env (secrets, database)
docs/                 Requirements and design documents
  srs/                  Software Requirements Specification (v2.1)
  research/             Initial research notes
  design/               Database design (tables, relationships, ER diagram)
  implementation-log.md How and why each step was built
docker-compose.yml    Local services (PostgreSQL)
.pre-commit-config.yaml  Checks that run on every git commit (ruff)
```

## Documentation

- [SRS v2.1](docs/srs/Hospital_Patient_Management_System_SRS_v2.1.pdf)
- [Implementation log](docs/implementation-log.md): every build step with its reasons and how to verify it
- [Database design](docs/design/database-design.md): platform, tenancy and identity tables, with a simple explanation and an ER diagram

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

# 5. Turn on the automatic checks before every commit (once per clone)
cd ..
pre-commit install
```

Do not run `migrate` yet: the custom user model must be created before the first migration.

## Run the API

```bash
cd backend
source .venv/bin/activate
python manage.py runserver 127.0.0.1:8010
```

Port 8010 is used because 8000 is taken by another project on the development laptop. Any free port works.

## API endpoints

All endpoints start with `/api/v1/`.

| Method | URL | Auth | Description |
|---|---|---|---|
| GET | `/api/v1/health/` | public | API and database status. `200` = healthy, `503` = database unavailable |

## API documentation (Swagger)

With the server running locally:

- **Swagger UI:** http://127.0.0.1:8010/api/docs/ (interactive, with "Try it out")
- **OpenAPI schema:** http://127.0.0.1:8010/api/schema/ (can be imported into Postman)

The documentation is generated from the code by drf-spectacular. It is available only when `DEBUG` is on (local development); in production these URLs return 404.

Validate the schema:

```bash
cd backend && python manage.py spectacular --validate --fail-on-warn --file /tmp/schema.yaml
```

## Code quality and tests

```bash
cd backend && source .venv/bin/activate

ruff check .             # linter: finds mistakes (add --fix to fix them automatically)
ruff format .            # formatter: rewrites the code layout (double quotes, spacing)
pytest                   # runs all tests (-v lists every test)

cd .. && pre-commit run --all-files   # the same checks that run on every commit
```

- Settings for ruff and pytest are in `backend/pyproject.toml`. Tests use `config.settings.test`.
- Tests run against a temporary `test_hms_db` that pytest creates and deletes; your `hms_db` is not touched. The database container must be running.
- After `pre-commit install`, every `git commit` runs ruff first. If ruff finds or fixes something, the commit stops: look at the change, `git add` the files again and commit again.

## Everyday commands

| Task | Command (from project root) |
|---|---|
| Start the database | `docker compose up -d` |
| Stop the database (data is kept) | `docker compose stop` |
| Database logs | `docker compose logs postgres` |
| SQL console | `docker compose exec postgres psql -U hms_user -d hms_db` |
| Activate Python environment | `source backend/.venv/bin/activate` |
| Run the API | `cd backend && python manage.py runserver 127.0.0.1:8010` |
| Run the tests | `cd backend && pytest` |
| Lint and format | `cd backend && ruff check . && ruff format .` |

## Git workflow and pushing to GitHub

Every feature is built on its own branch (`feature/step-<number>-<short-name>`) and merged into `main` when finished.

### Push your commits

```bash
cd ~/Desktop/Hospital-management-system
git status                                   # must say "nothing to commit"
git branch --show-current                    # which branch you are pushing

# First push of a NEW branch (-u links it to GitHub, so later a plain "git push" works)
GIT_ASKPASS= git push -u origin <branch-name>

# Later pushes on the same branch
GIT_ASKPASS= git push
```

When Git asks:
- **Username:** `prajakta-python`
- **Password:** your GitHub **personal access token** (starts with `github_pat_`), not your GitHub password. Nothing is shown while you paste it; that is normal.

### Why `GIT_ASKPASS=` is needed

VS Code's terminal sets the variable `GIT_ASKPASS`, so Git asks VS Code for a login, and VS Code answers with the GitHub account signed in to the editor (a different account). GitHub then refuses the push:

```text
remote: Permission to prajakta-python/HMS.git denied to omkarmorettpl.
fatal: ... The requested URL returned error: 403
```

`GIT_ASKPASS=` (nothing after `=`) switches that helper off for one command, so Git asks you for the username and token instead.

### Check that the push worked

```bash
git status -sb       # "## <branch>...origin/<branch>" with no [ahead N] = everything is on GitHub
```

### Common push errors

| Error | Cause | Fix |
|---|---|---|
| `403 ... denied to omkarmorettpl` | `GIT_ASKPASS=` was forgotten | run the push again with `GIT_ASKPASS=` in front |
| `GIT_ASKPASS: command not found` | spaces around `=` (`GIT_ASKPASS = git push`): bash treats `GIT_ASKPASS` as a program name | no space before `=`: `GIT_ASKPASS= git push` |
| `No anonymous write access` + `Authentication failed` | the **username was left empty** (the password prompt shows `https://github.com` instead of `https://prajakta-python@github.com`) | type `prajakta-python` at the username prompt |
| `Authentication failed` | wrong username, or the GitHub password was used instead of the token | username `prajakta-python`, password = token |
| `403` with the right account | the token expired or lacks permission | create a new fine-grained token: repository **HMS**, **Contents: Read and write** |
| `has no upstream branch` | first push of a new branch | use `git push -u origin <branch-name>` |
| `rejected ... fetch first` | GitHub has commits you do not have locally | `git pull`, then push again |

**Never paste the token into a chat, a project file or a screenshot.** If that happens, delete the token on GitHub (Settings → Developer settings → Personal access tokens) and create a new one.
