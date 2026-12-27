@RTK.md

# Skills
- Before your first tool call, check the available skills list. If a skill's description matches the request, call the Skill tool with it first, even when the task looks easy to do directly. If none matches, continue without a skill.

# Git Security & Secret Protection Protocol
- Do not stage or commit `.env*`, `*.pem`, `*.key`, `*token*`, `*credential*`, `service-account*.json`, `agy-profiles.conf`, `agents.json`, `service.json`, `*.sqlite3`, or API keys/bot tokens, because a pushed secret has to be treated as leaked.
- Stage specific files with `git add <file>`, not `git add .`, `git add -A`, or `git commit -a`, because those sweep in unrelated or secret files.
- Do not bypass git hooks (`git commit --no-verify`, `git push --no-verify`), because they run the secret and hygiene checks.
- Public-repo hygiene (3 rules): (1) no hardcoded `/Users/<name>`, `/home/<name>`, `C:\Users\<name>` paths, real emails, or company/internal project names (use `$HOME`, `/Users/example/...`, noreply/placeholder); (2) no local config/state/audit files committed; (3) keep internal company skills/rules out of public repos (`--private DIR`).
- Check `git status` and `git diff --cached --stat` before committing; run `python3 bin/public-hygiene-check.py --mode staged` (pre-commit) and `--mode push` + `gitleaks detect --no-banner --redact` (pre-push) when available.

# Browser
- Never type passwords or 2FA codes into pages for the user; leave login steps to them.
- Follow the browser rule of the repository you work in (harness rule R22 when it is enabled).
