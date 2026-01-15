#!/usr/bin/env python3
"""
YouTube Video Summarizer - Fetches transcripts and generates summaries using OpenAI.
"""

import sys
import re
import os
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


def get_transcript(video_id, languages=['en']):
    """Get the transcript for a YouTube video."""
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


def summarize_with_openai(text, model="gpt-5-mini"):
    """Send transcript to OpenAI for summarization."""
    client = OpenAI()

    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": "You are a helpful assistant that summarizes YouTube video transcripts. Provide a clear, concise summary that captures the main points, key insights, and important details from the video."
                },
                {
                    "role": "user",
                    "content": f"Please summarize the following YouTube video transcript:\n\n{text}"
                }
            ],
            max_completion_tokens=1000
        )

        return response.choices[0].message.content
    except Exception as e:
        print(f"Error calling OpenAI API: {e}")
        return None


def main():
    if len(sys.argv) < 2:
        print("Usage: python main.py <youtube_url_or_id>")
        sys.exit(1)

    url_or_id = sys.argv[1]
    video_id = extract_video_id(url_or_id)

    if not video_id:
        print(f"Error: Could not extract video ID from {url_or_id}")
        sys.exit(1)

    print(f"Fetching transcript for video ID: {video_id}")
    transcript = get_transcript(video_id)

    if not transcript:
        print("No transcript available for this video.")
        sys.exit(1)

    transcript_text = format_transcript(transcript)
    print(f"Transcript length: {len(transcript_text)} characters")
    print("\nGenerating summary...")

    summary = summarize_with_openai(transcript_text)

    print("\n--- Summary ---")
    if summary:
        print(summary)
    else:
        print("Failed to generate summary.")
        sys.exit(1)


if __name__ == "__main__":
    main()
