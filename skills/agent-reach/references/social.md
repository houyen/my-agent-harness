# Social media and communities

Xiaohongshu, Twitter/X, Bilibili, V2EX, Reddit, Facebook, Instagram.

## Xiaohongshu (multiple backends)

Xiaohongshu has three backends. **First run `agent-reach doctor --json` to check its `active_backend`**, then use the matching command group.

### Backend A: OpenCLI (preferred on desktop)

```bash
# Search posts
opencli xiaohongshu search "query" -f yaml

# Read post text and engagement data (use the full URL from search results, including xsec_token)
opencli xiaohongshu note "NOTE_URL" -f yaml

# Comments (including threaded replies)
opencli xiaohongshu comments NOTE_ID -f yaml

# Home recommendation feed
opencli xiaohongshu feed -f yaml

# Public posts from a user profile
opencli xiaohongshu user USER_ID -f yaml
```

> Chrome must be open with the OpenCLI extension installed. OpenCLI uses only an existing Chrome session
> controlled by the user; Agent Reach does not sign in for users or read browser cookies.
> `agent-reach configure xhs-cookies` does not inject cookies into OpenCLI.
> If no existing session is available, do not sign in automatically; use backend B/C and follow its
> manual Cookie-Editor export process.

### Backend B: xiaohongshu-mcp (server use)

```bash
# Before authentication, ask the user to export cookies manually with Cookie-Editor, then explicitly import them
agent-reach configure xhs-cookies

# Read-only status check
mcporter call xiaohongshu.check_login_status --timeout 120000

# Search
mcporter call xiaohongshu.search_feeds keyword="query" --timeout 120000

# Post details and comments (get feed_id and xsec_token from search results)
mcporter call xiaohongshu.get_feed_detail feed_id="..." xsec_token="..." --timeout 120000
```

> The first call automatically downloads an approximately 150 MB headless browser; include `--timeout 120000`.
> Authentication uses manually exported Cookie-Editor cookies only; run `check_login_status` after importing.
> This explicit command saves/imports the user-provided cookie set for xiaohongshu.com; the user should
> confirm the scope. Cookies outside xiaohongshu.com are ignored.

### Backend C: xhs-cli (legacy fallback; upstream unmaintained since 2026-03)

```bash
xhs search "query"          # Search
xhs read NOTE_ID_OR_URL     # 读笔记（必须用Search结果中的 URL/ID，不能裸 note_id）
xhs comments NOTE_ID_OR_URL # Read comments
xhs hot                     # Trending
xhs feed                    # Recommendations
```

> Known instability: `xhs user` / `xhs user-posts` / `xhs favorites` may return API errors (upstream is unmaintained). New installs should use backend A/B.

### General notes

> **Authentication boundary**: Agent Reach must not sign in to Xiaohongshu for the user or read browser
> cookies. OpenCLI may use only an existing Chrome session the user controls;
> xiaohongshu-mcp and legacy tools use cookies manually exported with Cookie-Editor.
>
> **xsec_token requirement**: Xiaohongshu requires xsec_token; **a bare note_id cannot be used to read a post**. First search or fetch the feed, then read using the full URL/ID from the result. This applies to all three backends.
>
> **Rate limits**: frequent requests (batch searches or deep comment pagination) can trigger a CAPTCHA. Platform limits cannot be bypassed. Leave 2–3 seconds between operations.
>
> **Write actions (posting/commenting/liking)**: read-only use is recommended. Write operations in xhs-cli v0.6.x may return 406 due to signing issues.

## Twitter/X (twitter-cli)

### Authentication prerequisites

Cookies saved through the hidden input of `agent-reach configure twitter-cookies` are only for
`agent-reach doctor` to check that explicit credentials are present. `doctor` does not run upstream
`twitter status`，and does not set the current shell. Before running any `twitter` command below,
explicitly provide the credentials in the same shell or child-process environment:

```bash
export TWITTER_AUTH_TOKEN="..."
export TWITTER_CT0="..."
```

### Stable commands

```bash
# Home timeline (most stable)
twitter feed -n 20

# Read one tweet (including replies)
twitter tweet URL_OR_ID

# Read a long post / X Article
twitter article URL_OR_ID

# User timeline
twitter user-posts @username -n 20

# User profile
twitter user @username
```

### Potentially unstable commands

```bash
# Search tweets (Twitter frequently changes GraphQL endpoints; may return 404)
twitter search "query" -n 10

# likes (since 2024, only your own are visible due to platform limits)
twitter likes
```

### Search retry sequence (follow in order; stop on success)

1. Retry once directly (transient failures are common)：`twitter search "query" -n 10`
2. Upgrade and retry：`pipx upgrade twitter-cli && twitter search "query" -n 10`
3. Try OpenCLI (desktop; reuses browser sign-in)：`opencli twitter search "query" -f yaml`
4. If all fail, use stable alternatives such as `twitter feed` or `twitter user-posts @somebody`.

### Important notes

> **Install**: `pipx install twitter-cli` (ensure v0.8.5+)
>
> **Authentication**: Use cookies manually exported with Cookie-Editor, then explicitly set the environment variables
> `TWITTER_AUTH_TOKEN` + `TWITTER_CT0`；Do not rely on automatic browser reading.
>
> **IP risk controls**: Do not make frequent requests from VPS/datacenter IPs, especially followers/following; account suspension is possible. Use a residential proxy or local environment.
>
> **OpenCLI fallback**: If OpenCLI is installed on desktop,`opencli twitter search/article/user-posts -f yaml` these commands are available using the browser session, without cookie environment variables.
>
> **Output format**: Structured output with `--yaml` or `--json` is recommended for AI agents.

## Bilibili

