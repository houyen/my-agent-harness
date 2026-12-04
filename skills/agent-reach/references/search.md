# Search tools

Exa AI search engine.

## Exa AI search

A high-quality AI search engine for technical documentation, official examples, and related web pages.

```bash
mcporter call exa.web_search_exa query="query" numResults=5
mcporter call exa.web_search_exa query="library API code example" numResults=5
```

### Use cases

| Use case | Parameters |
|-----|------|
| Web search | `web_search_exa(query: "...", numResults: 5)` |
| Technical/code references | `web_search_exa(query: "framework API example", numResults: 5)` |

> Exa MCP `get_code_context_exa` is deprecated and not registered by default. For code questions, use
> `web_search_exa`. For precise repository searches, use GitHub search in `dev.md`.

### Characteristics

- Strong for English content and technical documentation
- Queries can find official documentation and code examples
- High-quality results

## Comparison with other search tools

| Tool | Source | Use case |
|-----|------|---------|
| Exa | agent-reach | English/technical/code search |
| Zhipu Search | my-mcp-tools | Chinese-language search |
| GitHub search | agent-reach (dev.md) | Repository/code search |


## Output language
Follow an explicit language request first, then the language of the conversation, and use English when no language context is available. Preserve literal commands, identifiers, and source quotations.
