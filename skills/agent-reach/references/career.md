# Jobs and careers

LinkedIn、Boss Zhipin。

## LinkedIn

```bash
# Get a profile
mcporter call linkedin.get_person_profile linkedin_username="username" sections="experience,education"

# Search people
mcporter call linkedin.search_people keywords="AI engineer" location="Shanghai"

# Get a company profile
mcporter call linkedin.get_company_profile company_name="openai" sections="posts,jobs"

# Search jobs
mcporter call linkedin.search_jobs keywords="software engineer" location="Remote" max_pages=2
```

> **Authentication required**: Before first use, run `uvx mcp-server-linkedin@latest --login` to save a valid session.

### Fallback

If MCP is unavailable, use Jina Reader:

```bash
curl -s "https://r.jina.ai/https://linkedin.com/in/username"
```

## Boss Zhipin

When the user says “help me configure Boss Zhipin”, follow this section to install, launch dedicated Chrome, wait for the user to sign in manually, and perform final verification. Do not burden the user with port 9222 implementation details, and do not enter credentials, scan a QR code, or solve a slider for them.

> **Important distinction: the login requirement is not the anti-bot security check.** zhipin.com may open one of three page types:
> signed-in `web/geek/job`, signed-out `web/user/` (QR/phone sign-in), or
> the anti-bot **security-check page** (URL contains `security-check` / `zhipin-security` /
> `_security_check`). It is unrelated to login and **can appear even when signed in** (Chrome with CDP debugging
> enabled commonly shows it). Never infer login state from the current page URL.

> **Two separate login stores (the browser is authoritative in existing-browser strict CDP mode).** Two credential stores exist;
> **do not delete either**, but they authenticate different channels:
>
> | Store | Role |
> |---|---|
> | `~/.boss-agent/auth/session.enc` | 1. Hard prerequisite: `_get_browser()` unconditionally calls `get_token()`; if unavailable, it raises `AuthRequired` and CDP search fails before connecting to the browser. 2. **Not the search credential**: when CDP reuses real Chrome `contexts[0]`, these cookies are injected only in the “no context” branch and are never used. 3. The httpx channel (lower-risk operations `status`/`detail`/`cities`/`job_card_httpx`) does use these cookies + stoken, and code 37 `force_refresh()` writes back to this store.
> | Browser cookies in the dedicated Chrome profile | Credentials actually sent by higher-risk operations such as search/greet in CDP mode |
>
> **`boss status` / `status --live` check only session.enc**. Even `logged_in: true` does not mean the CDP browser is signed in. Therefore:
> 1. After launching dedicated Chrome, first **pause and ask the user to visually confirm** that the window is signed in (avatar at top right). Search only after confirmation.
> 2. The doctor boss row directly probes for a wt2 cookie in the browser; use that result.
> 3. **`AUTH_EXPIRED` is ground truth**: if a search returns it, follow the login runbook (user signs in in the dedicated window → `login --cdp`); do not explain it as a security-check issue. Treat `_security_check` as a slider challenge only when `AUTH_EXPIRED` is absent.
> 4. Do not delete session.enc to “clean up old credentials”; run `login --cdp` to refresh it.

