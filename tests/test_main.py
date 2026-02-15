import io
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import patch

import main


def make_transcript(text_parts):
    snippets = [SimpleNamespace(text=text) for text in text_parts]
    return SimpleNamespace(snippets=snippets)


class TestHelpers(unittest.TestCase):
    def test_extract_video_id_from_full_url(self):
        video_id = main.extract_video_id("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        self.assertEqual(video_id, "dQw4w9WgXcQ")

    def test_extract_video_id_from_short_url(self):
        video_id = main.extract_video_id("https://youtu.be/dQw4w9WgXcQ")
        self.assertEqual(video_id, "dQw4w9WgXcQ")

    def test_extract_video_id_from_raw_id(self):
        video_id = main.extract_video_id("dQw4w9WgXcQ")
        self.assertEqual(video_id, "dQw4w9WgXcQ")

    def test_extract_video_id_invalid_input(self):
        self.assertIsNone(main.extract_video_id("not-a-valid-id"))

    def test_format_transcript_joins_lines(self):
        transcript = make_transcript(["hello\nworld", "second line"])
        self.assertEqual(main.format_transcript(transcript), "hello world second line")

    def test_format_transcript_empty(self):
        self.assertEqual(main.format_transcript(None), "")

    def test_chunk_text_splits_large_input(self):
        text = "One. Two. Three. Four."
        chunks = main.chunk_text(text, max_chars=10)
        self.assertGreater(len(chunks), 1)
        self.assertEqual(" ".join(chunks), text)


class TestGetTranscript(unittest.TestCase):
    def test_get_transcript_falls_back_to_available_language(self):
        fetched = make_transcript(["hola"])
        fallback_transcript = SimpleNamespace(language_code="es", fetch=lambda: fetched)
        fake_api = SimpleNamespace(
            fetch=lambda video_id, languages: (_ for _ in ()).throw(RuntimeError("no preferred")),
            list=lambda video_id: [fallback_transcript],
        )

        with patch.object(main, "YouTubeTranscriptApi", return_value=fake_api):
            stream = io.StringIO()
            with redirect_stdout(stream):
                result = main.get_transcript("dQw4w9WgXcQ", languages=["en"])

        self.assertIs(result, fetched)
        self.assertIn("Note: Using transcript in es", stream.getvalue())

    def test_get_transcript_returns_none_when_all_paths_fail(self):
        fake_api = SimpleNamespace(
            fetch=lambda video_id, languages: (_ for _ in ()).throw(RuntimeError("fetch failed")),
            list=lambda video_id: (_ for _ in ()).throw(RuntimeError("list failed")),
        )

        with patch.object(main, "YouTubeTranscriptApi", return_value=fake_api):
            stream = io.StringIO()
            with redirect_stdout(stream):
                result = main.get_transcript("dQw4w9WgXcQ", languages=["en"])

        self.assertIsNone(result)
        self.assertIn("Could not fetch transcript", stream.getvalue())


class TestCliMain(unittest.TestCase):
    def test_main_invalid_video_input(self):
        stream = io.StringIO()
        with redirect_stdout(stream):
            rc = main.main(["invalid"])
        self.assertEqual(rc, 1)
        self.assertIn("Could not extract video ID", stream.getvalue())

    def test_main_success_default_language_and_output(self):
        transcript = make_transcript(["First", "Second"])
        called = {}

        def fake_get_transcript(video_id, languages):
            called["video_id"] = video_id
            called["languages"] = languages
            return transcript

        def fake_summarize(text, model, max_completion_tokens):
            called["text"] = text
            called["model"] = model
            called["max_tokens"] = max_completion_tokens
            return "summary text", None

        with patch.object(main, "get_transcript", side_effect=fake_get_transcript), patch.object(
            main, "summarize_with_openai", side_effect=fake_summarize
        ):
            stream = io.StringIO()
            with redirect_stdout(stream):
                rc = main.main(["https://youtu.be/dQw4w9WgXcQ"])

        output = stream.getvalue()
        self.assertEqual(rc, 0)
        self.assertEqual(called["video_id"], "dQw4w9WgXcQ")
        self.assertEqual(called["languages"], ["en"])
        self.assertEqual(called["text"], "First Second")
        self.assertEqual(called["model"], "gpt-5-mini")
        self.assertEqual(called["max_tokens"], 5000)
        self.assertIn("Fetching transcript for video ID: dQw4w9WgXcQ", output)
        self.assertIn("--- Summary ---", output)
        self.assertIn("summary text", output)

    def test_main_respects_cli_options(self):
        transcript = make_transcript(["Only"])
        called = {}

        def fake_get_transcript(video_id, languages):
            called["languages"] = languages
            return transcript

        def fake_summarize(text, model, max_completion_tokens):
            called["model"] = model
            called["max_tokens"] = max_completion_tokens
            return "quiet summary", None

        with patch.object(main, "get_transcript", side_effect=fake_get_transcript), patch.object(
            main, "summarize_with_openai", side_effect=fake_summarize
        ):
            stream = io.StringIO()
            with redirect_stdout(stream):
                rc = main.main(
                    [
                        "--model",
                        "gpt-5",
                        "--language",
                        "en",
                        "--language",
                        "es",
                        "--max-completion-tokens",
                        "200",
                        "--quiet",
                        "dQw4w9WgXcQ",
                    ]
                )

        output = stream.getvalue()
        self.assertEqual(rc, 0)
        self.assertEqual(called["languages"], ["en", "es"])
        self.assertEqual(called["model"], "gpt-5")
        self.assertEqual(called["max_tokens"], 200)
        self.assertNotIn("Fetching transcript", output)
        self.assertNotIn("--- Summary ---", output)
        self.assertEqual(output.strip(), "quiet summary")

    def test_main_returns_error_when_transcript_missing(self):
        with patch.object(main, "get_transcript", return_value=None):
            stream = io.StringIO()
            with redirect_stdout(stream):
                rc = main.main(["dQw4w9WgXcQ"])
        self.assertEqual(rc, 1)
        self.assertIn("No transcript available", stream.getvalue())

    def test_main_returns_error_when_summary_fails(self):
        transcript = make_transcript(["some text"])
        with patch.object(main, "get_transcript", return_value=transcript), patch.object(
            main, "summarize_with_openai", return_value=(None, "OpenAI API error (AuthError): invalid key")
        ):
            stream = io.StringIO()
            with redirect_stdout(stream):
                rc = main.main(["dQw4w9WgXcQ"])
        self.assertEqual(rc, 1)
        self.assertIn("Failed to generate summary", stream.getvalue())
        self.assertIn("Details: OpenAI API error", stream.getvalue())


class TestSummarization(unittest.TestCase):
    def test_summarize_with_openai_chunked_flow(self):
        calls = []

        def fake_create(model, messages, max_completion_tokens):
            calls.append(
                {
                    "model": model,
                    "messages": messages,
                    "max_completion_tokens": max_completion_tokens,
                }
            )
            idx = len(calls)
            content = f"summary-{idx}"
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(content=content, refusal=None),
                        finish_reason="stop",
                    )
                ]
            )

        fake_client = SimpleNamespace(
            chat=SimpleNamespace(completions=SimpleNamespace(create=fake_create))
        )

        with patch.object(main, "OpenAI", return_value=fake_client), patch.object(
            main, "chunk_text", return_value=["chunk-a", "chunk-b"]
        ):
            summary, err = main.summarize_with_openai(
                "irrelevant text",
                model="gpt-5-mini",
                max_completion_tokens=222,
            )

        self.assertIsNone(err)
        self.assertEqual(summary, "summary-3")
        self.assertEqual(len(calls), 3)
        self.assertEqual(calls[0]["max_completion_tokens"], 222)
        self.assertEqual(calls[0]["model"], "gpt-5-mini")

    def test_summarize_with_openai_reports_empty_response_reason(self):
        def fake_create(model, messages, max_completion_tokens):
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(content="", refusal=None),
                        finish_reason="length",
                    )
                ]
            )

        fake_client = SimpleNamespace(
            chat=SimpleNamespace(completions=SimpleNamespace(create=fake_create))
        )

        with patch.object(main, "OpenAI", return_value=fake_client):
            summary, err = main.summarize_with_openai("short text")

        self.assertIsNone(summary)
        self.assertIn("finish_reason=length", err)


if __name__ == "__main__":
    unittest.main()
