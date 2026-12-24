# Implementation Log

A step-by-step record of how this project is built: **what** we did, **why** we did it, and **how to verify** it.
Read it top to bottom to understand how the project grew. Each step ends with its own Git commit, so `git log` follows the same order.

| Step | Topic | Status |
|---|---|---|
| 1 | Repository foundation (Git, `.gitignore`, README, docs) | Done |
| 2 | Virtual environment and dependencies | Done |
| 3 | Create the Django project (`config/`) | Done |
| 4 | Split settings and environment variables | Done |
| 5 | PostgreSQL in Docker | Done |
| 6 | Django REST Framework, health-check API and Swagger docs | Done |
| 7 | Code quality tools and test setup (ruff, pre-commit, pytest) | Done |
| 8 | Database design for the identity and tenancy tables (ER diagram) | Done |
| 9 | Custom User model (`apps.accounts`, `BaseModel`) and first `migrate` | Next |
| 10 | Tenants and memberships (`apps.tenants`) | |
| 11 | Login with JWT and login history | |
| 12 | Tenant isolation (tenant-scoped queries, Row-Level Security, cross-tenant tests) | |
| 13 | Roles and permissions (`apps.rbac`) | |

### Current state and open items
*Updated at the end of every session, so the next session knows where to continue.*

- **Branches:** Steps 1–7 are on `main`. Step 8 was built on `feature/step-8-database-design` (not merged yet).
- **Roadmap approved (Step 8 session, 2026-12-21):** Steps 9–13 as in the table above, then the hospital and patient modules. Tenants (Step 10) now come **before** login (Step 11), because login happens into a tenant (see Step 8).
- **The database design is the plan for Steps 9–13:** [docs/design/database-design.md](design/database-design.md). Each step builds the tables listed in its section 11.
- **Open decision:** pushing from the VS Code terminal fails with `403 ... denied to omkarmorettpl`, because VS Code supplies another GitHub account. Workaround: `GIT_ASKPASS= git push`. A permanent fix (repo-local credential helper, `cache` recommended) is proposed and waiting for the developer's decision.
- **Still pending by design:** no `migrate` has been run; it waits for the custom User model.

