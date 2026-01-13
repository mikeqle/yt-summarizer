#!/usr/bin/env python3
"""
transcript-grabber.py - A script to fetch transcripts from YouTube videos using the YouTube API.
"""

import sys
import re
import json
from youtube_transcript_api import YouTubeTranscriptApi, TranscriptsDisabled, NoTranscriptFound

def extract_video_id(url):
    """
    Extract the YouTube video ID from a URL.
    
    Args:
        url (str): The YouTube URL
        
    Returns:
        str: The video ID
    """
    # Handle different URL formats
    patterns = [
        r'(?:v=|\/)([0-9A-Za-z_-]{11}).*',  # Standard YouTube URLs
        r'(?:embed\/|v\/|youtu.be\/)([0-9A-Za-z_-]{11}).*',  # Embed URLs and youtu.be
        r'^([0-9A-Za-z_-]{11})$'  # Just the ID
    ]
    
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    
    return None

def get_transcript(video_id, languages=['en']):
    """
    Get the transcript for a YouTube video.
    
    Args:
        video_id (str): The ID of the YouTube video
        languages (list): List of language codes to prioritize (default: ['en'])
        
    Returns:
        list: The transcript data
    """
    try:
        # Try to get the specified language
        transcript = YouTubeTranscriptApi.get_transcript(video_id, languages=languages)
        return transcript
    except TranscriptsDisabled:
        print(f"Error: Transcripts are disabled for video {video_id}")
        return None
    except NoTranscriptFound:
        try:
            # If specified language not found, try to get available transcripts
            transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)
            
            # Try to get any available transcript
            transcript = transcript_list.find_transcript(languages)
            if not transcript:
                # If no transcript in specified languages, get the first available
                transcript = next(transcript_list._transcripts.values().__iter__())
            
            # Get the transcript and translate to English if needed
            fetched_transcript = transcript.fetch()
            if transcript.language_code not in languages:
                print(f"Note: Using transcript in {transcript.language_code} (original language)")
            
            return fetched_transcript
        except Exception as e:
            print(f"Error: Could not find any transcript for video {video_id}: {str(e)}")
            return None
    except Exception as e:
        print(f"Error: {str(e)}")
        return None

def format_transcript(transcript):
    """
    Format the transcript into a readable text.
    
    Args:
        transcript (list): The transcript data
        
    Returns:
        str: The formatted transcript text
    """
    if not transcript:
        return "No transcript available."
    
    full_text = ""
    for segment in transcript:
        text = segment['text']
        # Remove newlines within segments
        text = text.replace('\n', ' ')
        full_text += text + " "
    
    return full_text.strip()

def main():
    if len(sys.argv) < 2:
        print("Usage: python transcript-grabber.py <youtube_url_or_id> [output_format]")
        print("Available output formats: text (default), json")
        sys.exit(1)
    
    url_or_id = sys.argv[1]
    output_format = "text"
    if len(sys.argv) > 2:
        output_format = sys.argv[2].lower()
    
    video_id = url_or_id
    if not video_id:
        print(f"Error: Could not extract video ID from {url_or_id}")
        sys.exit(1)
    
    print(f"Fetching transcript for video ID: {video_id}")
    transcript = get_transcript(video_id)
    
    if not transcript:
        print("No transcript available for this video.")
        sys.exit(1)
    
    if output_format == "json":
        # Output raw transcript data as JSON
        print(json.dumps(transcript, indent=2))
    else:
        # Output formatted text
        print("\n--- Transcript ---")
        formatted_text = format_transcript(transcript)
        print(formatted_text)

if __name__ == "__main__":
    main() 