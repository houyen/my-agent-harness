#!/usr/bin/env python3
"""Run a pinned Archify checkout without a browser, update checks, or side files.

Archify (https://github.com/tt-a1i/archify, Apache-2.0) is not bundled. `setup` fetches one exact
commit into the user data directory; it is the only command that uses the network.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

UPSTREAM = "https://github.com/tt-a1i/archify"
VERSION = "3.4.0"
COMMIT = "50e924bcff4a9c89feb831b3ba94539e9cd84f72"  # tag v3.4.0
TYPES = ("architecture", "workflow", "sequence", "dataflow", "lifecycle",
         "erd", "class", "tree", "timeline", "waterfall")
TIMEOUT = 60
HOME_PATH = re.compile(r"(?:/Users/|/home/|[A-Za-z]:\\+Users\\+)[^/\\\s\"]+")


class Problem(Exception):
    pass


def data_dir() -> Path:
    override = os.environ.get("ARCHIFY_LOCAL_HOME")
    if override:
        return Path(override).expanduser()
    base = os.environ.get("XDG_DATA_HOME") or "~/.local/share"
    return Path(base).expanduser() / "archify-local"


def checkout() -> Path:
    return data_dir() / COMMIT


def git(*args: str, cwd: Path | None = None) -> str:
    try:
        done = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, timeout=TIMEOUT * 5)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise Problem(f"git {args[0]} failed: {error}") from error
    if done.returncode:
        raise Problem(f"git {args[0]} failed: {done.stderr.strip()[-400:]}")
    return done.stdout.strip()


def verify(root: Path) -> None:
    """The checkout must be the pinned commit with no edited tracked file."""
    if not (root / ".git").is_dir():
        raise Problem("Archify is not installed. Ask the user, then run: archify_local.py setup")
    head = git("rev-parse", "HEAD", cwd=root)
    if head != COMMIT:
        raise Problem(f"checkout is at {head}, expected {COMMIT}")
    if git("status", "--porcelain", "--untracked-files=no", cwd=root):
        raise Problem(f"tracked files were changed in {root}")


def setup(source: str) -> None:
    root = checkout()
    if root.exists():
        verify(root)
        print(f"already installed: Archify {VERSION} at {root}")
        return
    data_dir().mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".setup-", dir=data_dir()))
    try:
        git("init", "-q", cwd=staging)
        git("fetch", "-q", "--depth", "1", source, COMMIT, cwd=staging)
        git("-c", "advice.detachedHead=false", "checkout", "-q", COMMIT, cwd=staging)
        verify(staging)
        staging.rename(root)
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    print(f"installed: Archify {VERSION} at {root}")


def archify(*args: str) -> subprocess.CompletedProcess:
    root = checkout()
    verify(root)
    node = shutil.which("node")
    if node is None:
        raise Problem("node 18 or newer is required")
    env = {key: value for key, value in os.environ.items() if not key.startswith("ARCHIFY_")}
    env.update(ARCHIFY_UPDATE_CHECK_DISABLED="1", ARCHIFY_UPDATE_NOTICE_DISABLED="1",
               ARCHIFY_CHROME=str(root / "browser-disabled"))  # a path that never exists: no browser can start
    try:
        return subprocess.run([node, str(root / "archify/bin/archify.mjs"), *args], env=env,
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=TIMEOUT)
    except subprocess.TimeoutExpired as error:
        raise Problem(f"archify {args[0]} did not finish in {TIMEOUT} seconds") from error


def receipt(done: subprocess.CompletedProcess) -> dict:
    try:
        value = json.loads(done.stdout)
    except ValueError:
        value = None
    if not isinstance(value, dict):
        raise Problem(f"archify gave no JSON receipt: {(done.stderr or done.stdout).strip()[-600:]}")
    return value


def report(result: dict) -> None:
    for item in result.get("diagnostics") or []:
        if item.get("code") != "i18n/locale-fallback":
            print(f"{item.get('severity')}: {item.get('code')}: {item.get('message')}", file=sys.stderr)


def render(kind: str, source: Path, output: Path, repo_root: Path | None) -> None:
    if output.suffix != ".html":
        raise Problem("the output must end in .html")
    try:
        text = source.read_text(encoding="utf-8")
        json.loads(text)
    except (OSError, ValueError) as error:
        raise Problem(f"cannot read {source}: {error}") from error
    if HOME_PATH.search(text):
        raise Problem("the JSON contains a home directory path; use repository-relative paths")
    extra = ["--repo-root", str(repo_root.resolve())] if repo_root else []
    # Archify writes a delivery record with absolute paths next to the HTML. Work in a private
    # directory and keep only the HTML.
    with tempfile.TemporaryDirectory(prefix="archify-local-") as work:
        page = Path(work).resolve() / output.name
        done = archify("deliver", kind, str(source.resolve()), str(page), *extra, "--json")
        result = receipt(done)
        report(result)
        if done.returncode or not result.get("ok"):
            raise Problem(f"deliver failed: {result.get('error') or 'see diagnostics'}")
        checked = archify("check", str(page), "--json", "--require-provenance")
        if checked.returncode or not receipt(checked).get("ok"):
            raise Problem(f"check failed: {checked.stdout.strip()[-600:]}")
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(page, output)
    cited = (result.get("evidence") or {}).get("references", 0)
    print(f"ok: {output} ({output.stat().st_size} bytes, {cited} source references resolved)")


def passthrough(*args: str) -> int:
    done = archify(*args)
    sys.stdout.write(done.stdout)
    sys.stderr.write(done.stderr)
    return done.returncode


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    install = commands.add_parser("setup", help="fetch the pinned commit (uses the network)")
    install.add_argument("--source", default=UPSTREAM, help="git URL or local clone holding the pinned commit")
    commands.add_parser("status", help="check the installed copy")
    guide = commands.add_parser("guide", help="print fields, text budgets and an example for one type")
    guide.add_argument("type", choices=TYPES)
    draw = commands.add_parser("render", help="validate a JSON diagram and write one HTML file")
    draw.add_argument("type", choices=TYPES)
    draw.add_argument("input", type=Path)
    draw.add_argument("output", type=Path)
    draw.add_argument("--repo-root", type=Path, help="checkout used to resolve source citations")
    analyze = commands.add_parser("analyze", help="static coupling, cycle and complexity report")
    analyze.add_argument("repo", type=Path)
    analyze.add_argument("--out", type=Path, required=True, help="directory outside the analyzed repository")
    analyze.add_argument("--language", choices=("ts", "py", "java", "go", "rust", "c", "cpp"))
    args = parser.parse_args(argv)
    try:
        if args.command == "setup":
            setup(args.source)
        elif args.command == "status":
            verify(checkout())
            print(f"ok: Archify {VERSION} at {checkout()}")
        elif args.command == "guide":
            return passthrough("guide", "--draft", args.type)
        elif args.command == "render":
            render(args.type, args.input, args.output, args.repo_root)
        else:
            repo, out = args.repo.resolve(), args.out.resolve()
            if out.is_relative_to(repo):
                raise Problem("--out must be outside the analyzed repository")
            language = ["--language", args.language] if args.language else []
            return passthrough("code-analysis", "check", str(repo), *language, "--out", str(out), "--fail-on", "never")
    except Problem as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