> **Dependency status**: The required public strict-CDP APIs came from follow-up boss-agent-cli split PRs #403–#407
> (#402/#382 were split at maintainers’ request); all have merged upstream. The Agent Reach installer pins
> a fixed upstream commit
> `4c991b77086a203173bf08a4cb64a23af6514fe6`, not a moving branch; after upstream publishes a formal release
> switch the installer back to a version constraint.

Check status (no side effects; does not search):

```bash
agent-reach doctor          # boss row: off = not installed or CDP unreachable; warn = route is ready,
                            # message states whether the browser has a wt2 login cookie (browser is authoritative)
```

Search and job-description retrieval use the public API（`browser_source` / `job_card_browser` / `JobItem.lid`）。
Because pipx/uv tools use isolated environments, plain `python` may not be able to import the installed tool;
use `uv run --with` to keep the script and pinned dependencies in the same interpreter environment:

```bash
uv run --isolated --no-project \
  --with 'git+https://github.com/can4hou6joeng4/boss-agent-cli.git@4c991b77086a203173bf08a4cb64a23af6514fe6' \
  python - <<'PY'
from pathlib import Path

from boss_agent_cli.api.client import AccountRiskError, BossClient, EnvironmentRiskError
from boss_agent_cli.auth.manager import AuthManager
from boss_agent_cli.platforms.zhipin import BossPlatform

auth = AuthManager(Path.home() / ".boss-agent")

# Strict CDP mode: reuse the signed-in browser, fail immediately if CDP fails, never use headless mode
with BossClient(
    auth,
    cdp_url="http://localhost:9222",
    browser_source="existing-browser",
) as boss:
    raw = boss.search_jobs("大模型", city="深圳", page=1)
    if raw.get("code") != 0:
        code, message = BossPlatform(boss).parse_error(raw)
        raise RuntimeError(f"{code}: {message}")
    items = raw.get("zpData", {}).get("jobList", [])
    for item in items:
        card = boss.job_card_browser(item["securityId"], item["lid"])
        post_desc = card.get("zpData", {}).get("jobCard", {}).get(
            "postDescription", ""
        )
        print(item.get("jobName"), post_desc)

# AccountRiskError / EnvironmentRiskError → stop immediately; do not retry automatically;
# BossClient refreshes and retries at most once for code 37 explicitly indicating an expired token/stoken.
PY
```

### Environment check and recovery (required before fetching)

If `agent-reach doctor` reports boss as `off` or `warn` before a search, follow this runbook instead of guessing from source code:

1. **Check whether the CDP port is reachable**：
   ```bash
   curl -s http://localhost:9222/json/version   # A Browser field means the port is reachable
   ```

2. **Debug Chrome is not running or has closed**: start dedicated Chrome for the OS (separate sign-in state; does not affect the everyday browser):
   ```bash
   # macOS
   open -na "Google Chrome" --args --remote-debugging-address=127.0.0.1 \
     --remote-debugging-port=9222 --user-data-dir="$HOME/.boss-chrome-profile" \
     "https://www.zhipin.com/web/geek/job"

   # Linux
   google-chrome --remote-debugging-address=127.0.0.1 \
     --remote-debugging-port=9222 --user-data-dir="$HOME/.boss-chrome-profile" \
     "https://www.zhipin.com/web/geek/job"
   ```

   Windows PowerShell：
   ```powershell
   Start-Process chrome.exe -ArgumentList '--remote-debugging-address=127.0.0.1','--remote-debugging-port=9222',"--user-data-dir=$env:USERPROFILE\.boss-chrome-profile",'https://www.zhipin.com/web/geek/job'
   ```

   Bind to loopback only. Any process that can access port 9222 can fully control that Chrome; do not listen on a public interface.
   Reuse this dedicated profile to preserve a stable login session. Do not delete or recreate it for each run,
   and do not default to the everyday Chrome profile. Close this dedicated window when not in use.

   **First after launch: pause and ask the user to visually confirm that the window is signed in (avatar at top right).**
   Do not substitute `boss status` for this step: it checks only local session.enc, not the browser.

3. **User sign-in (when the browser is signed out)**: use Doctor’s browser cookie probe as the primary signal
   (no wt2 means the browser is signed out), then ask the user to confirm visually; `boss status` is only a reference.
   Ask the user to sign in or scan the QR code in this dedicated window. After the user confirms, save the CDP session:
   ```bash
   boss --cdp-url http://localhost:9222 login --cdp
   ```

   If the window is on a security-check page (`security-check` / `zhipin-security`), it is an anti-bot challenge,
   not a login page. Wait for it to clear or ask the user to complete the slider; do not treat it as "signed out" and
   ask them to scan again.

4. **Check whether the login session is valid** (browser cookie probe and stoken expiry):
   ```bash
   agent-reach doctor     # Check the browser wt2 cookie probe in the boss row message
   boss status            # Reports only local session.enc; reference only
   ```

5. **Handle error codes** (during search/job-description retrieval):
   - `AUTH_EXPIRED` (user is signed out) → **ground truth**: the CDP browser is signed out regardless of what
     `boss status` says. Follow step 3 and `login --cdp`; do not explain it as a
     security-check issue.
   - code 36 (ACCOUNT_RISK) → stop immediately; handle it manually on the BOSS page; no automatic retry.
   - code 9 (RATE_LIMITED) → wait, then retry.
   - code 37 with `环境存在异常` (environment anomaly) → `ENVIRONMENT_RISK`; stop immediately; do not refresh the token, sign in again, or retry automatically.
   - Only code 37 whose message explicitly indicates an expired token/stoken is `TOKEN_REFRESH_FAILED`; the client may refresh and retry once, then require a new sign-in if it still fails.

When the user asks to start searching, the agent must specify strict CDP mode（put global options before the subcommand）：

```bash
boss --browser-source existing-browser --cdp-url http://localhost:9222 search "大模型" --city 广州 --page 1
```

Notify the user before fetching multiple pages in sequence. boss-agent-cli PR #383 adds a persistent 5–10 second listing budget across CLI processes for ordinary searches; until that PR is merged and released, the agent should issue requests serially at a reduced rate.

> **Waiting is expected; the process is not stuck**: when consecutive searches hit rate limits, boss-agent-cli waits silently for 5–10 seconds
> (TTY displays a "rate-limit wait Ns…" notice; Agent Reach calls with `--json`, so this notice is not visible).
> During the wait, do not retry, launch another browser, or switch profiles.


## Output language
Follow an explicit language request first, then the language of the conversation, and use English when no language context is available. Preserve literal commands, identifiers, and source quotations.