### How to push to GitHub
The developer pushes, not Claude (the GitHub logins saved on this machine belong to other accounts). Commands, the reason for the `GIT_ASKPASS=` prefix and common errors: [README → Git workflow and pushing to GitHub](../README.md#git-workflow-and-pushing-to-github).

---

## Step 1 — Repository foundation

### Goal
Prepare a clean, professional repository before writing any code.

### Why
- **Git** keeps a history of every change. If something breaks, we can see what changed and go back.
- **`.gitignore`** must exist *before* the first commit. Once a secret (like a database password in `.env`) is committed, it stays in the Git history forever, even if you delete the file later.
- **Organized `docs/`** keeps requirements and design documents next to the code that implements them.

### What we did
```bash
git init -b main                               # start the repo, first branch is "main"
git config user.name "Prajakta Pawar"          # identity for THIS repo only (no --global)
git config user.email "prajaktabpawar04@gmail.com"
mkdir -p docs/srs docs/research                # organize documents
```

Files created:
- `.gitignore` — files Git must never track (secrets, virtual environment, caches, personal settings)
- `README.md` — project description and tech stack
- `docs/srs/` — the official SRS (v2.1)
- `docs/research/` — the initial ChatGPT research conversation

### Key concepts to remember
- **Repo-local vs global Git config:** `git config --global` changes identity for every project on the machine. Without `--global` it only applies to this repository.
- **Git does not track empty folders.** We create a folder only when its first file goes into it. That is why `backend/` does not appear in `git status` yet.
- **`!.env.example` in `.gitignore`** means "ignore all `.env*` files *except* this one". The example file lists required settings without real values.

### How to verify
```bash
git status                                     # only wanted files are listed
git check-ignore -v .claude/settings.local.json   # shows which rule ignores it
```

---

## Step 2 — Virtual environment and dependencies

### Goal
Give the project its own isolated Python packages, with exact, repeatable versions.

### Why
- Without a **virtual environment**, all projects on the computer share one set of packages. If one project needs Django 5.2 and another needs Django 4.2, they break each other.
- A venv is just a folder (`backend/.venv/`) containing a private Python and private packages. "Activating" it makes `python` and `pip` in that terminal point to this folder.
- **Pinned versions** (`Django==5.2.20`, not just `Django`) guarantee that your laptop, a teammate's laptop and the production server all run exactly the same code. Unpinned packages can silently upgrade and break things.

### What we did
```bash
cd backend
python3 -m venv .venv                          # create the virtual environment
source .venv/bin/activate                      # activate it (run this in every new terminal)
pip install --upgrade pip
pip install -r requirements/local.txt
```

Requirements are split by environment (a common production pattern):

| File | Contains | Used where |
|---|---|---|
| `requirements/base.txt` | Django, DRF, django-environ, psycopg | everywhere |
| `requirements/local.txt` | `-r base.txt` + developer tools (later) | your laptop |
| `requirements/production.txt` | `-r base.txt` + gunicorn | server |

`-r base.txt` means "first install everything from base.txt". This avoids repeating the same list.

### Package choices
- **Django 5.2 (LTS)** — LTS = Long-Term Support: security fixes until April 2028. Production systems prefer LTS over the newest release.
- **Django REST Framework** — adds serializers, API views, authentication and permissions for building JSON APIs.
- **django-environ** — reads settings (passwords, debug flag) from environment variables instead of hardcoding them in code.
- **psycopg 3** — the driver that lets Python talk to PostgreSQL. `[binary]` installs a precompiled version, so no C compiler is needed.
- **gunicorn** (production only) — a real web server. `manage.py runserver` is for development only: it is single-process and not built for security or load.

### Key concepts to remember
- `.venv/` is in `.gitignore`. Never commit it — anyone can rebuild it from the requirements files.
- If `which python` does not point inside `backend/.venv/`, the venv is not active.

### How to verify
```bash
source backend/.venv/bin/activate
which python                                   # .../backend/.venv/bin/python
pip list                                       # shows Django 5.2.20, DRF 3.18.3, ...
```

---

## Step 3 — Create the Django project

### Goal
Generate the Django project skeleton inside `backend/`.

### What we did
```bash
cd backend
django-admin startproject config .
```

- **`config`** is the name of the project package. Calling it `config` (instead of `hospital` or `backend`) makes its job obvious: it holds configuration only. Business code goes into separate apps later.
- **The `.` at the end** means "create it in the current folder". Without it Django creates an extra nested folder (`config/config/`), which is confusing.

Files Django created:

| File | Purpose |
|---|---|
| `manage.py` | command-line tool: `runserver`, `migrate`, `createsuperuser`, ... |
| `config/settings.py` | all project settings (split into several files in Step 4) |
| `config/urls.py` | the root list of URLs |
| `config/wsgi.py` | entry point for synchronous web servers (gunicorn) |
| `config/asgi.py` | entry point for async servers (websockets, later) |

### Key concepts to remember
- `DJANGO_SETTINGS_MODULE` (set in `manage.py`, `wsgi.py`, `asgi.py`) tells Django **which settings file to load**. We use this in Step 4.
- These files are committed **unchanged**, so `git diff` of the next commit shows exactly how a default project becomes production-ready.
- **Do not run `migrate` yet.** Django's default migrations create the built-in `auth_user` table. This project needs a *custom* user model (email login, tenant membership), and Django only allows switching to a custom user model *before* the first migration.

### How to verify
```bash
cd backend && source .venv/bin/activate
python manage.py check                         # System check identified no issues
```

---

## Step 4 — Split settings and environment variables

### Goal
Make the default Django settings safe for production: no secrets in code, and different settings for the laptop and the server.

### The problem with the default `settings.py`
1. `SECRET_KEY` was written **directly in the code**. This key signs sessions, password-reset links and cookies. Anyone who has it can forge them.
2. `DEBUG = True` was fixed. In production, debug error pages show your code, settings and SQL to anyone.
3. **One file cannot serve two environments.** The laptop needs debug on; the server needs debug off plus HTTPS rules.

### What we did

**1. Turned `settings.py` into a package (folder):**
```text
config/settings/
├── __init__.py      # empty; makes the folder a Python package
├── base.py          # shared by every environment (was settings.py, moved with `git mv`)
├── local.py         # your laptop: DEBUG on, localhost only
└── production.py    # server: DEBUG off, HTTPS and security headers
```
`local.py` and `production.py` start with `from .base import *` (import everything from base.py), then override only what differs.

**2. Chose the settings file per entry point** through `DJANGO_SETTINGS_MODULE`:

| File | Used by | Settings |
|---|---|---|
| `manage.py` | you, on the laptop | `config.settings.local` |
| `config/wsgi.py`, `config/asgi.py` | gunicorn on the server | `config.settings.production` |

Any environment can override this, for example: `python manage.py check --settings=config.settings.production`.

**3. Moved secrets into environment variables** with `django-environ`:
- `backend/.env` holds the real values (random secret key, database password). **Ignored by Git**, file permission `600` (only your user can read it).
- `backend/.env.example` is committed. It lists the required variables with fake values. A new developer runs `cp .env.example .env` and fills it in.
- `base.py` reads `.env` only if it exists. On a server, real environment variables are used and `.env` is not needed.

**4. Secure defaults in `base.py`:**
- `DEBUG = False` unless `local.py` turns it on. If someone forgets a setting, the result is *safe*, not dangerous.
- `SECRET_KEY = env('DJANGO_SECRET_KEY')` has no default. If it is missing, Django refuses to start with a clear error instead of running with a weak key.
- `DATABASES = {'default': env.db('DATABASE_URL')}` turns one URL into Django's database settings.
  > **Changed in Step 5:** replaced by separate `POSTGRES_*` variables, so Docker and Django share one set of values. See Step 5.

**5. Production security settings** (`production.py`):

| Setting | What it does |
|---|---|
| `ALLOWED_HOSTS` from env | rejects requests for unknown domains (protects against Host-header attacks) |
| `SECURE_PROXY_SSL_HEADER` | on AWS, the load balancer handles HTTPS; this tells Django the original request was HTTPS |
| `SECURE_SSL_REDIRECT` | redirects HTTP to HTTPS |
| `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE` | cookies are sent only over HTTPS |
| `SECURE_HSTS_SECONDS` | browsers remember to use HTTPS only. Starts at 60 seconds; raise to 1 year after HTTPS is confirmed |

### Key concepts to remember
- **12-factor config:** code is the same everywhere; only environment variables change between laptop, staging and production.
- **The old key in Git history:** the default `SECRET_KEY` from Step 3 is still visible in that commit. It is harmless because it is no longer used anywhere: `.env` has a newly generated key. This is exactly why secrets must never be committed — deleting them later does not remove them from history.
- **`STATIC_ROOT`** (`backend/staticfiles/`) is where `collectstatic` copies CSS/JS for the production server. It is in `.gitignore`.
- **The database is not running yet.** `.env` already points to PostgreSQL on port 5435, which we start in Step 5. `manage.py check` does not need a database connection, so it passes now.

### How to verify
```bash
cd backend && source .venv/bin/activate

# 1. Local settings load without problems
python manage.py check

# 2. Production security check (Django's own deployment checklist)
DJANGO_ALLOWED_HOSTS=api.example.com python manage.py check --deploy --settings=config.settings.production
```
Expected result for check 2: one warning, `security.W021` (HSTS preload). This is deliberate: preloading permanently adds the domain to browsers' HTTPS-only list, so we enable it only when the real domain is live.

```bash
# 3. Without a secret key, Django refuses to start (temporarily rename .env to test)
mv .env .env.bak && python manage.py check; mv .env.bak .env
# -> ImproperlyConfigured: Set the DJANGO_SECRET_KEY environment variable
```

---

## Step 5 — PostgreSQL in Docker

### Goal
Run a PostgreSQL database for this project and connect Django to it.

### Why Docker instead of installing PostgreSQL directly
- **Same version everywhere.** The container runs PostgreSQL 17 on every laptop and on the server, so "works on my machine" problems disappear.
- **Isolation.** This laptop already runs three other PostgreSQL databases for other projects (ports 5432–5434). A container gives this project its own separate database without touching them.
- **Easy reset.** The whole database can be removed and recreated with two commands.

**Docker basics:**
- An **image** is a ready-made package (here `postgres:17`, downloaded from Docker Hub).
- A **container** is a running copy of an image, isolated from the rest of the system.
- A **volume** is storage managed by Docker that survives when the container is stopped or removed.
- **Docker Compose** describes services in one file (`docker-compose.yml`) and starts them with one command.

### Design decision: one set of database variables
The PostgreSQL image needs **separate** variables (`POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`) to create the database. Step 4 stored the same information in one `DATABASE_URL` string. Keeping both would mean writing the password twice, and the two copies could drift apart.

So `DATABASE_URL` was replaced with separate variables in `backend/.env`, and **both Docker and Django read the same ones**:

```text
backend/.env
  POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD  ──►  Docker creates the database with these
  POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD,
  POSTGRES_HOST, POSTGRES_PORT                   ──►  Django connects with these (base.py)
```

Lesson: design changes as we learn more. Changing it now, before any feature depends on it, is cheap.

### What we did
**1. `docker-compose.yml`** (project root) defines one service, `postgres`:

| Line | Meaning |
|---|---|
| `name: hms` | prefix for container and volume names (`hms-postgres-1`), so they do not clash with other projects |
| `image: postgres:17` | official PostgreSQL 17 image. 17 matches the `psql` client on this laptop and is widely supported by AWS RDS |
| `env_file: backend/.env` | passes the `POSTGRES_*` values into the container. On first start, the image creates that database and user |
| `"127.0.0.1:5435:5432"` | `host:container` ports. PostgreSQL listens on 5432 *inside* the container; we reach it on **5435** on the laptop. `127.0.0.1` means only this laptop can connect, not other machines on the network |
| `postgres_data:/var/lib/postgresql/data` | named volume, so data survives restarts |
| `healthcheck` with `pg_isready` | Docker checks every 5 seconds whether the database accepts connections; status becomes `healthy` |
| `restart: unless-stopped` | restarts automatically (e.g. after a reboot) unless you stopped it yourself |

`$${POSTGRES_USER}` uses a double `$$` so Compose does not replace the variable itself; it is passed through and expanded *inside* the container.

**2. `config/settings/base.py`** now builds `DATABASES` from the `POSTGRES_*` variables:
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': env('POSTGRES_DB'),
        'USER': env('POSTGRES_USER'),
        'PASSWORD': env('POSTGRES_PASSWORD'),
        'HOST': env('POSTGRES_HOST'),
        'PORT': env('POSTGRES_PORT'),
    }
}
```

**3. `.env` and `.env.example`** were updated with the new variables. The existing secret key and database password were kept.

**4. Started the database:**
```bash
docker compose up -d        # -d = "detached": runs in the background
```

### Key concepts to remember
- **`POSTGRES_HOST=localhost` and port `5435`** are correct because Django runs on the laptop, outside Docker. When Django itself runs in Docker later (SRS phase 15: Docker, AWS and CI/CD), the host becomes the service name `postgres` and the port 5432.
- **The image creates the database only on the very first start** (when the volume is empty). Changing `POSTGRES_PASSWORD` in `.env` later does *not* change the existing database password. To start fresh: `docker compose down -v` (`-v` deletes the volume and **all data**), then `docker compose up -d`.
- **Still no `migrate`.** The database is empty on purpose: the Custom User model must exist before the first migration.

### Everyday commands
```bash
docker compose up -d          # start the database
docker compose ps             # status (should say "healthy")
docker compose logs postgres  # database logs, useful when something fails
docker compose stop           # stop it (data is kept)
docker compose down           # remove the container (data is kept in the volume)
docker compose down -v        # remove container AND data - careful!
```

Open a SQL console inside the container:
```bash
docker compose exec postgres psql -U hms_user -d hms_db
```

### How to verify
```bash
docker compose ps
# hms-postgres-1   postgres:17   Up ... (healthy)   127.0.0.1:5435->5432/tcp

