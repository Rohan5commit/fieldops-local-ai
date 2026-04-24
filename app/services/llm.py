from __future__ import annotations

import json
import re
from typing import Any

import httpx

from app.config import Settings


class NvidiaNimService:
    def __init__(self, settings: Settings):
        self.settings = settings

    @property
    def enabled(self) -> bool:
        return bool(self.settings.nvidia_api_key)

    def chat_json(self, *, system_prompt: str, user_prompt: str, max_tokens: int = 700) -> dict[str, Any] | None:
        if not self.enabled:
            return None
        payload = {
            'model': self.settings.nvidia_chat_model,
            'temperature': 0.2,
            'max_tokens': max_tokens,
            'messages': [
                {'role': 'system', 'content': system_prompt},
                {'role': 'user', 'content': user_prompt},
            ],
        }
        headers = {
            'Authorization': f'Bearer {self.settings.nvidia_api_key}',
            'Content-Type': 'application/json',
        }
        with httpx.Client(timeout=self.settings.llm_timeout_seconds) as client:
            response = client.post(f"{self.settings.nvidia_base_url}/chat/completions", headers=headers, json=payload)
            response.raise_for_status()
            content = response.json()['choices'][0]['message']['content']
        return self._coerce_json(content)

    @staticmethod
    def _coerce_json(text: str) -> dict[str, Any]:
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            match = re.search(r'\{.*\}', text, flags=re.DOTALL)
            if not match:
                raise
            return json.loads(match.group(0))
