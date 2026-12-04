# Financial data

Xueqiu stock quotes, search, and trending content. Quotes may be delayed and are not investment advice.

## Check status first

```bash
agent-reach doctor --json
```

When `xueqiu.active_backend` is populated, use that backend. A `null` value means only that Doctor did not complete
live content verification. Xueqiu requires a signed-in session or minimal Cookie; do not interpret HTTP 400 as evidence that a stock does not exist.

## OpenCLI（Preferred when desktop Chrome is already signed in）

```bash
# Verify the current login session
opencli xueqiu whoami -f yaml

# Stock search and live quotes
opencli xueqiu search "英伟达" -f yaml
opencli xueqiu stock NVDA -f yaml

# Trending content and stocks
opencli xueqiu hot -f yaml
opencli xueqiu hot-stock -f yaml

# Show all read-only commands
opencli xueqiu --help
```

OpenCLI reuses only an existing browser session the user controls. Do not automatically run
`opencli xueqiu login`；If no existing signed-in session is available, ask the user to sign in to Chrome or explicitly import
the minimum Cookie required for Xueqiu:

```bash
agent-reach configure --from-browser chrome --platform xueqiu
```

This configuration reads and saves only `xq_a_token`; it does not collect cookies for other platforms.

## Acceptance and failure handling

- Success requires a returned stock name, symbol, price, or non-empty content list; exit code 0 with empty fields is not success.
- HTTP 400 usually indicates a session/Cookie problem, not that the stock symbol does not exist.
- `whoami` succeeds while `stock`/`hot` fails, report an adapter parsing or platform API issue; do not misdiagnose it as a sign-in issue.


## Output language
Follow an explicit language request first, then the language of the conversation, and use English when no language context is available. Preserve literal commands, identifiers, and source quotations.
