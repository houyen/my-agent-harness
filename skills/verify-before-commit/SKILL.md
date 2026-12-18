---
name: verify-before-commit
description: "Pre-commit gate: run the repo checks (verify/typecheck/lint/tests), inspect staging (no secrets and no git add -A), and make the commit message explain why. Use immediately before creating a git commit, or when the user says \"commit\", \"verify before commit\", \"verify trước commit\", or /verify-before-commit."
metadata:
  design-standard: "solid-what-how/1"
  contract-version: "2.0.0-personal"
  origin: "rheinmir/setup verify-before-commit 1.0.0, adapted 2026-11-27; removed llmwiki promote/task lifecycle"
---

## Output language
Follow an explicit language request first, then the language of the conversation, and use English when no language context is available.


# Skill: verify-before-commit

## WHAT
- **Purpose:** prevent committing unverified changes, secrets, or files owned by another person/session.
- **Non-goals:** do not implement features; do not push unless requested; do not skip steps because a change is "small."

## HOW
1. **Find the repository gate** in this order; use the first available:
   1. The gate command specified in `CLAUDE.md`/`AGENTS.md` (for example, `pnpm verify`).
   2. A `verify`/`check`/`test`/`typecheck`/`lint` script in `package.json` (using the package manager indicated by the lockfile).
   3. A `check`/`test` Makefile target; `go build ./... && go vet ./... && go test ./...`; `pytest`; or `cargo test`.
   If no gate exists, say "the repository has no gate" and run any available checks (typecheck/lint); do not silently skip verification.
2. **Run the gate.** If it fails, fix the cause and rerun; do not commit while it is failing. Never use `--no-verify`.
3. **Smoke-test** changes to a main flow by running its golden path (sample CLI command, server endpoint, or UI check with `playwright-verify`). Passing tests do not replace a smoke test for behavior changes.
4. **Review staging & public-repo hygiene:**
   - `git branch --show-current` — confirm the branch; create a feature branch if the repository requires one and you are on its default branch.
   - `git status` — leave unfamiliar modified or untracked files from another session untouched.
   - Stage specific files with `git add <file>`. Never use `git add .`, `git add -A`, or `git commit -a`.
   - Never stage `.env*`, `*.pem`, `*.key`, `*token*`, `*credential*`, `service-account*.json`, `agy-profiles.conf`, `agents.json`, `service.json`, `*.sqlite3`, or API keys.
   - **Public-repo hygiene (default unless repo is explicitly private):** verify staged diff and files follow the 3 rules:
     1. No hardcoded username paths (`/Users/<name>`, `/home/<name>`, `C:\Users\<name>` — use `$HOME` or `/Users/example/...`), real personal/company emails (use noreply or `.invalid`/`.example`), or company/internal project names.
     2. No local config/state/backup/audit files committed.
     3. No company/internal skills or rules merged into a public repo (keep them local or in `--private DIR`).
   - Run `python3 bin/public-hygiene-check.py --mode staged` if present before committing, and `python3 bin/public-hygiene-check.py --mode push` (plus `gitleaks detect --no-banner --redact` and commit noreply email check) before pushing.
   - Run `git diff --cached --stat` before committing.
5. **Commit message:** explain *why* the change was made instead of restating the diff. Follow repository conventions (language, Conventional Commits, required trailers). Use `caveman-commit` to draft it when available.
6. **Report the result:** include the commit hash and the gate run and its result. State which steps you skipped and why.

## Failure boundaries
- A failing gate → blocked; do not commit.
- A secret in the diff → stop, notify the user, and do not commit.
- A pre-commit hook rejection → fix the cause; do not bypass the hook.
