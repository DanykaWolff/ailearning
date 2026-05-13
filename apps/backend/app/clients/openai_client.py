from collections.abc import Sequence
from typing import Any

from openai import AsyncOpenAI, InternalServerError, RateLimitError, Timeout
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.core.config import settings


class OpenAIClient:
    def __init__(self) -> None:
        if not settings.OPENAI_API_KEY:
            self._client: AsyncOpenAI | None = None
        else:
            kwargs: dict[str, Any] = {
                "api_key": settings.OPENAI_API_KEY,
                "timeout": settings.OPENAI_TIMEOUT_SECONDS,
            }
            if settings.OPENAI_BASE_URL:
                kwargs["base_url"] = settings.OPENAI_BASE_URL
            self._client = AsyncOpenAI(**kwargs)

    @property
    def client(self) -> AsyncOpenAI:
        if self._client is None:
            raise RuntimeError("OPENAI_API_KEY is not configured")
        return self._client

    @retry(
        stop=stop_after_attempt(settings.OPENAI_MAX_RETRIES),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((Timeout, RateLimitError, InternalServerError)),
        reraise=True,
    )
    async def chat_completion(
        self,
        *,
        messages: Sequence[dict[str, str]],
        model: str,
    ):
        return await self.client.chat.completions.create(
            model=model,
            messages=list(messages),
        )


openai_client = OpenAIClient()
