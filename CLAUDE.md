# Project Development Guidelines – Hospital Management System

The complete project roadmap, SRS, technical architecture, database design, user roles, permissions, API endpoints and workflows are already defined (see "Project context" below).
Follow the guidelines below strictly throughout the entire project.

## 1. Keep the code simple and understandable
- Write clean, simple, readable and maintainable code.
- Avoid unnecessary complexity and overengineering.
- Do not introduce design patterns, abstractions or additional layers unless they are genuinely required.
- Use straightforward logic that a developer with around 2 years of experience can understand.
- Follow consistent coding patterns throughout the project.

## 2. Product-based development
This is not a practice or demo project. It is a real-world, product-based Hospital Management System.
- Follow proper backend development standards.
- Consider scalability, security, maintainability and performance.
- Follow Django and Django REST Framework best practices.
- Handle validations, exceptions, API responses and database operations properly.
- Avoid shortcuts that could create problems in future development.
- Do not compromise code quality just to complete tasks faster.

## 3. The main objective is learning
The primary purpose is to understand how real-world backend applications are developed. Do not simply generate code and move on. Explain:
- Why we are implementing something.
- How the code works internally.
- Why a particular approach is used.
- How the components communicate with each other.
- How the database, models, serializers, views, services and APIs work together.
- What happens behind the scenes when an API is called.

Explain concepts in simple language with practical examples wherever necessary.

## 4. Explain before implementing
Before writing code for any new functionality:
1. Explain what we are going to build.
2. Explain why we need it.
3. Explain the files we will create or modify.
4. Explain the implementation approach.
5. Then provide the code with proper file paths.

For every important function or complex logic, explain its purpose and how it works.

## 5. Consistent coding standards
- Keep the same coding style and structure throughout the project.
- Use meaningful variable, function, class and file names.
- Add comments only where they genuinely improve understanding.
- Keep functions focused; avoid unnecessarily large functions.
- Avoid duplicate code where a simple reusable solution makes sense.
- Do not introduce unnecessary third-party packages.

## 6. Security and error handling
This is a Hospital Management System. Pay special attention to:
- Authentication and authorization.
- Role-based access control and permissions.
- Patient data privacy.
- Input validation.
- Proper exception handling.
- Secure API development.
- Tenant data isolation, as defined in the SRS.

Never assume that a frontend restriction is sufficient to protect sensitive backend data.

## 7. Follow the approved architecture
- Follow the finalized SRS and project roadmap.
- Do not independently change the database schema, API structure, roles, permissions or workflows.
- If there is a better approach, explain its advantages and disadvantages first and get approval before changing the architecture.
- Do not add features outside the agreed scope without discussing them first.

## 8. Implementation and testing
- Implement one logical module at a time.
- Test the functionality before moving to the next module.
- Explain how to test APIs using Swagger or Postman.
- Include important positive and negative test cases.
- Check for potential edge cases.
- A feature is not complete just because the code has been written.

## 9. Working instructions
- Do not dump too much code at once.
- Provide complete, working code with exact file paths.
- Do not skip important implementation steps.
- If something is unclear, ask instead of making assumptions.
- If the developer makes a mistake, explain what is wrong and why.
- Help debug errors by explaining the root cause, not just by providing replacement code.

## Final objective
Build a production-oriented Hospital Management System while developing strong practical backend skills.
**The priority is not just to finish the project; it is to understand every important part of the code.**
Act as both a technical guide and a coding assistant. Keep the implementation simple, consistent, secure and maintainable, without unnecessary overengineering.

---

## Session workflow: one feature = one session = one branch

The developer starts **every feature in a new Claude Code session**. A new session has no memory of earlier conversations, so the project files are the only source of context. Never ask the developer to re-explain the project or these instructions.

### At the start of every session (before writing any code)
1. **Read the whole project, A to Z**, to rebuild context:
   - All Markdown files: `CLAUDE.md`, `README.md`, `docs/implementation-log.md` (read fully — it is the build history), `docs/research/chatgpt-research-hms.md`.
   - The SRS PDF `docs/srs/Hospital_Patient_Management_System_SRS_v2.1.pdf` (extract its text, e.g. `pdftotext`).
   - Every source and config file: everything under `backend/` (`config/`, `apps/`, `requirements/`, `manage.py`, `.env.example`), `docker-compose.yml`, `.gitignore`.
   - **Skip:** `.git/`, `backend/.venv/`, `__pycache__/`, and `backend/.env` (it holds real secrets; use `.env.example` to see which variables exist).
