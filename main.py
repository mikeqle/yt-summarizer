#!/usr/bin/env python3
"""YouTube transcript summarizer CLI."""

import argparse
import re
import sys
from dotenv import load_dotenv
from youtube_transcript_api import YouTubeTranscriptApi
from openai import OpenAI

load_dotenv()


def extract_video_id(url):
    """Extract the YouTube video ID from a URL."""
    patterns = [
        r'(?:v=|/)([0-9A-Za-z_-]{11}).*',
        r'(?:embed/|v/|youtu.be/)([0-9A-Za-z_-]{11}).*',
        r'^([0-9A-Za-z_-]{11})$'
    ]

    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None


def get_transcript(video_id, languages=None):
    """Get the transcript for a YouTube video."""
    if languages is None:
        languages = ["en"]
    ytt_api = YouTubeTranscriptApi()
    try:
        transcript = ytt_api.fetch(video_id, languages=languages)
        return transcript
    except Exception as e:
        # Try to get any available transcript if preferred language not found
        try:
            transcript_list = ytt_api.list(video_id)
            transcript = next(iter(transcript_list))
            if transcript.language_code not in languages:
                print(f"Note: Using transcript in {transcript.language_code}")
            return transcript.fetch()
        except Exception as inner_e:
            print(f"Error: Could not fetch transcript for video {video_id}: {inner_e}")
            return None


def format_transcript(transcript):
    """Format the transcript into plain text."""
    if not transcript:
        return ""
    return " ".join(snippet.text.replace('\n', ' ') for snippet in transcript.snippets)


def chunk_text(text, max_chars=12000):
    """Split large text into sentence-aware chunks."""
    if len(text) <= max_chars:
        return [text]

    sentences = re.split(r'(?<=[.!?])\s+', text)
    chunks = []
    current = []
    current_len = 0

    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue

        # Hard-split very long segments if needed.
        if len(sentence) > max_chars:
            if current:
                chunks.append(" ".join(current))
                current = []
                current_len = 0
            for i in range(0, len(sentence), max_chars):
                chunks.append(sentence[i:i + max_chars])
            continue

        proposed_len = current_len + (1 if current else 0) + len(sentence)
        if proposed_len > max_chars and current:
            chunks.append(" ".join(current))
            current = [sentence]
            current_len = len(sentence)
        else:
            current.append(sentence)
            current_len = proposed_len

    if current:
        chunks.append(" ".join(current))

    return chunks or [text]


def _extract_chat_message_text(message):
    """Extract plain text from OpenAI chat message content."""
    content = getattr(message, "content", None)
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict):
                if item.get("type") == "text" and item.get("text"):
                    parts.append(str(item["text"]))
            else:
                item_type = getattr(item, "type", None)
                item_text = getattr(item, "text", None)
                if item_type == "text" and item_text:
                    parts.append(str(item_text))
        return " ".join(part.strip() for part in parts if part and part.strip())
    return ""


def _run_chat_completion(client, model, user_content, max_completion_tokens):
    """Execute one chat completion call and return text + error details."""
    system_prompt = (
        "You are a helpful assistant that summarizes YouTube video transcripts. "
        "Provide a clear, concise summary that captures main points, key insights, "
        "and important details."
    )

    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": system_prompt,
            },
            {
                "role": "user",
                "content": user_content,
            },
        ],
        max_completion_tokens=max_completion_tokens,
    )
    choice = response.choices[0]
    summary = _extract_chat_message_text(choice.message)
    if summary:
        return summary, None

    finish_reason = getattr(choice, "finish_reason", None)
    refusal = getattr(choice.message, "refusal", None)
    detail_parts = ["OpenAI returned an empty response."]
    if finish_reason:
        detail_parts.append(f"finish_reason={finish_reason}")
    if refusal:
        detail_parts.append(f"refusal={refusal}")
    return None, " ".join(detail_parts)


def summarize_with_openai(text, model="gpt-5-mini", max_completion_tokens=5000):
    """Summarize transcript text; chunk automatically for long transcripts."""
    client = OpenAI()

    try:
        chunks = chunk_text(text)
        if len(chunks) == 1:
            return _run_chat_completion(
                client,
                model,
                f"Please summarize the following YouTube video transcript:\n\n{chunks[0]}",
                max_completion_tokens,
            )

        chunk_summaries = []
        total_chunks = len(chunks)
        for i, chunk in enumerate(chunks, start=1):
            chunk_summary, chunk_error = _run_chat_completion(
                client,
                model,
                (
                    f"Summarize transcript chunk {i} of {total_chunks}. "
                    "Return concise bullet points with key facts and insights.\n\n"
                    f"{chunk}"
                ),
                max_completion_tokens,
            )
            if not chunk_summary:
                return None, f"Chunk {i}/{total_chunks} summarization failed. {chunk_error}"
            chunk_summaries.append(chunk_summary)

        combined = "\n\n".join(
            f"Chunk {i} summary:\n{summary}" for i, summary in enumerate(chunk_summaries, start=1)
        )
        return _run_chat_completion(
            client,
            model,
            (
                "Combine these chunk summaries into one final YouTube video summary. "
                "Include main points, key insights, and important details in a compact format.\n\n"
                f"{combined}"
            ),
            max_completion_tokens,
        )
    except Exception as e:
        return None, f"OpenAI API error ({type(e).__name__}): {e}"


def parse_args(argv=None):
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        prog="yt-summarize",
        description="Fetch a YouTube transcript and generate an OpenAI summary.",
    )
    parser.add_argument(
        "video",
        help="YouTube URL or 11-character video ID.",
    )
    parser.add_argument(
        "--model",
        default="gpt-5-mini",
        help="OpenAI model to use for summarization (default: %(default)s).",
    )
    parser.add_argument(
        "--language",
        action="append",
        default=None,
        help=(
            "Preferred transcript language code. Repeat for fallbacks, "
            "for example: --language en --language es"
        ),
    )
    parser.add_argument(
        "--max-completion-tokens",
        type=int,
        default=5000,
        help="Max tokens for summary generation (default: %(default)s).",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Print only the final summary text.",
    )
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    url_or_id = args.video
    video_id = extract_video_id(url_or_id)

    if not video_id:
        print(f"Error: Could not extract video ID from {url_or_id}")
        return 1

    if not args.quiet:
        print(f"Fetching transcript for video ID: {video_id}")
    transcript = get_transcript(video_id, languages=args.language or ["en"])

    if not transcript:
        print("No transcript available for this video.")
        return 1

    transcript_text = format_transcript(transcript)
    if not args.quiet:
        print(f"Transcript length: {len(transcript_text)} characters")
        print("\nGenerating summary...")

    summary, summary_error = summarize_with_openai(
        transcript_text,
        model=args.model,
        max_completion_tokens=args.max_completion_tokens,
    )

    if summary:
        if not args.quiet:
            print("\n--- Summary ---")
        print(summary)
        return 0
    else:
        print("Failed to generate summary.")
        if summary_error:
            print(f"Details: {summary_error}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
