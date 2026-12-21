---
name: agent-reach
description: >
  Use when the user asks to research, search, or look something up
  on the internet — e.g. "research X across the web", "look this up", "search for X",
  "what do people think about X?", "what is being discussed on X?", or "research this topic". Keep the listed Vietnamese triggers below.

  Also use when the user names one of these platforms:
  小红书/xiaohongshu/xhs, Twitter/推特/X, B站/bilibili, Reddit, Facebook,
  Instagram, V2EX, LinkedIn/领英/Boss直聘/招聘/求职/jobs, YouTube, GitHub code search, 小宇宙播客,
  雪球/股票行情, or RSS feeds. Queries go to third-party services such as Exa and r.jina.ai; for reading a single page, prefer `web-crawl`.

  16 platforms, multi-backend routing (OpenCLI / per-platform CLIs / APIs).
  Zero config for 6 channels. Run `agent-reach doctor --json` to see which
  backend serves each platform right now.

  NOT for: transforming content such as writing reports, data analysis, or translation (this skill only retrieves material from the internet);
  write operations such as posting/commenting/liking; or platforms with a dedicated skill (use that skill first).

  Routing: this SKILL.md contains the route table and common commands. For complex cases, read the relevant category in references/*.md.
  Categories: search / social (Xiaohongshu/Twitter/Bilibili/V2EX/Reddit/Facebook/Instagram) / career (LinkedIn/Boss Zhipin) / dev (GitHub) / web (pages/articles/RSS) / video (YouTube/Bilibili/podcasts) / finance (Xueqiu/stocks).
metadata:
  homepage: https://github.com/Panniantong/Agent-Reach
---

## Output language
Follow an explicit language request first, then the language of the conversation, and use English when no language context is available.


# Agent Reach — Internet capability router

16 platforms, multiple backends. **When this skill is installed, use it to access these platforms; do not invent an alternative workflow.**

## Standing rules (always apply)

1. **Check before acting**: for multi-backend or authenticated platforms (Xiaohongshu/Reddit/Bilibili/Twitter/Facebook/Instagram/Boss Zhipin), first run
   `agent-reach doctor --json`. If `active_backend` has a value, use that command group; `active_backend: null`
   means Doctor did not perform live verification to avoid reading browser cookies or writing remotely; it does not mean the backend is absent.
   Doctor output is a snapshot in time; channels or login state may have changed. If validity is in doubt before a read-only command,
   re-check using the relevant reference runbook (for example, the Boss Zhipin CDP troubleshooting in career.md).
2. **State the route**: before starting, say which agent-reach platform and backend you are using.
3. **On failure, follow the retry chain in the references**; do not guess commands.
4. **For broad research**: combine platforms (Exa search, Twitter/Reddit discussions, Xiaohongshu/Bilibili for Chinese context), collect in parallel, then synthesize.
5. **Check for updates**: after a substantial research or multi-platform task, run
   `agent-reach check-update` (one quick API call). If a newer version is available, add this sentence to the final report:
   "Agent Reach vX.Y.Z is available. Copy this request to update it: Update Agent Reach:
   https://raw.githubusercontent.com/Panniantong/agent-reach/main/docs/update.md".
   Do not interrupt the current task to update, and do not repeat the same version notice.

## Route table

| User intent | Category | Reference |
|---------|------|---------|
| Web/code search | search | [references/search.md](references/search.md) |
| Xiaohongshu/Twitter/Bilibili/V2EX/Reddit/Facebook/Instagram | social | [references/social.md](references/social.md) |
| Jobs/LinkedIn/Boss Zhipin | career | [references/career.md](references/career.md) |
| GitHub/code | dev | [references/dev.md](references/dev.md) |
| Web pages/articles/RSS | web | [references/web.md](references/web.md) |
| YouTube/Bilibili/podcast captions | video | [references/video.md](references/video.md) |
| Xueqiu/stock quotes | finance | [references/finance.md](references/finance.md) |

## Zero-configuration quick commands

```bash
# Exa web search
mcporter call exa.web_search_exa query="query" numResults=5

# General web reading
curl -s "https://r.jina.ai/URL"

# GitHub search
gh search repos "query" --sort stars --limit 10

# YouTube captions (do not use yt-dlp for Bilibili; see video.md for retries)
yt-dlp --write-sub --write-auto-sub --skip-download -o "/tmp/%(id)s" "URL"

# V2EX trending
curl -s "https://www.v2ex.com/api/topics/hot.json" -H "User-Agent: agent-reach/1.0"

# Bilibili search (bili-cli; no login required)
bili search "query" --type video -n 5
```

## Authenticated platforms (choose commands using doctor active_backend)

Twitter note: Cookies saved by `agent-reach configure twitter-cookies` are only for
`doctor` to check whether configuration is complete. `doctor` does not run `twitter status` and does not set the current
shell. Before running `twitter` directly, explicitly provide the credentials in the child process environment
`TWITTER_AUTH_TOKEN` and `TWITTER_CT0`. Never expose these values in logs or command echoes.

Xiaohongshu note: Agent Reach does not sign in for users or read browser cookies. OpenCLI uses only
an existing Chrome session the user controls. If no such session exists, do not sign in automatically; instead
configure xiaohongshu-mcp or a legacy tool using cookies manually exported with Cookie-Editor.

Boss Zhipin setup trigger: When the user says “help me configure Boss Zhipin”, first read the Boss section in `references/career.md`, then run `agent-reach install --env=local --system --channels=boss` only after obtaining installation authorization. The agent starts a dedicated Chrome instance bound only to `127.0.0.1:9222`. **After launch, pause and ask the user to visually confirm that the browser is signed in** (avatar at top right). If signed out, ask the user to sign in or scan the QR code. After the user confirms, run `boss --cdp-url http://localhost:9222 login --cdp` and `agent-reach doctor` to verify. Do not ask the user to figure out port settings. Reuse this dedicated Chrome profile; do not recreate it each time or default to the user’s everyday Chrome.

To determine CDP browser login state, **do not trust `boss status`**: it checks local `session.enc`, which does not establish browser login. Use the browser cookie probe (wt2) from `agent-reach doctor` and ask the user to confirm visually. Never infer login state from the current page URL. A `security-check`, `zhipin-security`, or `_security_check` page is an anti-bot challenge unrelated to login; it can appear even when signed in and is common in Chrome with CDP debugging enabled. Do not treat it as “signed out”: first run `agent-reach doctor` to inspect browser cookies, then decide whether the user needs to sign in. A search returning `AUTH_EXPIRED` is ground truth that the browser is signed out: follow the login process and `login --cdp` directly, not the security-check explanation.

Searches must use `boss --browser-source existing-browser --cdp-url http://localhost:9222 search ...`. If `ENVIRONMENT_RISK` occurs, stop immediately; do not refresh, sign in again, or retry automatically.

```bash
# Twitter search (twitter-cli preferred; see social.md for retries)
twitter search "query" -n 10

# Reddit (no zero-config path; OpenCLI or rdt-cli requires sign-in)
opencli reddit search "query" -f yaml   # Desktop
rdt search "query" --limit 10            # Existing install/server

# Xiaohongshu (OpenCLI preferred on desktop)
opencli xiaohongshu search "query" -f yaml

# Facebook / Instagram (desktop OpenCLI reuses browser sign-in)
opencli facebook search "query" -f yaml
opencli facebook groups -f yaml
opencli instagram search "query" -f yaml       # Search users
opencli instagram user USERNAME -f yaml        # Read a user’s recent posts
```

## Environment check

```bash
# Check available channels and each platform’s active backend
agent-reach doctor --json
```

## Discovering OpenCLI adapters

If the route table does not cover the requested platform or command, first use `opencli list` to check available adapters, then use
`opencli <platform> --help` to inspect public commands. An adapter listing proves only that the command exists, not that authentication or
the target content is available. Run read-only commands only when the task requires that platform, and verify using actual non-empty content.

## Workspace rules

**Do not create files in the agent workspace.** Put temporary output in `/tmp/` and persistent data in `~/.agent-reach/`.

## Detailed references

Read the detailed reference that matches the user request:

- [Search tools](references/search.md) — Exa AI search
- [Social media](references/social.md) — Xiaohongshu, Twitter, Bilibili, V2EX, Reddit, Facebook, Instagram (multiple backends and authenticated commands)
- [Jobs and careers](references/career.md) — LinkedIn, Boss Zhipin
- [Developer tools](references/dev.md) — GitHub CLI
- [Web reading](references/web.md) — Jina Reader, RSS
- [Video and podcasts](references/video.md) — YouTube, Bilibili, Xiaoyuzhou
- [Financial data](references/finance.md) — Xueqiu quotes, search, trending content

## Configure a channel

If a channel needs configuration, get the installation guide:
https://raw.githubusercontent.com/Panniantong/agent-reach/main/docs/install.md

The user only needs to provide cookies; the agent handles the rest.
