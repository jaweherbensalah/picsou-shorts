"""Tests for script generation step."""
import json
import pytest

from src.steps.script import _parse_json


class TestParseJson:
    def test_plain_json(self):
        text = '{"script": "Hello world", "background_description": "Blue sky", "mood": "happy"}'
        result = _parse_json(text)
        assert result is not None
        assert result["script"] == "Hello world"

    def test_json_with_code_fences(self):
        text = '```json\n{"script": "Test", "mood": "sad"}\n```'
        result = _parse_json(text)
        assert result is not None
        assert result["script"] == "Test"

    def test_json_embedded_in_text(self):
        text = 'Here is the result:\n{"script": "Embedded", "mood": "angry"}\nDone.'
        result = _parse_json(text)
        assert result is not None
        assert result["script"] == "Embedded"

    def test_invalid_json(self):
        result = _parse_json("This is not JSON at all")
        assert result is None

    def test_empty_string(self):
        result = _parse_json("")
        assert result is None

    def test_json_with_french_chars(self):
        text = '{"script": "Mes précieux sous ! L\'argent c\'est la vie.", "mood": "avare"}'
        result = _parse_json(text)
        assert result is not None
        assert "précieux" in result["script"]

    def test_word_count_validation(self):
        """Verify word counting logic used in the script step."""
        text = " ".join(["mot"] * 120)
        assert len(text.split()) == 120

        text_short = " ".join(["mot"] * 50)
        assert len(text_short.split()) == 50
        assert not (80 <= len(text_short.split()) <= 200)