cd backend && source .venv/bin/activate
python manage.py check --database default     # also tests the database connection
python manage.py shell -c "from django.db import connection; connection.ensure_connection(); print('connected')"
```
Result when this step was done: Django connected as `hms_user` to `hms_db` on PostgreSQL 17.12, with no tables yet.

---

## Step 6 — Django REST Framework, health-check API and Swagger docs

### Goal
Install Django REST Framework (DRF), create the first app, build the first API endpoint (`GET /api/v1/health/`), and document the API with Swagger.

### Why a health check first
- **It is a real production requirement.** An AWS load balancer calls a health URL every few seconds. If it gets an error, it stops sending users to that server.
- **It proves the whole chain works:** request → URL routing → view → database → JSON response. Every later API follows the same path.
- **It is small enough to understand completely** before we build bigger features.

### Branch workflow
This step was built on a separate Git branch, `feature/step-6-drf-health-check`, instead of directly on `main`.
- `main` always holds finished, working code.
- A **feature branch** is a separate line of work. If something goes wrong, `main` is untouched.
- When the work is reviewed, the branch is merged into `main` (on GitHub this is done with a pull request).

### What we did

**1. Created an `apps/` package and the first app, `core`:**
```bash
cd backend
mkdir -p apps/core
touch apps/__init__.py                       # makes apps/ a Python package
python manage.py startapp core apps/core
```
In `apps/core/apps.py`, `name` was changed from `'core'` to `'apps.core'`: an app's `name` must be its full Python import path.

Why an `apps/` folder: the project will have many apps (accounts, tenants, patients, appointments, ...). Keeping them in one folder separates *business code* (`apps/`) from *configuration* (`config/`).

The `core` app holds code shared by the whole project: today the health check, later shared base models and utilities.

**2. Registered the apps in `config/settings/base.py`**, split into three groups:
```python
DJANGO_APPS = [...]                  # built into Django
THIRD_PARTY_APPS = ['rest_framework']  # installed with pip
LOCAL_APPS = ['apps.core']           # our own code
INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS
```
This is only for readability: anyone can see at a glance what comes from where.

**3. Secure-by-default DRF settings** (`REST_FRAMEWORK` in `base.py`):
```python
'DEFAULT_PERMISSION_CLASSES': ['rest_framework.permissions.IsAuthenticated']
```
Every API requires a logged-in user **unless a view explicitly opts out**. If a developer forgets to add permissions to a new endpoint, the result is "locked", not "open to everyone". For a hospital system with patient data, this default matters.

**4. The view** (`apps/core/views.py`):
```python
@api_view(['GET'])
@permission_classes([AllowAny])
def health_check(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
    except DatabaseError:
        return Response({'status': 'error', 'database': 'unavailable'}, status=503)
    return Response({'status': 'ok', 'database': 'ok'})
```
- **Decorators** (`@...` lines) wrap a function to add behavior without changing its code.
  - `@api_view(['GET'])` turns a plain function into a DRF view. Only GET is allowed; other methods automatically get `405 Method Not Allowed`. It also lets the view return `Response` objects that DRF converts to JSON.
  - `@permission_classes([AllowAny])` overrides the secure default for this one view, because load balancers call it without logging in.
- **`SELECT 1`** is the smallest possible query. It does not read any table; it only proves the database answers.
- **`except DatabaseError`** catches only database problems. Catching every `Exception` would hide real bugs.
- **HTTP 503 (Service Unavailable)** is the standard signal for "this server cannot handle requests right now".

**5. URLs:**

| File | Line | Result |
|---|---|---|
| `config/urls.py` | `path('api/v1/', include('apps.core.urls'))` | every URL of the core app starts with `/api/v1/` |
| `apps/core/urls.py` | `path('health/', views.health_check, name='health-check')` | full URL: `/api/v1/health/` |

- `include()` lets each app own its URLs; `config/urls.py` only decides the prefix.
- **`/api/v1/` (versioning):** the Electron app depends on the exact shape of the responses. If we ever need breaking changes, we add `/api/v2/` and v1 clients keep working.
- `app_name = 'core'` plus `name='health-check'` allows code and tests to refer to the URL as `reverse('core:health-check')` instead of hardcoding the path.

### Request flow
```text
GET /api/v1/health/
  → config/urls.py      matches "api/v1/", hands the rest to apps/core/urls.py
  → apps/core/urls.py   matches "health/", calls views.health_check
  → health_check()      runs SELECT 1 on PostgreSQL
  → Response            {"status": "ok", "database": "ok"} as JSON, HTTP 200
```

### Key concepts to remember
- **Status codes are part of the API.** Clients and load balancers read the code first, the body second: 200 OK, 405 wrong method, 503 temporarily unavailable.
- **Run the development server on port 8010** on this laptop (port 8000 is used by another project).
- **Still no `migrate`.** `runserver` prints a warning about unapplied migrations. That is expected until the Custom User model exists.

### How to verify
```bash
cd backend && source .venv/bin/activate
python manage.py runserver 127.0.0.1:8010
```
Open http://127.0.0.1:8010/api/v1/health/ in a browser (DRF shows a readable "browsable API" page), or use Postman.

Results when this step was done:

| Test | Expected result |
|---|---|
| `GET /api/v1/health/` | `200` `{"status": "ok", "database": "ok"}` |
| `POST /api/v1/health/` | `405` `{"detail": "Method \"POST\" not allowed."}` |
| `GET` while the database is stopped (`docker compose stop postgres`) | `503` `{"status": "error", "database": "unavailable"}` |
| `GET` after `docker compose start postgres` | `200` again |

### Part 2 — API documentation with Swagger

#### What problem it solves
The Electron frontend, Postman users and future teammates need to know **which endpoints exist, what to send and what comes back**. Writing that by hand gets outdated quickly. Instead, the documentation is **generated from the code**, so it always matches the real API.

Two terms:
- **OpenAPI schema:** a machine-readable description of the whole API (every URL, method, request and response field), in YAML or JSON. It is a standard format, so many tools understand it (Swagger UI, Postman import, code generators for TypeScript clients).
- **Swagger UI:** a web page that turns the schema into interactive documentation. You can expand each endpoint and click **"Try it out"** to call it from the browser.

We use **drf-spectacular**, the current standard for DRF. It generates OpenAPI **3** (the older `drf-yasg` only supports OpenAPI 2).

#### What we did
**1. Installed and pinned** `drf-spectacular==0.30.0` in `requirements/base.txt`, and added `'drf_spectacular'` to `THIRD_PARTY_APPS`.

**2. Settings** (`base.py`):
```python
REST_FRAMEWORK = {
    ...
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',  # who builds the schema
}
SPECTACULAR_SETTINGS = {
    'TITLE': 'Hospital Patient Management System API',
    'DESCRIPTION': 'Multi-tenant hospital management API (USA and India).',
    'VERSION': '1.0.0',
    'SERVE_INCLUDE_SCHEMA': False,   # don't list /api/schema/ itself in the docs
}
```

**3. Described the health-check response.** drf-spectacular reads serializers to learn the shape of a response. Our view builds its JSON by hand, so there is nothing to read. Two additions fix that:
- `apps/core/serializers.py` — `HealthCheckSerializer` with the fields `status` and `database`. A **serializer** defines the fields of a JSON object (later, serializers will also validate incoming data and convert models to JSON). Here it is used only for documentation.
- `@extend_schema(...)` on the view adds a summary, description, the possible responses (`200` and `503`), `auth=[]` (no login needed) and the tag `Health` (the group name in Swagger UI). It does not change how the view runs.

Decorator order matters: `@extend_schema` goes **above** `@api_view`, because it must wrap the finished DRF view.

**4. URLs** (`config/urls.py`), **only when `DEBUG` is on**:

| URL | What it returns |
|---|---|
| `/api/schema/` | the raw OpenAPI schema |
| `/api/docs/` | the Swagger UI page |

#### Security decision: no Swagger in production
A public Swagger page lists every endpoint and field of the hospital API — a ready-made map for attackers. So the docs URLs are added only `if settings.DEBUG:`. On the laptop (`local.py`, DEBUG on) they work; in production (DEBUG off) they return 404, while the real API keeps working.
If a staging server needs docs later, the better option is to keep them but restrict them to admin users.

#### Key concepts to remember
- **Docs from code:** when an endpoint changes, the documentation changes with it. Every new endpoint should get a proper serializer or `@extend_schema` so Swagger stays accurate.
- **Swagger UI loads its JavaScript/CSS from a CDN** (internet). Fine for local development; an offline setup would add `drf-spectacular-sidecar`.
- **`406 Not Acceptable`:** `/api/docs/` serves HTML only. A client that asks for JSON only (`Accept: application/json`) gets 406. Browsers ask for HTML, so they get the page.

#### How to verify
```bash
cd backend && source .venv/bin/activate

# 1. Validate the schema: fails on any warning (useful later in CI)
python manage.py spectacular --validate --fail-on-warn --file /tmp/schema.yaml

# 2. Open the docs (server running on port 8010)
#    http://127.0.0.1:8010/api/docs/
```
Results when this was done:
- Schema validation: no errors, no warnings.
- Swagger UI shows the title, a **Health** section with `GET /api/v1/health/` ("API health check") and the `HealthCheck` schema.
- With production settings, `/api/docs/` and `/api/schema/` return 404 and `/api/v1/health/` still works.

---

## Step 7 — Code quality tools and test setup (ruff, pytest, pre-commit)

### Goal
Check the code automatically instead of by hand: find mistakes, keep one code style, and prove with tests that the API works.

### Why
- Until now every check was manual (open the browser, look at the answer). With 20 modules nobody re-checks everything after each change.
- The SRS (section 11) requires automated tests, and **cross-tenant tests are mandatory before release**. The test setup must exist before the tenant and patient modules are built.
- A typo like `APIlient()` instead of `APIClient()` only shows up when that line runs. A linter finds it without running anything.

### Branches
Built on `feature/step-7-code-quality` (pull request #2: ruff, pytest, tests). The pre-commit setup and this documentation were added afterwards on `feature/step-7-precommit-docs`.

### What we did

**1. ruff: linter and formatter** (`requirements/local.txt`, `backend/pyproject.toml`)

| Command | Job |
|---|---|
| `ruff check .` | **Linter:** reads the code without running it and reports problems (unused imports, undefined names, wrong import order) |
| `ruff format .` | **Formatter:** rewrites the layout (quotes, spacing) to one fixed style |

`pyproject.toml` is the standard settings file for Python tools. Our ruff settings:
- `line-length = 100`
- `extend-exclude = ["**/migrations/*"]`: Django generates migrations, we do not lint them
- `select = ["E", "W", "F", "I", "B", "UP", "DJ"]`: the rule groups (explained in a comment in the file). `F` (pyflakes) finds the most real bugs; `DJ` has Django-specific checks.

First run: 3 errors, all `F401` (unused import) in the empty template files `startapp` created (`admin.py`, `models.py`, `tests.py`). `ruff check --fix` removed them.

**Decision: double quotes.** ruff's formatter uses double quotes, like Black and most Python projects. The existing single-quote code was reformatted **once, in its own commit** (`f4e731b`), so a reviewer can see at a glance that no logic changed.

**2. Test settings** (`config/settings/test.py`)
```python
from .base import *  # noqa: F403

PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
```
- Tests do **not** use `local.py`: `DEBUG` stays `False` (from `base.py`), so tests behave like production.
- Real password hashing is slow on purpose (it makes cracking hard). Tests do not need that, and once tests create users (Step 9 on) a fast hasher keeps them quick. **Never use this hasher outside tests.**

**3. pytest and pytest-django** (`requirements/local.txt`, `[tool.pytest.ini_options]` in `pyproject.toml`)
- **pytest** finds and runs tests: every function whose name starts with `test_`, in files named `tests.py` or `test_*.py`.
- **pytest-django** sets up Django for pytest: it loads `config.settings.test` (`DJANGO_SETTINGS_MODULE` in `pyproject.toml`) and creates the test database.
- **The test database:** pytest-django creates a temporary `test_hms_db`, runs the migrations there, runs the tests and deletes it. The real `hms_db` is never touched (it still has 0 tables), so the "no `migrate` before the custom User model" rule is safe. This works because `hms_user` may create databases (the Docker image makes it a superuser).

**4. Health-check tests** (`apps/core/tests.py`): the manual checks from Step 6, automated.

| Test | Sends | Expects |
|---|---|---|
| `..._returns_ok_when_database_is_reachable` | `GET` | `200`, `{"status": "ok", "database": "ok"}` |
| `..._does_not_require_login` | `GET` without login | not `401`/`403` (protects the `AllowAny` decision) |
| `..._rejects_post` | `POST` | `405` |
| `..._returns_503_when_database_is_unavailable` | `GET` with a fake failing database | `503`, `{"status": "error", "database": "unavailable"}` |

**5. pre-commit** (`requirements/local.txt`, `.pre-commit-config.yaml` in the project root)
- Runs `ruff check --fix` and `ruff format` on the files in `backend/` **every time you run `git commit`**. If ruff finds or fixes something, the commit is stopped.
- pre-commit downloads its **own** copy of ruff (`rev: v0.17.8`). Keep `rev` equal to the ruff version in `requirements/local.txt`, or the terminal and the commit check may disagree.
- ruff still reads its rules from `backend/pyproject.toml` (it uses the `pyproject.toml` closest to each file).

### Key concepts to remember
- **Linter vs formatter:** the linter finds *mistakes*, the formatter fixes *layout*. Neither runs the code.
- **`assert`** is plain Python: if the condition is false, pytest marks the test as failed and shows both values (for example `assert 403 == 405`).
- **Fixture** (`@pytest.fixture`): a helper that prepares something a test needs (`api_client`, `health_url`). A test asks for it by naming it as a parameter; pytest runs it and passes the result in.
- **`APIClient`** (DRF): a fake HTTP client that calls the API inside the test process. No running server is needed.
- **`reverse("core:health-check")`** looks up a URL by its name, so tests keep working if the path changes.
- **`@pytest.mark.django_db`**: pytest-django blocks database access by default; this marker allows it for one test. Tests that do not need the database (405, the mocked 503) do not have it.
- **Mocking** (`unittest.mock.patch`): `patch("apps.core.views.connection")` replaces `connection` *inside views.py* with a fake object, only within the `with` block. `fake_connection.cursor.side_effect = DatabaseError` makes it raise an error, as if PostgreSQL were down. **Patch the name where it is used**, not where it is defined.
- **A test that never failed proves nothing.** We commented out `@permission_classes([AllowAny])` for a moment: all 4 tests failed. Lesson from that run: without `AllowAny`, a `POST` returns `403`, not `405`, because DRF checks permissions **before** it checks the HTTP method.
- **Git hooks:** scripts in `.git/hooks/` that Git runs at certain moments. `.git/` is never pushed, so **every clone must run `pre-commit install` once**.
- **Exit codes:** `pytest` returns 0 = all passed, 1 = a test failed, 5 = no tests found.

### How to verify
```bash
cd backend && source .venv/bin/activate
pip install -r requirements/local.txt

ruff check .                   # All checks passed!
ruff format --check .          # ... files already formatted
pytest -v                      # 4 passed

cd .. && pre-commit install    # once per clone
pre-commit run --all-files     # ruff check: Passed, ruff format: Passed
```

Test that pre-commit blocks bad code (do not keep this change):
```bash
sed -i '1i import os' backend/apps/core/views.py          # unused import
git add backend/apps/core/views.py && git commit -m "test"
# -> ruff check ... Failed, "1 fixed": the commit is NOT made, ruff removed the import
git restore --staged --worktree backend/apps/core/views.py
```

Results when this step was done: ruff passed, 4 tests passed in about 0.4 s, `hms_db` still had 0 tables, and the test commit above was blocked (`git log` unchanged).

---

## Step 8 — Database design for the platform, tenancy and identity tables

### Goal
Design the 13 tables that everything else depends on (SRS section 8) **on paper, before any code**. Some choices are expensive to change once tables hold data, such as the `id` type and how users connect to hospitals.

**The design:** [docs/design/database-design.md](design/database-design.md). It contains a story with all roles, the fields of every table, the decisions and the build order.

### Branch
`feature/step-8-database-design`. Documentation only; no code.

### Main decisions
- UUID IDs; one global `users` table; access to a hospital only through `tenant_memberships`.
- Each hospital gets its own copy of the 9 roles *(developer)*.
- `regions` = USA and India servers *(developer)*.
- `login_history` is kept per hospital *(developer)*.
- Build order changed: hospitals (Step 10) before login (Step 11).

### How to verify
Open the design on GitHub (the diagram is drawn there). Check that the story in section 2 matches how the hospital should work, and that all 13 SRS tables are in section 3.
