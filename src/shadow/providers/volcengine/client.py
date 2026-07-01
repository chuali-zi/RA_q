from __future__ import annotations

import base64
import json
import uuid
from dataclasses import dataclass
from typing import Any

import requests

from .settings import VolcengineSettings, language_to_explicit


@dataclass
class SynthesisResult:
    audio: bytes
    logid: str | None = None
    usage: dict[str, Any] | None = None


class VolcengineTTSClient:
    """火山引擎豆包语音合成大模型 V3 HTTP Chunked 客户端。

    官方文档: https://www.volcengine.com/docs/6561/1598757
    """

    def __init__(
        self,
        settings: VolcengineSettings,
        session: requests.Session | None = None,
    ) -> None:
        self.settings = settings
        self.session = session or requests.Session()

    def synthesize(
        self,
        text: str,
        speaker: str,
        *,
        language: str | None = None,
        context_text: str | None = None,
        section_id: str | None = None,
        emotion: str | None = None,
        use_tag_parser: bool = False,
        additions_extra: dict[str, Any] | None = None,
        resource_id: str | None = None,
    ) -> SynthesisResult:
        payload = self._build_payload(
            text=text,
            speaker=speaker,
            language=language,
            context_text=context_text,
            section_id=section_id,
            emotion=emotion,
            use_tag_parser=use_tag_parser,
            additions_extra=additions_extra,
        )
        headers = self.settings.build_headers()
        headers["X-Api-Resource-Id"] = resource_id or self.settings.resolve_tts_resource_id(
            speaker
        )

        response = self.session.post(
            self.settings.tts_url,
            headers=headers,
            json=payload,
            stream=True,
            timeout=120,
        )
        response.raise_for_status()

        audio_chunks: list[bytes] = []
        usage: dict[str, Any] | None = None

        for line in response.iter_lines(decode_unicode=True):
            if not line:
                continue
            chunk = json.loads(line)
            code = chunk.get("code")
            if code not in (0, 20000000):
                raise RuntimeError(
                    f"火山 TTS 合成失败: code={code}, message={chunk.get('message')}"
                )

            data = chunk.get("data")
            if data:
                audio_chunks.append(base64.b64decode(data))

            if chunk.get("usage"):
                usage = chunk["usage"]

        if not audio_chunks:
            raise RuntimeError("火山 TTS 未返回音频数据")

        return SynthesisResult(
            audio=b"".join(audio_chunks),
            logid=response.headers.get("X-Tt-Logid"),
            usage=usage,
        )

    def _build_payload(
        self,
        *,
        text: str,
        speaker: str,
        language: str | None,
        context_text: str | None,
        section_id: str | None,
        emotion: str | None,
        use_tag_parser: bool = False,
        additions_extra: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        additions: dict[str, Any] = dict(additions_extra or {})
        explicit = language_to_explicit(language) if language else None
        if explicit and "explicit_language" not in additions:
            additions["explicit_language"] = explicit
        if context_text:
            additions["context_texts"] = [context_text]
        if section_id:
            additions["section_id"] = section_id
        if use_tag_parser:
            additions["use_tag_parser"] = True

        audio_params: dict[str, Any] = {
            "format": self.settings.audio_format,
            "sample_rate": self.settings.sample_rate,
        }
        if self.settings.speech_rate != 0:
            audio_params["speech_rate"] = self.settings.speech_rate
        if self.settings.loudness_rate != 0:
            audio_params["loudness_rate"] = self.settings.loudness_rate
        if emotion:
            audio_params["emotion"] = emotion

        if self.settings.pitch_rate != 0:
            post_process = additions.setdefault("post_process", {})
            if isinstance(post_process, dict):
                post_process["pitch"] = self.settings.pitch_rate

        req_params: dict[str, Any] = {
            "text": text,
            "speaker": speaker,
            "audio_params": audio_params,
        }
        if additions:
            # V3 API expects additions as a JSON string, not a nested object.
            req_params["additions"] = json.dumps(additions, ensure_ascii=False)

        return {
            "user": {"uid": self.settings.uid},
            "req_params": req_params,
        }


def new_section_id() -> str:
    return str(uuid.uuid4())
