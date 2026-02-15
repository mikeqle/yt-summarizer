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
uv tool install --editable .
```

This installs the `yt-summarize` command into your user tool bin directory (usually `~/.local/bin`).

If `yt-summarize` is not found after install, add uv's bin path to your shell:

```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc
source ~/.zshrc
```

**Option B: Use project virtualenv**

```bash
uv sync
source .venv/bin/activate
yt-summarize --help
```

**Option C: Use shell alias**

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
yt-summarize [options] <youtube_url_or_id>
```

**Options:**

- `-h`, `--help`: Show help text
- `--model MODEL`: OpenAI model to use (default: `gpt-5-mini`)
- `--language LANGUAGE`: Preferred transcript language (repeat for fallback order)
- `--max-completion-tokens N`: Maximum completion tokens for summary generation (default: `5000`)
- `--quiet`: Print only the summary text

**Examples:**

```bash
# Using full YouTube URL
yt-summarize https://www.youtube.com/watch?v=dQw4w9WgXcQ

# Using short URL
yt-summarize https://youtu.be/dQw4w9WgXcQ

# Using video ID only
yt-summarize dQw4w9WgXcQ

# Use a different model
yt-summarize --model gpt-5 dQw4w9WgXcQ

# Set transcript language preferences
yt-summarize --language en --language es dQw4w9WgXcQ

# Print only the summary output
yt-summarize --quiet dQw4w9WgXcQ
```

### Python Module

You can also run the script directly:

```bash
# Full summarization pipeline
uv run python main.py [options] <youtube_url_or_id>
```

## Architecture

The project has one main entry point exposed in two ways:

- **`yt-summarize`**: Installed CLI command from `pyproject.toml`
- **`main.py`**: Direct script entry point (same functionality)

Both entry methods accept:
- Full YouTube URLs (various formats)
- YouTube short URLs
- Raw video IDs

## Dependencies

- `youtube-transcript-api` (v1.2.3+): YouTube transcript extraction
- `openai`: OpenAI API client for GPT-5-mini
- `python-dotenv`: Environment variable management

## Development

To modify the code, simply edit the files. Since the package is installed in editable mode (`-e`), changes will be immediately reflected without reinstalling.

## Testing

Run the automated test suite:

```bash
uv run python -m unittest discover -s tests -p 'test_*.py' -v
```

Current suite covers CLI argument handling, helper functions, and error/success paths without making network calls.

## Environment Variables

- `OPENAI_API_KEY` (required): Your OpenAI API key for generating summaries

## License

[Add your license here]
