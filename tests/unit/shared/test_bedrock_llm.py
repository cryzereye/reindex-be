import json
from io import BytesIO
from unittest.mock import MagicMock

import pytest

from app.shared.bedrock.llm_service import BedrockLLMService
from app.shared.bedrock.schemas import LLMRequest


def _make_bedrock_response(body: dict) -> dict:
    """Create a mock Bedrock invoke_model response."""
    body_bytes = json.dumps(body).encode()
    return {"body": BytesIO(body_bytes)}


class TestBedrockLLMService:
    def test_build_claude_request(self) -> None:
        client = MagicMock()
        service = BedrockLLMService(client, "anthropic.claude-3-sonnet-20240229-v1:0")

        request = LLMRequest(prompt="Hello", system_prompt="Be helpful", max_tokens=100, temperature=0.5)
        body = service._build_request_body(request)

        assert body["anthropic_version"] == "bedrock-2023-05-31"
        assert body["messages"][0]["content"] == "Hello"
        assert body["system"] == "Be helpful"
        assert body["max_tokens"] == 100
        assert body["temperature"] == 0.5

    def test_build_generic_request(self) -> None:
        client = MagicMock()
        service = BedrockLLMService(client, "amazon.titan-text-lite-v1")

        request = LLMRequest(prompt="Hello", max_tokens=100, temperature=0.5)
        body = service._build_request_body(request)

        assert body["inputText"] == "Hello"
        assert body["textGenerationConfig"]["maxTokenCount"] == 100

    def test_parse_claude_response(self) -> None:
        client = MagicMock()
        service = BedrockLLMService(client, "anthropic.claude-3-sonnet-20240229-v1:0")

        result = {
            "content": [{"text": "Hello there!"}],
            "usage": {"input_tokens": 5, "output_tokens": 10},
        }
        response = service._parse_response(result, 150.0)

        assert response.text == "Hello there!"
        assert response.input_tokens == 5
        assert response.output_tokens == 10
        assert response.latency_ms == 150.0

    def test_parse_titan_response(self) -> None:
        client = MagicMock()
        service = BedrockLLMService(client, "amazon.titan-text-lite-v1")

        result = {"results": [{"outputText": "Titan says hello"}]}
        response = service._parse_response(result, 200.0)

        assert response.text == "Titan says hello"

    @pytest.mark.asyncio
    async def test_generate_calls_invoke_model(self) -> None:
        client = MagicMock()
        client.invoke_model.return_value = _make_bedrock_response(
            {"content": [{"text": "Response"}], "usage": {"input_tokens": 5, "output_tokens": 10}}
        )

        service = BedrockLLMService(client, "anthropic.claude-3-sonnet-20240229-v1:0")
        response = await service.generate(LLMRequest(prompt="Test"))

        assert response.text == "Response"
        client.invoke_model.assert_called_once()
