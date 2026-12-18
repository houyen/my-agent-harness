#!/usr/bin/env python3
"""Reusable public-repository hygiene gate (staged, tracked, and pre-push).

Checks:
  (a) Hardcoded user home paths (/Users/<name>, /home/<name>, C:\\Users\\<name>),
      allowing explicit placeholders (/Users/example/...) and CI (/home/runner/work).
  (b) Real email addresses outside standard noreply / RFC-reserved placeholder domains,
      ignoring SSH URLs (git@host:path, ssh://) and retina image names (@2x.png).
  (c) Forbidden local config/key filenames (agy-profiles.conf, agents.json,
      .env*, *.pem, *.key, service.json, *.sqlite3, .DS_Store, SSH keys).
  (d) Optional local keyword denylist at ~/.config/public-repo-denylist.txt
      (or $PUBLIC_REPO_DENYLIST); matched terms are always redacted in output.
  (e) In --mode push: scans the full git tree at push tip commit(s), every added or
      modified file and commit metadata in the push commit range (never uncommitted
      working tree), and runs gitleaks (if installed on PATH).

Python standard library only.
"""
from __future__ import annotations

import argparse
import codecs
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path, PurePosixPath

ZERO_SHA = "0" * 40
REDACTED_PLACEHOLDER = "<redacted-by-denylist>"

# Assembled without literal home prefixes so this file never triggers itself.
HOME_PATH_RE = re.compile(
    r"(?<![A-Za-z0-9_.$}-])(?<![A-Za-z]:)(?:/" + r"Users|/" + r"home)/([A-Za-z0-9._-]+)"
)
WIN_PATH_RE = re.compile(
    r"(?<![A-Za-z0-9_])[A-Za-z]:(?:\\{1,2}|/)" + r"Users(?:\\{1,2}|/)([A-Za-z0-9._-]+)",
    re.IGNORECASE,
)
ALLOWED_USERNAMES = frozenset({
    "example",
    "example-user",
    "placeholder",
    "your-user",
    "your_user",
})
ALLOWED_CI_HOME_PREFIX_RE = re.compile(
    r"^/" + r"home/runner/work(?:/|$|[^A-Za-z0-9._-])"
)

EMAIL_RE = re.compile(
    r"(?<![A-Za-z0-9._%+-])([A-Za-z0-9._%+-]+)@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})(?![A-Za-z0-9.-])"
)
URL_USERINFO_PREFIX_RE = re.compile(
    r"(?:[A-Za-z][A-Za-z0-9+.-]*://[^\s/@]*:$|(?:ssh|git\+ssh)://[^\s/@]*$)"
)
SCP_SSH_SUFFIX_RE = re.compile(r"^:[^\s\"'<>`)\]]")
RETINA_ASSET_DOMAIN_RE = re.compile(
    r"^\d+(?:\.\d+)?x\.(?:png|jpe?g|gif|webp|svg|avif|ico|bmp|tiff?|heic)$",
    re.IGNORECASE,
)

ALLOWED_EXACT_EMAILS = frozenset({
    "noreply@github.com",
    "noreply@anthropic.com",
    "noreply@openai.com",
    "noreply@google.com",
})
ALLOWED_EMAIL_DOMAINS = frozenset({
    "example.com",
    "example.org",
    "example.net",
    "users.noreply.github.com",
    "users.noreply.gitlab.com",
})
ALLOWED_EMAIL_SUFFIXES = (
    ".invalid",
    ".example",
    ".test",
    ".localhost",
    ".example.com",
    ".example.org",
    ".example.net",
    ".users.noreply.github.com",
    ".users.noreply.gitlab.com",
)

FORBIDDEN_EXACT_NAMES = frozenset({
    "agy-profiles.conf",
    "agents.json",
    "service.json",
    ".ds_store",
})
FORBIDDEN_SUFFIXES = (
    ".pem",
    ".key",
    ".sqlite3",
    ".pkcs12",
    ".pfx",
    ".p12",
    ".jks",
    ".keystore",
)
SAFE_ENV_SUFFIXES = (
    ".example",
    ".sample",
    ".template",
    ".dist",
    ".schema",
)
SSH_KEY_BASES = ("id_rsa", "id_ed25519", "id_ecdsa", "id_dsa")


def _run_git(repo: Path, args: list[str], check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=check,
    )


def _git_bytes(repo: Path, args: list[str]) -> bytes | None:
    res = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        check=False,
    )
    if res.returncode != 0:
        return None
    return res.stdout


