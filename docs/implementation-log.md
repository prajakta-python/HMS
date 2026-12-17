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
| 6 | Django REST Framework and health-check API | Next |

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
