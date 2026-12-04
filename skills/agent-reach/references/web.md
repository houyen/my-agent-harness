# Web reading

General web pages and RSS.

## General web pages (Jina Reader)

```bash
# Read any web page
curl -s "https://r.jina.ai/URL"

# Example
curl -s "https://r.jina.ai/https://example.com/article"
```

**Use cases**: Jina Reader can read most web pages directly.

## Web Reader (MCP)

```bash
# Read web page content (Markdown format)
mcporter call web-reader.webReader url="https://example.com"

# Keep images
mcporter call web-reader.webReader url="https://example.com" retain_images=true

# Plain text format
mcporter call web-reader.webReader url="https://example.com" return_format="text"
```

**Use cases**: Use when you need more precise control over the output format.

## RSS (feedparser)

```python
python3 -c "
import feedparser
for e in feedparser.parse('FEED_URL').entries[:5]:
    print(f'{e.title} — {e.link}')
"
```

**Use cases**: RSS feeds for blogs, news sources, podcasts, and similar content.

## Selection guide

| Use case | Recommended tool |
|-----|---------|
| General web pages | Jina Reader (`curl r.jina.ai`) |
| Need image/format control | web-reader MCP |
| RSS feeds | feedparser |


## Output language
Follow an explicit language request first, then the language of the conversation, and use English when no language context is available. Preserve literal commands, identifiers, and source quotations.