def resolve_repo(repo_arg: str) -> Path:
    candidate = Path(repo_arg).resolve()
    res = _run_git(candidate, ["rev-parse", "--show-toplevel"], check=False)
    if res.returncode == 0 and res.stdout.strip():
        return Path(res.stdout.strip()).resolve()
    return candidate


def load_denylist() -> list[str]:
    override = os.environ.get("PUBLIC_REPO_DENYLIST", "").strip()
    path = Path(override).expanduser() if override else Path.home() / ".config" / "public-repo-denylist.txt"
    if not path.is_file():
        return []
    terms: list[str] = []
    for raw_line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        terms.append(line)
    return terms


def _compile_denylist_redactor(denylist_lower: list[str]) -> re.Pattern[str] | None:
    terms = sorted({t for t in denylist_lower if t}, key=len, reverse=True)
    if not terms:
        return None
    return re.compile("|".join(re.escape(t) for t in terms), re.IGNORECASE)


def _redact_denylist(text: str, redactor: re.Pattern[str] | None) -> str:
    if redactor is None or not text:
        return text
    return redactor.sub(REDACTED_PLACEHOLDER, text)


def _redact_all(items: list[str], redactor: re.Pattern[str] | None) -> list[str]:
    if redactor is None:
        return items
    return [_redact_denylist(item, redactor) for item in items]


def is_allowed_email_domain(domain: str) -> bool:
    lowered = domain.lower().strip()
    return lowered in ALLOWED_EMAIL_DOMAINS or lowered.endswith(ALLOWED_EMAIL_SUFFIXES)


def is_allowed_email(address: str) -> bool:
    lowered = address.lower().strip()
    if "@" not in lowered:
        return False
    if lowered in ALLOWED_EXACT_EMAILS:
        return True
    _, _, domain = lowered.rpartition("@")
    return is_allowed_email_domain(domain)


def check_forbidden_filename(rel_path: str) -> str | None:
    name = PurePosixPath(rel_path).name
    lowered = name.lower()
    if lowered in FORBIDDEN_EXACT_NAMES:
        return f"{rel_path}: forbidden local config/metadata file ({name})"
    if lowered == ".env" or lowered.startswith(".env."):
        if not lowered.endswith(SAFE_ENV_SUFFIXES):
            return f"{rel_path}: forbidden local environment file ({name})"
    if lowered.endswith(FORBIDDEN_SUFFIXES):
        return f"{rel_path}: forbidden key/database file ({name})"
    for ssh_base in SSH_KEY_BASES:
        if (lowered == ssh_base or lowered.startswith(f"{ssh_base}.")) and not lowered.endswith(".pub"):
            return f"{rel_path}: forbidden SSH private key file ({name})"
    return None


def scan_path_denylist(rel_path: str, denylist_lower: list[str], prefix: str = "") -> list[str]:
    violations: list[str] = []
    rel_lower = rel_path.lower()
    for idx, term in enumerate(denylist_lower, 1):
        if term in rel_lower:
            violations.append(f"{prefix}{rel_path}: path matched local denylist entry #{idx} (redacted)")
    return violations


def scan_text(rel_path: str, text: str, denylist_lower: list[str]) -> list[str]:
    violations: list[str] = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for match in HOME_PATH_RE.finditer(line):
            if ALLOWED_CI_HOME_PREFIX_RE.match(line[match.start():]):
                continue
            user = match.group(1)
            if user.lower() not in ALLOWED_USERNAMES:
                violations.append(
                    f"{rel_path}:{lineno}: hardcoded home path with username ({match.group(0)})"
                )
        for match in WIN_PATH_RE.finditer(line):
            user = match.group(1)
            if user.lower() not in ALLOWED_USERNAMES:
                violations.append(
                    f"{rel_path}:{lineno}: hardcoded Windows user path ({match.group(0)})"
                )
        for match in EMAIL_RE.finditer(line):
            prefix = line[: match.start()]
            suffix = line[match.end():]
            if URL_USERINFO_PREFIX_RE.search(prefix) or SCP_SSH_SUFFIX_RE.match(suffix):
                continue
            domain = match.group(2)
            if RETINA_ASSET_DOMAIN_RE.match(domain):
                continue
            full_email = f"{match.group(1)}@{domain}"
            if not is_allowed_email(full_email):
                violations.append(
                    f"{rel_path}:{lineno}: non-placeholder email domain ({domain})"
                )
        if denylist_lower:
            line_lower = line.lower()
            for idx, term in enumerate(denylist_lower, 1):
                if term in line_lower:
                    violations.append(
                        f"{rel_path}:{lineno}: content matched local denylist entry #{idx} (redacted)"
                    )
    return violations