> ⚠️ **Do not use yt-dlp for Bilibili**(anti-bot controls block it with HTTP 412; testing found no workaround). Use bili-cli/OpenCLI.

```bash
# Search/trending/video details (bili-cli; read-only, no login required)
bili search "query" --type video -n 5
bili hot -n 10
bili video BVxxx

# Captions (OpenCLI; desktop Chrome required)
opencli bilibili subtitle BVxxx
```

> For details (audio transcription and direct API fallback), see [references/video.md](video.md)。

## V2EX (public API)

No authentication required; call the public API directly.

### Trending topics

```bash
curl -s "https://www.v2ex.com/api/topics/hot.json" -H "User-Agent: agent-reach/1.0"
```

### Topics in a node

```bash
# Example node_name values: python, tech, jobs, qna, programmers
curl -s "https://www.v2ex.com/api/topics/show.json?node_name=python&page=1" -H "User-Agent: agent-reach/1.0"
```

### Topic details

```bash
# Get topic_id from the URL, for example https://www.v2ex.com/t/1234567
curl -s "https://www.v2ex.com/api/topics/show.json?id=TOPIC_ID" -H "User-Agent: agent-reach/1.0"
```

### Topic replies

```bash
curl -s "https://www.v2ex.com/api/replies/show.json?topic_id=TOPIC_ID&page=1" -H "User-Agent: agent-reach/1.0"
```

### User information

```bash
curl -s "https://www.v2ex.com/api/members/show.json?username=USERNAME" -H "User-Agent: agent-reach/1.0"
```

### Python example

```python
from agent_reach.channels.v2ex import V2EXChannel

ch = V2EXChannel()

# Get trending topics
topics = ch.get_hot_topics(limit=10)
for t in topics:
    print(f"[{t['node_title']}] {t['title']} ({t['replies']} replies)")

# Get topics in a node
node_topics = ch.get_node_topics("python", limit=5)

# Get topic details and replies
topic = ch.get_topic(1234567)
print(topic["title"], "—", topic["author"])

# Get user information
user = ch.get_user("Livid")
```

> **Node list**: https://www.v2ex.com/planes

## Reddit (multiple backends; sign-in required)

**Reddit has no zero-configuration path**: anonymous `.json` endpoints are blocked (403), and manual approval for the official API has rarely been granted since 2025-11. Both backends require sign-in. Run `agent-reach doctor --json` to check Reddit’s `active_backend`. Access from mainland China requires a proxy.

### Backend A: OpenCLI (preferred on desktop; reuses browser sign-in)

```bash
# Search posts
opencli reddit search "query" -f yaml

# Read full post and comments
opencli reddit read POST_ID -f yaml

# Browse a subreddit, trending, or popular posts
opencli reddit subreddit LocalLLaMA -f yaml
opencli reddit hot -f yaml
opencli reddit popular -f yaml

# Subreddit metadata (subscriber count, description)
opencli reddit subreddit-info LocalLLaMA -f yaml
```

> Chrome must be open and signed in to reddit.com.

### Backend B: rdt-cli (legacy/server fallback; upstream unmaintained since 2026-03)

```bash
rdt search "query" --limit 10   # Search posts
rdt read POST_ID                # Read full post and comments
rdt sub python --limit 20       # Browse subreddit
rdt popular --limit 10          # Browse trending
rdt all --limit 10              # Browse /r/all
```

> **Install**: `pipx install 'git+https://github.com/public-clis/rdt-cli.git'` (the PyPI version is outdated; install v0.4.2+ from GitHub). Run `rdt login` before searching or reading (on a server without a browser, set cookies manually as Doctor instructs).
> `--yaml` output is recommended for AI agents.

### Advanced option: official API + PRAW (users who already have credentials only)

2025-11 Users who registered a Reddit script app before 2025-11 and already have client_id/client_secret can use PRAW with the official API (100 QPM free). New applications require manual approval and are rarely approved for personal projects; **do not recommend this route to new users**.

## Facebook (OpenCLI; sign-in required)

Facebook uses OpenCLI and reuses the signed-in facebook.com session in the user’s Chrome. Run `agent-reach doctor --json` to check its `active_backend`, normally `OpenCLI`. Do not recommend Jina/Exa/Graph API as the default route.

```bash
# Search users/pages/posts
opencli facebook search "query" -f yaml

# User or page information
opencli facebook profile zuck -f yaml

# Current account news feed
opencli facebook feed --limit 10 -f yaml

# Groups visible to the current account/recent posts
opencli facebook groups --limit 20 -f yaml
```

> Chrome must be open with the OpenCLI extension installed and signed in to facebook.com. Facebook Groups currently supports only reading groups visible to the current account and recent posts; arbitrary group posts/comments are not guaranteed.

## Instagram (OpenCLI; sign-in required)

Instagram uses OpenCLI and reuses the signed-in instagram.com session in the user’s Chrome. Run `agent-reach doctor --json` to check its `active_backend`, normally `OpenCLI`. Do not default to instaloader; cookies and 401/429 responses have historically been unreliable.

```bash
# Search users (not keywords across all posts)
opencli instagram search "query" -f yaml

# User profile
opencli instagram profile nasa -f yaml

# User’s recent posts
opencli instagram user nasa --limit 12 -f yaml

# Explore/discover
opencli instagram explore --limit 20 -f yaml

# Saved posts for the current account
opencli instagram saved --limit 20 -f yaml
```

> Chrome must be open with the OpenCLI extension installed and signed in to instagram.com. `instagram search` searches users; to read posts, identify the username first, then use `instagram user USERNAME`. If 429/login required appears, ask the user to sign in again in Chrome and reduce request frequency.


## Output language
Follow an explicit language request first, then the language of the conversation, and use English when no language context is available. Preserve literal commands, identifiers, and source quotations.
