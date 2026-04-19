"""Tests for adrchive.classifier."""

import json

from adrchive.classifier import _parse_response, classify
from adrchive.config import Config
from adrchive.transcript import Message


class TestParseResponse:
    def test_parses_valid_json(self):
        response = json.dumps(
            {
                "decisions": [
                    {
                        "title": "Use Redis",
                        "summary": "Chose Redis for caching",
                        "confidence": 0.9,
                        "criteria_matched": ["dependencies"],
                    }
                ]
            }
        )
        decisions = _parse_response(response)
        assert len(decisions) == 1
        assert decisions[0].title == "Use Redis"
        assert decisions[0].confidence == 0.9

    def test_parses_empty_decisions(self):
        response = json.dumps({"decisions": []})
        assert _parse_response(response) == []

    def test_handles_code_fenced_json(self):
        response = (
            '```json\n{"decisions": [{"title": "X", "summary": "Y", "confidence": 0.8}]}\n```'
        )
        decisions = _parse_response(response)
        assert len(decisions) == 1
        assert decisions[0].title == "X"

    def test_handles_invalid_json(self):
        assert _parse_response("not json at all") == []

    def test_handles_missing_fields(self):
        response = json.dumps(
            {
                "decisions": [
                    {"title": "X"},  # missing summary and confidence
                    {"title": "Y", "summary": "Z", "confidence": 0.5},
                ]
            }
        )
        decisions = _parse_response(response)
        assert len(decisions) == 1  # first skipped, second parsed
        assert decisions[0].title == "Y"

    def test_handles_non_dict_response(self):
        assert _parse_response(json.dumps([1, 2, 3])) == []

    def test_handles_missing_decisions_key(self):
        assert _parse_response(json.dumps({"other": "data"})) == []

    def test_multiple_decisions(self):
        response = json.dumps(
            {
                "decisions": [
                    {
                        "title": "A",
                        "summary": "First",
                        "confidence": 0.9,
                        "criteria_matched": ["structural"],
                    },
                    {
                        "title": "B",
                        "summary": "Second",
                        "confidence": 0.7,
                        "criteria_matched": ["dependencies"],
                    },
                ]
            }
        )
        decisions = _parse_response(response)
        assert len(decisions) == 2


class TestClassify:
    def test_filters_by_confidence(self, mocker):
        mock_response = mocker.MagicMock()
        mock_response.content = [
            mocker.MagicMock(
                text=json.dumps(
                    {
                        "decisions": [
                            {"title": "High", "summary": "High confidence", "confidence": 0.9},
                            {"title": "Low", "summary": "Low confidence", "confidence": 0.3},
                        ]
                    }
                )
            )
        ]

        mock_client = mocker.MagicMock()
        mock_client.messages.create.return_value = mock_response
        mocker.patch("adrchive.classifier.anthropic.Anthropic", return_value=mock_client)

        config = Config(min_confidence=0.75)
        messages = [
            Message("user", "Should we use Redis?"),
            Message("assistant", "Yes, Redis is better for our use case."),
        ]

        decisions = classify(messages, config)
        assert len(decisions) == 1
        assert decisions[0].title == "High"

    def test_returns_empty_for_no_conversation(self):
        config = Config()
        messages = [Message("tool_use", "some tool data")]
        # Should return empty without making an API call
        decisions = classify(messages, config)
        assert decisions == []

    def test_uses_configured_model(self, mocker):
        mock_response = mocker.MagicMock()
        mock_response.content = [mocker.MagicMock(text='{"decisions": []}')]

        mock_client = mocker.MagicMock()
        mock_client.messages.create.return_value = mock_response
        mocker.patch("adrchive.classifier.anthropic.Anthropic", return_value=mock_client)

        config = Config(classifier_model="claude-haiku-4-5-20251001")
        messages = [Message("user", "test"), Message("assistant", "response")]
        classify(messages, config)

        call_kwargs = mock_client.messages.create.call_args[1]
        assert call_kwargs["model"] == "claude-haiku-4-5-20251001"