def _decode_text(raw: bytes) -> str | None:
    if raw.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)) and not raw.startswith(codecs.BOM_UTF32_LE):
        try:
            decoded = raw.decode("utf-16")
        except UnicodeDecodeError:
            return None
        return None if "\x00" in decoded else decoded
    if b"\x00" in raw:
        return None
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None


def _scan_blob(rel: str, raw: bytes | None, denylist_lower: list[str], prefix: str = "") -> list[str]:
    violations: list[str] = []
    bad_name = check_forbidden_filename(rel)
    if bad_name:
        violations.append(f"{prefix}{bad_name}")
    violations.extend(scan_path_denylist(rel, denylist_lower, prefix=prefix))
    if raw is not None:
        text = _decode_text(raw)
        if text is not None:
            violations.extend(scan_text(f"{prefix}{rel}", text, denylist_lower))
    return violations


def collect_staged_files(repo: Path) -> list[str]:
    res = _run_git(repo, ["diff", "--cached", "--name-only", "-z", "--diff-filter=ACMR"])
    return [p for p in res.stdout.split("\0") if p]


def collect_tracked_files(repo: Path) -> list[str]:
    res = _run_git(repo, ["ls-files", "-z"])
    return [p for p in res.stdout.split("\0") if p]


def check_staged(repo: Path, denylist_lower: list[str]) -> list[str]:
    redactor = _compile_denylist_redactor(denylist_lower)
    violations: list[str] = []
    for rel in collect_staged_files(repo):
        raw = _git_bytes(repo, ["show", f":{rel}"])
        violations.extend(_scan_blob(rel, raw, denylist_lower))
    return _redact_all(violations, redactor)


def check_tracked(repo: Path, denylist_lower: list[str]) -> list[str]:
    redactor = _compile_denylist_redactor(denylist_lower)
    violations: list[str] = []
    for rel in collect_tracked_files(repo):
        path = repo / rel
        if not path.is_file():
            continue
        violations.extend(_scan_blob(rel, path.read_bytes(), denylist_lower))
    return _redact_all(violations, redactor)


def _has_any_remotes(repo: Path) -> bool:
    res = _run_git(repo, ["for-each-ref", "--format=%(refname)", "refs/remotes"], check=False)
    return bool(res.returncode == 0 and res.stdout.strip())


def _is_valid_commit(repo: Path, sha: str) -> bool:
    res = _run_git(repo, ["cat-file", "-e", f"{sha}^{{commit}}"], check=False)
    return res.returncode == 0


def _resolve_push_scope(repo: Path, stdin_text: str) -> tuple[list[str], list[str], list[str]]:
    """Return (commit_shas_to_scan, tip_shas_to_scan, range_errors)."""
    commits: list[str] = []
    seen_commits: set[str] = set()
    tip_shas: list[str] = []
    seen_tips: set[str] = set()
    errors: list[str] = []

    if stdin_text.strip():
        has_remotes = _has_any_remotes(repo)
        for line in stdin_text.splitlines():
            stripped = line.strip()
            if not stripped:
                continue
            parts = stripped.split()
            if len(parts) != 4:
                errors.append(f"push range error: malformed pre-push ref line ({len(parts)} fields)")
                continue
            local_ref, local_sha, _remote_ref, remote_sha = parts
            if local_sha == ZERO_SHA:
                continue
            if not _is_valid_commit(repo, local_sha):
                errors.append(f"push range error: local ref {local_ref} ({local_sha[:8]}) is not a valid commit")
                continue
            if local_sha not in seen_tips:
                seen_tips.add(local_sha)
                tip_shas.append(local_sha)

            if remote_sha == ZERO_SHA:
                rev_args = ["rev-list", local_sha] + (["--not", "--remotes"] if has_remotes else [])
                res = _run_git(repo, rev_args, check=False)
                if res.returncode != 0:
                    errors.append(
                        f"push range error: failed to resolve commits for new ref {local_ref} ({local_sha[:8]})"
                    )
                    continue
            else:
                res = _run_git(repo, ["rev-list", f"{remote_sha}..{local_sha}"], check=False)
                if res.returncode != 0:
                    # Remote SHA is absent locally (e.g. shallow/unfetched): fail-safe via --not --remotes.
                    fallback_args = ["rev-list", local_sha] + (["--not", "--remotes"] if has_remotes else [])
                    res = _run_git(repo, fallback_args, check=False)
                    if res.returncode != 0:
                        errors.append(
                            f"push range error: remote {remote_sha[:8]} unavailable locally and fallback failed "
                            f"for {local_ref} ({local_sha[:8]})"
                        )
                        continue
            for sha in res.stdout.splitlines():
                sha = sha.strip()
                if sha and sha not in seen_commits:
                    seen_commits.add(sha)
                    commits.append(sha)
        return commits, tip_shas, errors

    head_res = _run_git(repo, ["rev-parse", "--verify", "--quiet", "HEAD"], check=False)
    if head_res.returncode != 0 or not head_res.stdout.strip():
        return [], [], []
    head_sha = head_res.stdout.strip()
    tip_shas.append(head_sha)
    commits, range_err = _default_unpushed_commits(repo)
    if range_err:
        errors.append(range_err)
    return commits, tip_shas, errors


