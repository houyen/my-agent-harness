---
name: skill-provenance
disable-model-invocation: true
description: "Record and verify provenance (source + sha256 checksum) for skills. Use when installing an external skill, asking where a skill came from, auditing its source or checksum, checking its supply chain, or detecting an unreported change. Run ~/.claude/skills/skill-provenance/scripts/skill-provenance.py. Invoke with /skill-provenance. Vietnamese triggers: 'cài skill từ ngoài', 'skill này từ đâu', 'audit nguồn skill', 'checksum skill'."
metadata:
  design-standard: "solid-what-how/1"
  contract-version: "1.0.0"
  loop: dev-loop
  requires:
    harness: ">=1.3.127"
    bin: [python3]
    scripts: [~/.claude/skills/skill-provenance/scripts/skill-provenance.py]
---

## Output language
Follow an explicit language request first, then the language of the conversation, and use English when no language context is available.


# Skill: skill-provenance

An origin and integrity ledger for each skill. Security scanners inspect vulnerabilities and secrets in skill content; this skill answers two separate supply-chain questions: **where did the skill come from**, and **was it changed without notice after installation**? The store is `fdk/skills.provenance.json` (source + record date + sha256 for every file in `skills/<name>/`). Verification recomputes checksums and compares them with the ledger: a mismatch is `MODIFIED`; an on-disk skill with no ledger entry is `UNTRACKED`.

## WHAT

### Purpose and context
- **Purpose:** answer two supply-chain questions for each skill — **where it came from** and **whether it was changed without notice after installation** — using `fdk/skills.provenance.json` (source + record date + sha256 for every file) and a command that recomputes checksums.
- **Trigger (when to use):**
  - After **installing or distilling a skill from an external source** (marketplace, another repository, or another project's session), run `record` to capture its source and checksum.
  - If you suspect a skill **changed outside the approved workflow**, run `check`.
  - When asked where a skill came from, or to audit its source, checksum, or supply chain.
  - When CI must block unknown skills or skills changed without a ledger update.
- **Non-goals:** do not scan skill content for vulnerabilities or secrets (use a security scanner such as `gitleaks` or `/security-review`); never guess a skill's source.

### Mental model
`skills/<name>/ (files on disk) → sha256 for each file → compare with fdk/skills.provenance.json → OK | MODIFIED (mismatch) | UNTRACKED (on disk, absent from ledger) | MISSING (in ledger, absent from disk)`. `record` writes or replaces a ledger entry; `check` reads and compares.

### Input and output contract
| | Field | Required? | Meaning |
|---|---|---|---|
| In | `<name>` or `--all` | required for `record` | skill to record |
| In | `--source` | required for `record` | real URL, `repo#ref`, or `local-authored` |
| In | `--ci` | no | `check` exits 1 when it finds MODIFIED/UNTRACKED |
| Out | entry in `fdk/skills.provenance.json` | after `record` | source + record date + sha256 |
| Out | status for each skill | after `check` | OK / MODIFIED / UNTRACKED / MISSING + exit code |

### Rules and capabilities
- RULE-01 (MUST): **Never invent a source.** `--source` must be a real URL/ref or `local-authored`; false provenance is worse than none.
- RULE-02 (MUST): **Run `record` after EVERY approved installation or change** — the ledger is the source of truth; CI is meant to block a changed skill that was not re-recorded.
- RULE-03 (MUST): **This does not replace security scanning** — it tracks provenance and integrity; it does not scan content for vulnerabilities or secrets.
- RULE-04 (MUST): `check --ci` treats MISSING (a removed skill) as non-failing; only MODIFIED/UNTRACKED block.
- RULE-05 (MUST): `fdk/skills.provenance.json` is a curated file — commit it with skill changes to prevent drift.
- Capabilities: read skill files and compute hashes; write the local provenance ledger. No network access.

### Failure boundaries
- If the skill's real source is unknown, **clarify** with the user; do not guess `--source`.
- If `check --ci` finds MODIFIED/UNTRACKED, it **fails** (exit 1); re-record an intentional change and investigate an unexplained one.
- Report MISSING, but do not block on it.

## HOW

### Main workflow
| Step | Type | Inputs | Action | Outputs/exit | Failure/next |
|---|---|---|---|---|---|
| W01 | effect | empty ledger | One-time backfill with `record --all --source local-authored` | complete ledger | ledger already exists → skip |
| W02 | effect | new skill + real source | `record <name> --source …` | ledger entry | unknown source → clarify |
| W03 | deterministic | ledger + disk | `check` (all skills or one) | OK/MODIFIED/UNTRACKED/MISSING | — |
| W04 | deterministic | ledger + disk | CI gate `check --ci` | exit 0/1 | MODIFIED/UNTRACKED → exit 1 |
| W05 | effect | intentionally changed skill | re-record with the existing source | new checksum | not re-recorded → W04 fails |

Detailed steps (authoritative procedure for W01–W05):

1. **One-time backfill** (if the ledger is empty) — record every existing skill as locally authored:
   ```bash
   python3 ~/.claude/skills/skill-provenance/scripts/skill-provenance.py record --all --source local-authored
   ```
2. **When installing or adding a skill** — record its real source (URL, `repo#ref`, or `local-authored`):
   ```bash
   python3 ~/.claude/skills/skill-provenance/scripts/skill-provenance.py record <name> --source "https://github.com/<owner>/<repo>#<ref>"
   ```
3. **Check integrity** at any time (prints OK / MODIFIED / UNTRACKED / MISSING):
   ```bash
   python3 ~/.claude/skills/skill-provenance/scripts/skill-provenance.py check          # all skills
   python3 ~/.claude/skills/skill-provenance/scripts/skill-provenance.py check <name>   # one skill
   ```
4. **CI gate** — exits 1 if it finds MODIFIED or UNTRACKED (wired in `.github/workflows/skills-sync.yml`):
   ```bash
   python3 ~/.claude/skills/skill-provenance/scripts/skill-provenance.py check --ci
   ```
5. After **intentionally changing** a skill, rerun `record <name> --source <existing-source>` to update its checksum. Otherwise, `check --ci` reports MODIFIED, as every change must be recorded.


### Branches
| ID | Kind | Guard | Behavior | Skip / failure | Rejoin |
|---|---|---|---|---|---|
| B01 | conditional_required | ledger empty | backfill W01 | ledger exists → skip | W03 |
| B02 | recovery | `check` reports MODIFIED | intentional change → re-record in W05; unknown change → investigate as unauthorized | — | W03 |
| B03 | recovery | `check` reports UNTRACKED | valid new skill → record in W02 with real source | source unknown → clarify | W03 |

### Validation and stopping
Validation is deterministic: checksums and the exit code from `skill-provenance.py`. Human judgment is needed to confirm that `--source` is genuine. Stop when `check` reports OK for all entries (MISSING is acceptable).

### Examples
- **Positive:** after installing a skill from `https://github.com/acme/skills#v1.2`, run `python3 ~/.claude/skills/skill-provenance/scripts/skill-provenance.py record foo --source "https://github.com/acme/skills#v1.2"`; then `check foo` reports OK.
- **Boundary/failure:** editing `skills/foo/SKILL.md` without re-recording makes `check --ci` report MODIFIED foo and exit 1. If the user asks where "foo" came from and nobody knows, do not guess `--source`; ask for clarification.
