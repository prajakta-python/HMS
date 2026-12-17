# Implementation Log

A step-by-step record of how this project is built: **what** we did, **why** we did it, and **how to verify** it.
Read it top to bottom to understand how the project grew. Each step ends with its own Git commit, so `git log` follows the same order.

| Step | Topic | Status |
|---|---|---|
| 1 | Repository foundation (Git, `.gitignore`, README, docs) | Done |
| 2 | Virtual environment and dependencies | Done |
| 3 | Create the Django project (`config/`) | Done |
| 4 | Split settings and environment variables | Done |
| 5 | PostgreSQL in Docker | Next |
| 6 | Django REST Framework and health-check API | Planned |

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
