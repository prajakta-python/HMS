# Implementation Log

A step-by-step record of how this project is built: **what** we did, **why** we did it, and **how to verify** it.
Read it top to bottom to understand how the project grew. Each step ends with its own Git commit, so `git log` follows the same order.

| Step | Topic | Status |
|---|---|---|
| 1 | Repository foundation (Git, `.gitignore`, README, docs) | Done |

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
