from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import requests

from .settings import CartesiaSettings, language_to_cartesia


@dataclass
class SynthesisResult:
    audio: bytes
    logid: str | None = None
    usage: dict[str, Any] | None = None


class CartesiaTTSClient:
    """Cartesia Sonic text-to-speech bytes client.

    Official docs: https://docs.cartesia.ai/api-reference/tts/bytes
    """

    def __init__(
        self,
        settings: CartesiaSettings,
        session: requests.Session | None = None,
    ) -> None:
        self.settings = settings
        self.session = session or requests.Session()

    def synthesize(
        self,
        text: str,
        voice_id: str,
        *,
        language: str | None = None,
        emotion: str | None = None,
        generation_config: dict[str, Any] | None = None,
    ) -> SynthesisResult:
        voice_id = self.settings.ensure_voice_id(voice_id)
        payload = self._build_payload(
            text=text,
            voice_id=voice_id,
            language=language,
            emotion=emotion,
            generation_config=generation_config,
        )

        response = self.session.post(
            self.settings.tts_bytes_url,
            headers=self.settings.build_headers(),
            json=payload,
            timeout=120,
        )
        if not response.ok:
            raise RuntimeError(_cartesia_error_message(response))
        if not response.content:
            raise RuntimeError("Cartesia TTS 未返回音频数据")

        return SynthesisResult(
            audio=response.content,
            logid=response.headers.get("X-Request-Id")
            or response.headers.get("Cartesia-Request-Id"),
        )

    def _build_payload(
        self,
        *,
        text: str,
        voice_id: str,
        language: str | None,
        emotion: str | None,
        generation_config: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "model_id": self.settings.model_id,
            "transcript": text,
            "voice": {"mode": "id", "id": voice_id},
            "output_format": self.settings.build_output_format(),
        }
        cartesia_language = language_to_cartesia(language) if language else None
        if cartesia_language:
            payload["language"] = cartesia_language

        config = generation_config or self.settings.build_generation_config(emotion)
        if config:
            payload["generation_config"] = config

        return payload


def _cartesia_error_message(response: requests.Response) -> str:
    try:
        body = response.json()
    except ValueError:
        body = response.text
    return f"Cartesia TTS 合成失败: status={response.status_code}, body={body}"
