# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Run the summarizer
uv run python main.py <youtube_url_or_id>

# Run transcript-only extraction
uv run python transcript-grabber.py <youtube_url_or_id> [text|json]

# Install dependencies
uv add <package_name>
```

## Environment

Requires `OPENAI_API_KEY` in `.env` file.

## Architecture

Two entry points:
- `main.py` - Full pipeline: fetches YouTube transcript → sends to OpenAI GPT-4o-mini for summarization
- `transcript-grabber.py` - Transcript extraction only (text or JSON output)

Both scripts accept YouTube URLs (various formats) or raw video IDs as input.

## Key Dependencies

- `youtube-transcript-api` (v1.2.3+): Requires instantiation (`YouTubeTranscriptApi()`) and uses `.fetch()` / `.list()` methods. Returns `FetchedTranscript` objects with `.snippets` containing dataclass objects with `.text` attribute.
- `openai`: Uses `OpenAI()` client with chat completions API.
