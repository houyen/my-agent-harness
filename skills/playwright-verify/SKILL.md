---
name: playwright-verify
description: "Verify UI and automate browsers using the R22 three-tier setup: Orca Browser + Moli + browser-use, or standalone Playwright .mjs when explicitly required. Trigger phrases include \"verify UI\", \"verify bằng playwright\", \"chụp ảnh trang\", \"test nhanh UI\", \"verify nhiều bước\", \"giữ session giữa các lần chạy\", \"không click được / không thấy phần tử\", or /playwright-verify."
metadata:
  design-standard: "solid-what-how/1"
  contract-version: "1.1.0"
  loop: dev-loop
---

# Skill: playwright-verify (three-tier browser verification and automation)

UI verification and browser control following **R22 (three-tier browser architecture)**: prefer **Orca Browser** for visual QA / `localhost` / 2FA, **Moli + browser-use (CDP)** for lightweight multi-step automation (~30 MB RAM), and standalone Playwright `.mjs` only when the repository has a user-designated script.

## WHAT

### Purpose and context
- **Purpose:** verify interfaces (`localhost`/`file://`/production), measure element geometry (`getBoundingClientRect`, `getComputedStyle`), capture acceptance screenshots, or run multi-step automation. Never open the system default browser (personal Chrome/Safari) yourself.
- **Triggers:** local dev UI checks, screenshots, console/DOM/CSS inspection, diagnosing invisible or unclickable elements using actual measurements, multi-step automation via `browser-use` + `moli` CDP, or user-controlled sign-in / OTP / 2FA in the visible Orca Browser window.
- **Vietnamese triggers:** 'verify UI', 'verify bằng playwright', 'chụp ảnh trang', 'test nhanh UI', 'verify nhiều bước', 'giữ session giữa các lần chạy', 'không click được / không thấy phần tử', or `/playwright-verify`.
- **Non-goals:** never open Chrome/Safari directly (`open <url>`, `xdg-open`); do not create `*.spec.ts` and a heavy runner for a one-off check; do not commit temporary scripts.

### Mental model (three-tier matrix)
```
[ Tier 2a: Read Markdown ]    ──► moli fetch "<url>" --dump markdown --wait domstable (~30MB RAM)
[ Tier 1+2a: Multi-step ]     ──► moli serve --cdp-port 9222 --layout ◄── browser-use (CDP)
[ Tier 2b: Visual QA / 2FA ]  ──► orca tab create --url "<url>" ──► orca eval / snapshot / screenshot
```

### Input and output contract
| | Field | Required? | Meaning |
|---|---|---|---|
| In | URL (`localhost:*` / `file://` / remote) | yes | Page to verify or interact with |
| In | Verification goal / steps | yes | UI check, DOM measurement, or multi-step flow |
| Out | Screenshot (`orca screenshot` / `moli fetch --layout --dump screenshot_full`) + DOM/log results | yes | Actual evidence; a clean screenshot alone is NOT enough without DOM/error checks |
| Out | `getBoundingClientRect`/`getComputedStyle` measurements | when diagnosing an element | Obtain via `orca eval` or `moli fetch --layout --eval` |
| Out | Cleanup | — | Stop temporary `moli serve` server, if started |

### Rules and capabilities
- RULE-01 (MUST - R22): **NEVER open the system default browser** (`open <url>`, `open -a "Google Chrome"`, `xdg-open`, `python -m webbrowser`). Always choose from **Orca Browser**, **Moli**, or **browser-use + Moli CDP**.
- RULE-02 (MUST): For UI checks / visual QA / 2FA on `localhost` or a site requiring sign-in, use **Orca Browser**:
  ```bash
  orca tab create --url "http://localhost:3000" --json
  orca snapshot
  orca eval "JSON.stringify(document.querySelector('h1')?.getBoundingClientRect())"
  orca screenshot
  ```
  If Orca is not running, use `orca open --json` and retry. Never enter the user's password or 2FA; let the user enter it in the Orca tab.
