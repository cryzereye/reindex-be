from unittest.mock import AsyncMock

import httpx
import pytest

from app.shared.bedrock.schemas import LLMRequest
from app.shared.openrouter.llm_service import OpenRouterLLMService


def _make_chat_response(content: str, prompt_tokens: int = 5, completion_tokens: int = 10) -> httpx.Response:
    body = {
        "choices": [{"message": {"content": content, "role": "assistant"}}],
        "usage": {"prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens},
    }
    return httpx.Response(200, json=body)


class TestOpenRouterLLMService:
    def test_build_request_body(self) -> None:
        client = AsyncMock(spec=httpx.AsyncClient)
        service = OpenRouterLLMService(client, "anthropic/claude-3.5-sonnet")

        request = LLMRequest(
            prompt="Hello",
            system_prompt="Be helpful",
            max_tokens=100,
            temperature=0.5,
        )
        body = service._build_request_body(request)

        assert body["model"] == "anthropic/claude-3.5-sonnet"
        assert body["messages"][0]["role"] == "system"
        assert body["messages"][0]["content"] == "Be helpful"
        assert body["messages"][1]["role"] == "user"
        assert body["messages"][1]["content"] == "Hello"
        assert body["max_tokens"] == 100
        assert body["temperature"] == 0.5

    def test_build_request_body_no_system_prompt(self) -> None:
        client = AsyncMock(spec=httpx.AsyncClient)
        service = OpenRouterLLMService(client, "openai/gpt-4o")

        request = LLMRequest(prompt="Hi", max_tokens=50)
        body = service._build_request_body(request)

        assert len(body["messages"]) == 1
        assert body["messages"][0]["role"] == "user"
        assert body["messages"][0]["content"] == "Hi"

    def test_parse_response(self) -> None:
        client = AsyncMock(spec=httpx.AsyncClient)
        service = OpenRouterLLMService(client, "anthropic/claude-3.5-sonnet")

        result = {
            "choices": [{"message": {"content": "Hello there!", "role": "assistant"}}],
            "usage": {"prompt_tokens": 5, "completion_tokens": 10},
        }
        response = service._parse_response(result, 150.0)

        assert response.text == "Hello there!"
        assert response.input_tokens == 5
        assert response.output_tokens == 10
        assert response.latency_ms == 150.0

    @pytest.mark.asyncio
    async def test_generate_calls_post(self) -> None:
        client = AsyncMock(spec=httpx.AsyncClient)
        client.post = AsyncMock(
            return_value=_make_chat_response("Response", prompt_tokens=3, completion_tokens=8)
        )

        service = OpenRouterLLMService(client, "anthropic/claude-3.5-sonnet")
        response = await service.generate(LLMRequest(prompt="Test"))

        assert response.text == "Response"
        assert response.input_tokens == 3
        assert response.output_tokens == 8
        client.post.assert_called_once()
        assert client.post.call_args[0][0] == "/chat/completions"
        assert client.post.call_args[1]["json"]["model"] == "anthropic/claude-3.5-sonnet"
        assert client.post.call_args[1]["json"]["messages"][-1]["content"] == "Test"
