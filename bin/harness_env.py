#!/usr/bin/env python3
"""Environment scrubbing helper for isolated agent, script, and eval subprocesses.

Idea distilled from google-research/harness2 (config.py::SCRUB_ENV / scrub_env):
before spawning a helper script, worker, or eval subprocess, strip unrelated host,
cloud, and provider credentials so a subprocess only receives the keys it needs.

Library usage:
    from harness_env import scrub_env, provider_keys
    env = scrub_env(keep=provider_keys("anthropic"))

CLI usage:
    harness_env.py --check [--keep VAR ...] [--provider NAME ...]
    harness_env.py [--keep VAR ...] [--provider NAME ...] -- <cmd> [args...]
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from collections.abc import Iterable, Mapping

SCRUB_ENV = frozenset(
    {
        "ANTHROPIC_API_KEY",
        "ANTHROPIC_AUTH_TOKEN",
        "ANTHROPIC_BASE_URL",
        "ANTHROPIC_BEDROCK_BASE_URL",
        "CLAUDE_CODE_USE_BEDROCK",
        "OPENAI_API_KEY",
        "GEMINI_API_KEY",
        "GOOGLE_API_KEY",
        "GOOGLE_GENERATIVE_AI_API_KEY",
        "GITHUB_TOKEN",
        "GH_TOKEN",
        "GITLAB_TOKEN",
        "NPM_TOKEN",
        "SLACK_BOT_TOKEN",
        "SLACK_WEBHOOK_URL",
        "JIRA_API_TOKEN",
        "AWS_ACCESS_KEY_ID",
        "AWS_SECRET_ACCESS_KEY",
        "AWS_SESSION_TOKEN",
        "AWS_BEARER_TOKEN_BEDROCK",
        "FIRECRAWL_API_KEY",
        "JINA_API_KEY",
    }
)

SENSITIVE_SUFFIXES = (
    "_API_KEY",
    "_ACCESS_KEY",
    "_SECRET_KEY",
    "_AUTH_TOKEN",
    "_BOT_TOKEN",
    "_PRIVATE_KEY",
    "_WEBHOOK_URL",
)

PROVIDER_KEYS: dict[str, tuple[str, ...]] = {
    "openai": ("OPENAI_API_KEY",),
    "anthropic": ("ANTHROPIC_API_KEY", "ANTHROPIC_BASE_URL"),
    "google": ("GOOGLE_API_KEY", "GOOGLE_GENERATIVE_AI_API_KEY", "GEMINI_API_KEY"),
    "bedrock": (
        "AWS_ACCESS_KEY_ID",
        "AWS_SECRET_ACCESS_KEY",
        "AWS_SESSION_TOKEN",
        "AWS_BEARER_TOKEN_BEDROCK",
    ),
    "amazon-bedrock": (
        "AWS_ACCESS_KEY_ID",
        "AWS_SECRET_ACCESS_KEY",
        "AWS_SESSION_TOKEN",
        "AWS_BEARER_TOKEN_BEDROCK",
    ),
    "firecrawl": ("FIRECRAWL_API_KEY",),
    "jina": ("JINA_API_KEY",),
}


def provider_keys(provider_or_model: str) -> tuple[str, ...]:
    """Return the scrubbed env keys needed by a provider name or `provider/model` id."""
    key = (provider_or_model or "").strip().lower().split("/", 1)[0]
    return PROVIDER_KEYS.get(key, ())


def is_sensitive_name(name: str, *, scrub_suffixes: bool = True) -> bool:
    """True when an env var name should be stripped by default."""
    if name in SCRUB_ENV:
        return True
    if scrub_suffixes:
        upper = name.upper()
        return any(upper.endswith(suffix) for suffix in SENSITIVE_SUFFIXES)
    return False


def scrub_env(
    base_env: Mapping[str, str] | None = None,
    *,
    keep: Iterable[str] = (),
    scrub_suffixes: bool = True,
) -> dict[str, str]:
    """Return a copy of `base_env` (default `os.environ`) with sensitive keys removed.

    Never mutates `base_env`. Names listed in `keep` are always preserved.
    """
    src = os.environ if base_env is None else base_env
    keep_set = set(keep)
    return {
        k: v
        for k, v in src.items()
        if k in keep_set or not is_sensitive_name(k, scrub_suffixes=scrub_suffixes)
    }


def dropped_keys(
    base_env: Mapping[str, str] | None = None,
    *,
    keep: Iterable[str] = (),
    scrub_suffixes: bool = True,
) -> list[str]:
    """Sorted list of variable NAMES that `scrub_env` would strip (never returns values)."""
    src = os.environ if base_env is None else base_env
    keep_set = set(keep)
    return sorted(
        k
        for k in src
        if k not in keep_set and is_sensitive_name(k, scrub_suffixes=scrub_suffixes)
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--keep", action="append", default=[], help="giữ lại biến môi trường này")
    parser.add_argument(
        "--provider",
        action="append",
        default=[],
        help="giữ lại các key cần cho provider (hoặc dạng provider/model)",
    )
    parser.add_argument(
        "--no-suffix-scrub",
        action="store_true",
        help="chỉ lột danh sách SCRUB_ENV cố định, không lột theo hậu tố *_API_KEY / *_SECRET_KEY",
    )
    parser.add_argument("--check", action="store_true", help="in tên các biến sẽ bị lột (không in giá trị)")
    parser.add_argument("--json", action="store_true", help="in JSON (dùng với --check)")
    parser.add_argument("command", nargs=argparse.REMAINDER, help="lệnh chạy sau `--`")
    args = parser.parse_args(argv)

    keep = set(args.keep)
    for prov in args.provider:
        keep.update(provider_keys(prov))
    scrub_suffixes = not args.no_suffix_scrub

    cmd = list(args.command)
    if cmd and cmd[0] == "--":
        cmd = cmd[1:]

    if args.check or not cmd:
        dropped = dropped_keys(os.environ, keep=keep, scrub_suffixes=scrub_suffixes)
        kept = sorted(k for k in keep if k in os.environ)
        if args.json:
            print(json.dumps({"dropped": dropped, "kept": kept}, ensure_ascii=False, indent=2))
        else:
            print(f"dropped ({len(dropped)}): {', '.join(dropped) or '(none)'}")
            if kept:
                print(f"kept ({len(kept)}): {', '.join(kept)}")
        return 0

    clean = scrub_env(os.environ, keep=keep, scrub_suffixes=scrub_suffixes)
    completed = subprocess.run(cmd, env=clean)
    return completed.returncode


if __name__ == "__main__":
    raise SystemExit(main())