def _default_unpushed_commits(repo: Path) -> tuple[list[str], str | None]:
    upstream = _run_git(repo, ["rev-parse", "--verify", "--quiet", "@{u}"], check=False)
    if upstream.returncode == 0 and upstream.stdout.strip():
        res = _run_git(repo, ["rev-list", "@{u}..HEAD"], check=False)
        if res.returncode == 0:
            return [s.strip() for s in res.stdout.splitlines() if s.strip()], None
    rev_args = ["rev-list", "HEAD"] + (["--not", "--remotes"] if _has_any_remotes(repo) else [])
    res = _run_git(repo, rev_args, check=False)
    if res.returncode != 0:
        return [], "push range error: failed to list unpushed commits from HEAD"
    return [s.strip() for s in res.stdout.splitlines() if s.strip()], None


def _list_tree_blobs(repo: Path, tree_ish: str) -> list[tuple[str, str]] | None:
    raw = _git_bytes(repo, ["ls-tree", "-r", "-z", tree_ish])
    if raw is None:
        return None
    blobs: list[tuple[str, str]] = []
    for entry in raw.split(b"\x00"):
        if not entry or b"\t" not in entry:
            continue
        meta_bytes, path_bytes = entry.split(b"\t", 1)
        meta_parts = meta_bytes.decode("ascii", errors="replace").split()
        if len(meta_parts) != 3:
            continue
        mode, obj_type, obj_sha = meta_parts
        if obj_type != "blob" or mode == "160000":
            continue
        blobs.append((path_bytes.decode("utf-8", errors="replace"), obj_sha))
    return blobs


def _list_commit_blobs(repo: Path, commit_sha: str) -> list[tuple[str, str]] | None:
    raw = _git_bytes(
        repo,
        ["diff-tree", "--no-renames", "-m", "--root", "--no-commit-id", "-r", "-z", "--diff-filter=ACM", commit_sha],
    )
    if raw is None:
        return None
    tokens = raw.split(b"\x00")
    blobs: list[tuple[str, str]] = []
    i = 0
    while i + 1 < len(tokens):
        meta = tokens[i]
        if not meta:
            i += 1
            continue
        path_bytes = tokens[i + 1]
        i += 2
        parts = meta.decode("ascii", errors="replace").lstrip(":").split()
        if len(parts) < 5:
            continue
        _mode_src, mode_dst, _sha_src, sha_dst, _status = parts[:5]
        if mode_dst == "160000" or sha_dst == ZERO_SHA:
            continue
        blobs.append((path_bytes.decode("utf-8", errors="replace"), sha_dst))
    return blobs


