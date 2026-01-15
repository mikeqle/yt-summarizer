# YouTube Summarizer

A CLI tool that fetches YouTube video transcripts and generates AI-powered summaries using OpenAI's GPT-5-mini.

## Features

- Extract transcripts from YouTube videos
- Generate concise summaries using AI
- Support for multiple YouTube URL formats
- Available as both a CLI tool and Python module

## Installation

### Prerequisites

- Python 3.12 or higher
- [uv](https://github.com/astral-sh/uv) package manager

### Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd youtube-summarizer
```

2. Create a `.env` file with your OpenAI API key:
```bash
echo "OPENAI_API_KEY=your_api_key_here" > .env
```

3. Install the package as a CLI tool:

**Option A: Install globally (recommended)**
```bash
uv pip install -e .
```

This installs the package in editable mode, making the `yt-summarize` command available globally in your terminal.

**Option B: Use shell alias**

Alternatively, you can create a shell alias without installing the package:

```bash
# For bash/zsh, add to ~/.bashrc or ~/.zshrc:
alias yt-summarize='uv run python <path-to-folder>/main.py'

# Or use the current directory if already in the project:
alias yt-summarize='uv run python main.py'
```

After adding the alias, reload your shell configuration:
```bash
source ~/.bashrc  # or ~/.zshrc for zsh
```

## Usage

### CLI Command

Once installed, you can use the tool from anywhere in your terminal:

```bash
yt-summarize <youtube_url_or_id>
```

**Examples:**

```bash
# Using full YouTube URL
yt-summarize https://www.youtube.com/watch?v=dQw4w9WgXcQ

# Using short URL
yt-summarize https://youtu.be/dQw4w9WgXcQ

# Using video ID only
yt-summarize dQw4w9WgXcQ
```

### Python Module

You can also run the scripts directly:

```bash
# Full summarization pipeline
uv run python main.py <youtube_url_or_id>

# Transcript extraction only (text format)
uv run python transcript-grabber.py <youtube_url_or_id> text

# Transcript extraction only (JSON format)
uv run python transcript-grabber.py <youtube_url_or_id> json
```

## Architecture

The project consists of two main entry points:

- **`main.py`**: Full pipeline that fetches transcripts and generates summaries
- **`transcript-grabber.py`**: Standalone transcript extraction tool

Both scripts accept:
- Full YouTube URLs (various formats)
- YouTube short URLs
- Raw video IDs

## Dependencies

- `youtube-transcript-api` (v1.2.3+): YouTube transcript extraction
- `openai`: OpenAI API client for GPT-5-mini
- `python-dotenv`: Environment variable management

## Development

To modify the code, simply edit the files. Since the package is installed in editable mode (`-e`), changes will be immediately reflected without reinstalling.

## Environment Variables

- `OPENAI_API_KEY` (required): Your OpenAI API key for generating summaries

## License

[Add your license here]