2. **Check the Git state:** current branch, `git status`, `git log --oneline -10`, and which branches exist / are merged into `main`.
3. **Check the environment:** `docker compose ps` (database healthy?) and whether a server already runs on port 8010.
4. **Find the next step** in the status table at the top of `docs/implementation-log.md`.
5. Give the developer a **short summary**: where the project stands, the current branch, the next step, and anything unfinished. Then explain the plan for the feature (section 4 above) before writing code.

### At the end of every session
Leave the project so that the next session can continue without any explanation:
- Update `docs/implementation-log.md` and `README.md` (see "Documentation rule").
- Mark the finished step as Done and the next step as **Next** in the status table.
- Record any **open decisions or unfinished work** in the log, so they are not lost between sessions.

## Project context

- **Requirements (source of truth):** `docs/srs/Hospital_Patient_Management_System_SRS_v2.1.pdf`
- **Initial research:** `docs/research/chatgpt-research-hms.md`
- **Build history:** `docs/implementation-log.md` — every completed step with what, why and how to verify. The status table at the top shows the next step.
- **Stack:** Django 5.2 LTS, Django REST Framework, PostgreSQL 17 (Docker), drf-spectacular (Swagger), django-environ. Later: JWT, Redis, Celery. Backend-first; the frontend is minimal.
- **Code quality and tests:** ruff (lint + format, double quotes), pytest + pytest-django (tests use `config.settings.test`), pre-commit runs ruff on every commit. Config in `backend/pyproject.toml` and `.pre-commit-config.yaml`. Every new feature comes with tests; `ruff check`, `ruff format --check` and `pytest` must pass before a commit.
- **Multi-tenancy:** two initial tenants (one USA hospital, one India hospital); the design must support more. Tenant isolation is built in from the start, before patient modules.
- **Code layout:** settings in `backend/config/settings/` (`base.py`, `local.py`, `production.py`, `test.py`); our apps in `backend/apps/`; secrets in `backend/.env` (never committed, template in `backend/.env.example`).

## Local environment rules

- PostgreSQL runs in Docker on **port 5435**, and the dev server runs on **port 8010**. Ports 5432–5434 and 8000 belong to other projects on this machine: never stop or change their containers.
- **Do not run `migrate` until the custom User model exists.** Django only allows switching to a custom user model before the first migration.
- Run Python commands with the project venv: `backend/.venv`.

## Git workflow

- **Every feature gets its own branch.** Never build a feature directly on `main`.
  - Name: `feature/step-<number>-<short-name>`, for example `feature/step-6-drf-health-check`, `feature/step-7-code-quality`.
  - Create it from an up-to-date `main`: `git switch main`, `git pull` (the repo is public, so pulling needs no login), then `git switch -c feature/step-<n>-<name>`.
  - If the **previous feature branch is not merged into `main` yet**, do not guess: ask the developer whether to merge it first or to branch from the previous feature branch.
  - Before switching branches, `git status` must be clean. If there are uncommitted changes, ask the developer what to do with them.
- `main` holds only finished, reviewed work. Feature branches are merged into `main` by the developer (pull request on GitHub, or locally when asked).
- **Do not commit or push until the developer explicitly says so.**
- Pushing is done by the developer, not by Claude: the GitHub logins saved on this machine belong to other accounts. Push from the terminal with `GIT_ASKPASS= git push ...` (username `prajakta-python`, token as the password).

## Documentation rule

At the end of every step, update:
- `docs/implementation-log.md` — a new section with goal, why, what we did, key concepts and how to verify, plus the status table at the top (finished step = Done, next step = Next) and the branch the step was built on.
- `README.md` — setup, commands, endpoints and structure, whenever they change.
- `CLAUDE.md` — only when a project-wide rule or fact changes (new port, new tool, new workflow rule).

These files are the hand-over between sessions: if it is not written there, the next session will not know it.