- RULE-03 (MUST): For lightweight multi-step headless automation (~30 MB RAM), pair **`browser-use` driving `Moli` over CDP** (do not let `browser-use` launch or attach to the user's personal Chrome):
  ```bash
  # 1. Start the Moli CDP server in the background (--layout enables coordinate clicks and screenshots)
  moli serve --cdp-port 9222 --layout &
  MOLI_PID=$!
  ```
  Then connect through Python (`Browser(cdp_url="http://127.0.0.1:9222")`) and run `kill $MOLI_PID` when done.
- RULE-04 (MUST): To diagnose “not visible / not clickable”, do not guess from screenshots; use `orca eval` (or `moli fetch --layout --eval`) to read `el.getBoundingClientRect()` and `getComputedStyle(el)`.
- RULE-05 (MUST): `waitUntil: "networkidle"` can hang on Next.js/Vite dev servers because the HMR WebSocket stays open. With `moli fetch`, prefer `--wait domstable` or `--wait load --delay-ms 1500`.
- RULE-06 (MUST): Do not commit temporary test scripts to git.

### Failure boundaries
- If a site rejects the embedded browser (for example, Google Sign-In reports "This browser or app may not be secure"), **STOP** and print the URL for the user to copy. Do not fall back to the system `open` command.
- If Orca lacks a specific feature required by the task (for example, complex print-media emulation), use `moli fetch "<url>" --dump pdf --layout` or clearly explain before using another tool.

## HOW

### Main workflow
| Step | Type | Inputs | Action | Outputs/exit | Failure/next |
|---|---|---|---|---|---|
| W01 | judgment | URL + goal | Choose a tier: read text (`moli fetch`), visual QA/2FA (`orca`), or multi-step automation (`browser-use` + `moli serve`) | Selected tool | — |
| W02 | effect | Visual QA / `localhost` | `orca tab create --url <URL> --json` → `orca snapshot` / `orca eval` / `orca screenshot` | Screenshot + DOM measurements | If Orca is not running, use `orca open --json` |
| W03 | effect | Multi-step automation | Start `moli serve --cdp-port 9222 --layout` → run `browser-use` via `cdp_url="http://127.0.0.1:9222"` → stop `moli serve` | Execution result | On failure, inspect trace and adjust prompt/script |
| W04 | effect | Screenshot/PDF without opening a tab | `moli fetch "<URL>" --layout --dump screenshot_full > /tmp/check.png` | Image/PDF file | — |

Detailed execution options:

#### Option 1: Verify UI, measure DOM/CSS, and capture screenshots with Orca Browser (recommended for development/QA)
```bash
orca tab create --url "http://localhost:3000" --json
orca snapshot
orca eval "(() => { const el = document.querySelector('.btn-submit'); return JSON.stringify({ rect: el?.getBoundingClientRect(), style: el ? getComputedStyle(el).display : null }); })()"
orca screenshot
```

#### Option 2: Quickly capture a screenshot, export PDF, or measure DOM with Moli (~30 MB RAM)
When you only need a quick screenshot of one URL or a JS result without opening a visible tab:
```bash
moli fetch "http://localhost:3000" --wait domstable --layout --dump screenshot_full > /tmp/check.png
moli fetch "http://localhost:3000" --wait domstable --layout --eval "JSON.stringify(document.body.getBoundingClientRect())"
```

#### Option 3: Multi-step autonomous flow (`browser-use` + Moli CDP)
When an agent must reason through and perform multiple clicks or form steps with low Chromium memory use:
```bash
moli serve --cdp-port 9222 --layout &
MOLI_PID=$!
sleep 1
python3 - <<'PY'
import asyncio
from browser_use import Agent, Browser
from langchain_openai import ChatOpenAI

async def main():
    browser = Browser(cdp_url="http://127.0.0.1:9222")
    agent = Agent(
        task="Visit http://localhost:3000, fill in the search form and extract the first result",
        llm=ChatOpenAI(model="gpt-4o-mini"),
        browser=browser,
    )
    history = await agent.run()
    print("Result:", history.final_result())

asyncio.run(main())
PY
kill $MOLI_PID 2>/dev/null || true
```

### Branches
| ID | Kind | Guard | Behavior | Skip / failure | Rejoin |
|---|---|---|---|---|---|
| B01 | conditional_required | Real sign-in / 2FA / OTP is required | Open the page with `orca tab create`, ask the user to sign in in Orca, then continue with `orca snapshot`/`orca eval` | Never enter password/OTP yourself | W02 |
| B02 | capability_optional | Quickly scan 10–100 pages into Markdown before interaction | Use `moli fetch <url> --dump markdown --wait domstable` (or `/web-crawl`) in Step 1, then continue to Step 2 (`browser-use`) and Step 3 (`orca`) | — | W03 |
| B03 | recovery | Element is “not visible / not clickable” | Use `orca eval` to read `getBoundingClientRect()` + `getComputedStyle(el)` (`display`, `visibility`, `opacity`, `pointerEvents`, `zIndex`) | — | W02 |

### Validation and stopping
Base conclusions on a screenshot (`orca screenshot` or `moli --dump screenshot`) together with DOM/console checks (`orca eval`/`orca snapshot`). Stop when evidence supports the hypothesis; stop the background `moli serve` process if started.

### Examples
- **Positive (UI QA):** Verify `http://localhost:3000` after a CSS change → `orca tab create --url "http://localhost:3000" --json` → use `orca eval` to confirm `getBoundingClientRect()` shows no overflow → capture with `orca screenshot`.
- **Positive (three-step pipeline):** Read API documentation with `moli fetch <url> --dump markdown` → automate form entry with `browser-use` + `moli serve --cdp-port 9222 --layout` → open the final result in Orca for user review and OTP confirmation.
## Output language

Use an explicitly requested output language; otherwise follow the conversation language. If no preference is clear, use English.