def check_push_commits(
    repo: Path,
    commits: list[str],
    tip_shas: list[str],
    range_errors: list[str],
    denylist_lower: list[str],
) -> list[str]:
    violations: list[str] = list(range_errors)
    scanned_blobs: set[tuple[str, str]] = set()

    # 1. Scan full git tree snapshot at every pushed tip commit (never working tree).
    for tip_sha in tip_shas:
        tree_blobs = _list_tree_blobs(repo, tip_sha)
        if tree_blobs is None:
            violations.append(f"commit {tip_sha[:8]}: failed to inspect git tree snapshot")
            continue
        for rel, obj_sha in tree_blobs:
            if (rel, obj_sha) in scanned_blobs:
                continue
            scanned_blobs.add((rel, obj_sha))
            raw = _git_bytes(repo, ["cat-file", "blob", obj_sha])
            if raw is None:
                violations.append(f"{rel}: failed to read git blob {obj_sha[:8]} at {tip_sha[:8]}")
                continue
            violations.extend(_scan_blob(rel, raw, denylist_lower))

    # 2. Scan commit metadata + every added/modified file across all commits in push range
    #    (catches leaks introduced and later deleted within the same push range).
    for sha in commits:
        meta = _run_git(repo, ["log", "-1", "--format=%ae%x09%ce", sha], check=False)
        if meta.returncode != 0 or "\t" not in meta.stdout:
            violations.append(f"commit {sha[:8]}: failed to read author/committer metadata")
        else:
            author_email, committer_email = [p.strip() for p in meta.stdout.rstrip("\n").split("\t", 1)]
            if not is_allowed_email(author_email):
                violations.append(
                    f"commit {sha[:8]}: author email is not noreply/placeholder ({author_email})"
                )
            if not is_allowed_email(committer_email):
                violations.append(
                    f"commit {sha[:8]}: committer email is not noreply/placeholder ({committer_email})"
                )
        msg_res = _run_git(repo, ["log", "-1", "--format=%B", sha], check=False)
        if msg_res.returncode == 0 and msg_res.stdout:
            violations.extend(scan_text(f"commit:{sha[:8]}", msg_res.stdout, denylist_lower))

        commit_blobs = _list_commit_blobs(repo, sha)
        if commit_blobs is None:
            violations.append(f"commit {sha[:8]}: failed to inspect commit diff-tree")
            continue
        for rel, obj_sha in commit_blobs:
            if (rel, obj_sha) in scanned_blobs:
                continue
            scanned_blobs.add((rel, obj_sha))
            raw = _git_bytes(repo, ["cat-file", "blob", obj_sha])
            if raw is None:
                violations.append(f"commit:{sha[:8]}:{rel}: failed to read git blob {obj_sha[:8]}")
                continue
            violations.extend(_scan_blob(rel, raw, denylist_lower, prefix=f"commit:{sha[:8]}:"))

    return violations


def run_gitleaks(repo: Path) -> list[str]:
    if not shutil.which("gitleaks"):
        return []
    res = subprocess.run(
        ["gitleaks", "detect", "--source", str(repo), "--no-banner", "--redact"],
        cwd=str(repo),
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode == 0:
        return []
    detail = (res.stderr or res.stdout or "").strip().splitlines()
    tail = detail[-1] if detail else f"exit code {res.returncode}"
    return [f"gitleaks: detected secret/leak ({tail})"]


def check_push(repo: Path, stdin_text: str, denylist_lower: list[str]) -> list[str]:
    redactor = _compile_denylist_redactor(denylist_lower)
    commits, tip_shas, range_errors = _resolve_push_scope(repo, stdin_text)
    violations = check_push_commits(repo, commits, tip_shas, range_errors, denylist_lower)
    violations.extend(run_gitleaks(repo))
    return _redact_all(violations, redactor)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--mode",
        choices=("staged", "tracked", "push"),
        default="tracked",
        help="Check mode: staged (index), tracked (git ls-files), or push (tip tree + push commits + gitleaks).",
    )
    parser.add_argument("--repo", default=".", help="Path inside target git repository (default: current directory).")
    parser.add_argument("--json", action="store_true", help="Emit JSON summary.")
    args = parser.parse_args(argv)

    repo = resolve_repo(args.repo)
    denylist_lower = [t.lower() for t in load_denylist()]
    redactor = _compile_denylist_redactor(denylist_lower)

    if args.mode == "staged":
        violations = check_staged(repo, denylist_lower)
    elif args.mode == "tracked":
        violations = check_tracked(repo, denylist_lower)
    else:
        stdin_text = "" if sys.stdin.isatty() else sys.stdin.read()
        violations = check_push(repo, stdin_text, denylist_lower)

    if args.json:
        print(json.dumps({
            "mode": args.mode,
            "repo": _redact_denylist(str(repo), redactor),
            "ok": not violations,
            "violations": violations,
        }, ensure_ascii=False, indent=2))
    else:
        if violations:
            print(f"[public-hygiene] FAIL ({args.mode}, {len(violations)} issue(s)):", file=sys.stderr)
            for item in violations:
                print(f"  - {item}", file=sys.stderr)
        else:
            print(f"[public-hygiene] PASS ({args.mode}): clean")
    return 1 if violations else 0


if __name__ == "__main__":
    raise SystemExit(main())
