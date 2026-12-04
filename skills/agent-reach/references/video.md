# Video and podcasts

Captions and transcripts for YouTube, Bilibili, and Xiaoyuzhou podcasts.

## YouTube (yt-dlp)

### Get video metadata

```bash
yt-dlp --dump-json "URL"
```

### Download captions

```bash
# Download captions (without downloading the video)
yt-dlp --write-sub --write-auto-sub --sub-lang "zh-Hans,zh,en" --skip-download -o "/tmp/%(id)s" "URL"

# Then read the .vtt file
cat /tmp/VIDEO_ID.*.vtt
```

### Get comments

```bash
# Extract comments (best effort; completeness is not guaranteed)
yt-dlp --write-comments --skip-download --write-info-json \
  --extractor-args "youtube:max_comments=20" \
  -o "/tmp/%(id)s" "URL"
# Comments are in the comments field of .info.json
```

### Search videos

```bash
yt-dlp --dump-json "ytsearch5:query"
```

> **Caption note**: Manually uploaded captions are extracted reliably; auto-generated captions may contain repeated lines that need post-processing.
> **Comment note**: `--write-comments` Comments are scraped from web pages (not the YouTube Data API), so some may be missing.

### Caption retry sequence (follow in order; stop once substantive content is obtained)

`doctor` checks only that yt-dlp and its JS runtime can run; it does not request a specific video. Therefore
`active_backend: yt-dlp` does not mean captions for the target video were verified live.

1. First use the `yt-dlp --write-sub --write-auto-sub` command above.
2. If a bot challenge appears, the caption response is empty, or no caption file is produced, and OpenCLI is connected:
   `opencli youtube transcript "URL" -f yaml`。
3. If OpenCLI returns `Caption URL returned empty response`, retry at most 3 times. Caption URLs expire and occasionally fail; an empty response does not prove that the video has no captions.
4. If it still fails or the video has no captions, run `agent-reach transcribe "URL"` to download and transcribe the audio.

Success means obtaining non-empty caption/transcript content, not merely a zero exit code or Doctor version check.

### Fallback when captions are unavailable: transcribe audio with Whisper

```bash
# Fallback for videos without captions: download audio and transcribe it with Whisper (a free Groq key is sufficient)
agent-reach transcribe "https://www.youtube.com/watch?v=VIDEO_ID"
agent-reach transcribe ./local_audio.mp3 -o /tmp/transcript.txt
```

> `agent-reach transcribe` accepts only public http(s) URLs or local audio files. When searching with `ytsearch5:`, first choose a specific video URL from yt-dlp results, then transcribe it.
> Configure a key first: `agent-reach configure groq-key` (hidden input; free at console.groq.com)
> or `agent-reach configure openai-key`. Default auto mode uses only the first configured provider
> (Groq first, then OpenAI); if it fails, the process stops and does not automatically send audio to the other provider.
> `--allow-provider-fallback` explicitly authorizes cross-provider fallback. The same audio may be processed by both Groq and OpenAI and incur OpenAI charges; use only after confirming the content can be shared with both.

## Bilibili (bili-cli primary; OpenCLI for captions)

> ⚠️ **Do not use yt-dlp for Bilibili**：Bilibili anti-bot controls block yt-dlp with HTTP 412 (tested with the latest version, direct and proxied, with and without cookies). Use yt-dlp only for YouTube.

### Video details/search/trending/rankings (bili-cli, read-only, no login required)

```bash
# Video details (title/uploader/duration/views and engagement/caption availability)
bili video BVxxx

# Search videos
bili search "query" --type video -n 5

# Trending videos/rankings
bili hot -n 10
bili rank -n 10

# Download audio and split it into ASR-ready WAV files (use agent-reach transcribe if captions are unavailable)
bili audio BVxxx
```

### Captions (OpenCLI; desktop Chrome required)

```bash
# Captions with sentence-level timestamps
opencli bilibili subtitle BVxxx

# OpenCLI can also search/read video metadata (fallback)
opencli bilibili search "query" -f yaml
opencli bilibili video BVxxx -f yaml
```

### Zero-configuration fallback: call the search API directly

```bash
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
curl -s -c /tmp/bili_ck.txt -o /dev/null -A "$UA" "https://www.bilibili.com/"
curl -s -b /tmp/bili_ck.txt -A "$UA" -e "https://www.bilibili.com/" \
  "https://api.bilibili.com/x/web-interface/search/all/v2?keyword=QUERY&page=1"
```

> **Install bili-cli**: `pipx install bilibili-cli` (upstream has been unmaintained since 2026-03 but is healthy in testing; read-only use requires no sign-in; `bili login` QR sign-in unlocks personal features such as feeds/favorites).

## Xiaoyuzhou podcasts

### Transcribe one podcast episode (optional --polish improves punctuation)

```bash
# Write a Markdown file to /tmp/. --polish asks Llama 3.3 70B to add Chinese punctuation and sensible paragraph breaks
~/.agent-reach/tools/xiaoyuzhou/transcribe.sh --polish "https://www.xiaoyuzhoufm.com/episode/EPISODE_ID"
```

> The transcription prompt already asks Whisper for Chinese punctuation. If punctuation remains poor, add `--polish` to use Groq’s free Llama 3.3 70B to improve punctuation and paragraphing (about 7 extra seconds for a 9-minute podcast). This adds an LLM call; use as needed.

### Prerequisites

1. **ffmpeg**: `brew install ffmpeg`
2. **Groq API key** (free): https://console.groq.com/keys
3. **Configure the key**: `agent-reach configure groq-key` (hidden input)
4. **First run**: `agent-reach install --env=auto --system --channels=xiaoyuzhou` (requires explicit user authorization)

### Check status

```bash
agent-reach doctor
```

> Markdown output files are saved to `/tmp/` by default.

## Selection guide

| Use case | Recommended tool |
|-----|---------|
| YouTube captions | yt-dlp; on failure, OpenCLI (up to 3 attempts) → agent-reach transcribe |
| Bilibili video details/search | bili-cli |
| Bilibili captions | opencli bilibili subtitle |
| Podcast transcription | Xiaoyuzhou transcribe.sh |
| Audio/video without captions | agent-reach transcribe (for Bilibili, first use `bili audio`) |


## Output language
Follow an explicit language request first, then the language of the conversation, and use English when no language context is available. Preserve literal commands, identifiers, and source quotations.
