from typing import Any
from urllib.parse import urlparse

import httpx

from multi_agent.config import Settings


class LMStudioClient:
    def __init__(self, settings: Settings) -> None:
        self._url = settings.lm_studio_url
        self._model = settings.lm_studio_model
        self._temperature = settings.lm_studio_temperature
        self._timeout = settings.lm_studio_timeout_seconds
        self._max_tokens = settings.lm_studio_max_tokens
        parsed = urlparse(self._url)
        self._base_url = f"{parsed.scheme}://{parsed.netloc}"

    async def generate(self, messages: list[dict[str, Any]]) -> str:
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            data = await self._generate_with_model(client=client, model=self._model, messages=messages)
            if data is None:
                fallback_model = await self._discover_first_loaded_model(client)
                if not fallback_model:
                    raise RuntimeError(
                        "LM Studio rejected model and no loaded models were found at /v1/models. "
                        f"Configured model='{self._model}'."
                    )
                data = await self._generate_with_model(client=client, model=fallback_model, messages=messages)
                if data is None:
                    raise RuntimeError(
                        "LM Studio rejected both configured model and discovered fallback model. "
                        f"Configured model='{self._model}', fallback='{fallback_model}'."
                    )

        try:
            return data["choices"][0]["message"]["content"].strip()
        except (KeyError, IndexError, AttributeError, TypeError) as exc:
            raise RuntimeError(f"Unexpected LM Studio response format: {data}") from exc

    async def _generate_with_model(
        self,
        client: httpx.AsyncClient,
        model: str,
        messages: list[dict[str, Any]],
    ) -> dict[str, Any] | None:
        payload = {
            "model": model,
            "messages": messages,
            "temperature": self._temperature,
            "max_tokens": self._max_tokens,
        }
        response = await client.post(self._url, json=payload)
        if response.status_code < 400:
            return response.json()

        error_detail = self._extract_error_detail(response)
        model_rejected = "model" in error_detail.lower() and (
            "not found" in error_detail.lower() or "does not exist" in error_detail.lower()
        )
        if model_rejected:
            return None
        raise RuntimeError(f"LM Studio request failed ({response.status_code}): {error_detail}")

    async def _discover_first_loaded_model(self, client: httpx.AsyncClient) -> str | None:
        models_url = f"{self._base_url}/v1/models"
        response = await client.get(models_url)
        if response.status_code >= 400:
            return None
        data = response.json()
        models = data.get("data", [])
        if not models:
            return None
        model_id = models[0].get("id")
        if isinstance(model_id, str) and model_id.strip():
            return model_id.strip()
        return None

    @staticmethod
    def _extract_error_detail(response: httpx.Response) -> str:
        try:
            payload = response.json()
        except ValueError:
            return response.text.strip() or "Unknown LM Studio error."

        if isinstance(payload, dict):
            err = payload.get("error")
            if isinstance(err, dict) and "message" in err:
                return str(err["message"])
            if isinstance(err, str):
                return err
        return str(payload)
