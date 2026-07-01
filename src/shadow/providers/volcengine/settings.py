from __future__ import annotations

import os
from pathlib import Path

import yaml
from dotenv import load_dotenv

from shadow.paths import PROJECT_ROOT, PROVIDERS_CONFIG_DIR


def _require(name: str, value: str | None) -> str:
    if not value or not value.strip():
        raise ValueError(
            f"缺少环境变量 {name}。请复制 .env.example 为 .env 并填写对应值。"
        )
    return value.strip()


class VolcengineSettings:
    """火山引擎豆包 TTS 专用配置。"""

    name = "volcengine"

    def __init__(self, env_file: Path | None = None) -> None:
        load_dotenv(env_file or PROJECT_ROOT / ".env")

        self.api_key = os.getenv("VOLCENGINE_API_KEY", "").strip() or None
        self.app_id = os.getenv("VOLCENGINE_APP_ID", "").strip() or None
        self.access_key = os.getenv("VOLCENGINE_ACCESS_KEY", "").strip() or None
        self.access_token = (
            os.getenv("VOLCENGINE_ACCESS_TOKEN", "").strip()
            or os.getenv("VOLCENGINE_ACCESS_KEY", "").strip()
            or None
        )

        self.resource_id = os.getenv("VOLCENGINE_RESOURCE_ID", "seed-tts-2.0").strip()
        self.clone_resource_id = os.getenv(
            "VOLCENGINE_CLONE_RESOURCE_ID", "seed-icl-2.0"
        ).strip()
        self.clone_model_type = _optional_int_env("VOLCENGINE_CLONE_MODEL_TYPE", 4)
        self.clone_base_url = os.getenv(
            "VOLCENGINE_CLONE_BASE_URL", "https://openspeech.bytedance.com"
        ).strip().rstrip("/")
        self.clone_list_url = os.getenv("VOLCENGINE_CLONE_LIST_URL", "").strip() or None
        self.tts_url = os.getenv(
            "VOLCENGINE_TTS_URL",
            "https://openspeech.bytedance.com/api/v3/tts/unidirectional",
        ).strip()
        self.uid = os.getenv("VOLCENGINE_UID", "shadow-tts-test").strip()
        self.audio_format = os.getenv("VOLCENGINE_AUDIO_FORMAT", "mp3").strip()
        self.sample_rate = int(os.getenv("VOLCENGINE_SAMPLE_RATE", "24000"))
        self.speech_rate = _optional_int_env("VOLCENGINE_SPEECH_RATE", 0)
        self.loudness_rate = _optional_int_env("VOLCENGINE_LOUDNESS_RATE", 0)
        self.pitch_rate = _optional_int_env("VOLCENGINE_PITCH_RATE", 0)
        self.default_speaker = os.getenv(
            "VOLCENGINE_DEFAULT_SPEAKER",
            "zh_female_xiaohe_uranus_bigtts",
        ).strip()

        voices_path = PROVIDERS_CONFIG_DIR / "volcengine" / "voices.yaml"
        self.voices_config = self._load_voices(voices_path)

    @staticmethod
    def _load_voices(path: Path) -> dict:
        if not path.exists():
            return {"defaults": {}, "characters": {}}
        with path.open(encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        return {
            "defaults": data.get("defaults") or {},
            "characters": data.get("characters") or {},
        }

    def ensure_auth(self) -> None:
        if self.api_key:
            return
        if self.app_id and self.access_key:
            return
        raise ValueError(
            "火山引擎鉴权未配置：请设置 VOLCENGINE_API_KEY（新版），"
            "或同时设置 VOLCENGINE_APP_ID + VOLCENGINE_ACCESS_KEY（旧版）。"
        )

    def build_headers(self, request_id: str | None = None) -> dict[str, str]:
        self.ensure_auth()
        import uuid

        headers: dict[str, str] = {
            "Content-Type": "application/json",
            "X-Api-Resource-Id": self.resource_id,
            "X-Api-Request-Id": request_id or str(uuid.uuid4()),
        }
        if self.api_key:
            headers["X-Api-Key"] = self.api_key
        else:
            headers["X-Api-App-Id"] = _require("VOLCENGINE_APP_ID", self.app_id)
            headers["X-Api-Access-Key"] = _require(
                "VOLCENGINE_ACCESS_KEY", self.access_key
            )
        return headers

    def ensure_clone_auth(self) -> None:
        if not self.app_id:
            raise ValueError(
                "声音复刻训练需要 VOLCENGINE_APP_ID。"
                "请在 .env 中填写火山控制台应用 App ID。"
            )
        if not self.access_token:
            raise ValueError(
                "声音复刻训练需要 VOLCENGINE_ACCESS_TOKEN（或 VOLCENGINE_ACCESS_KEY）。"
            )

    def build_clone_headers(self) -> dict[str, str]:
        self.ensure_clone_auth()
        return {
            "Content-Type": "application/json",
            "Authorization": f"Bearer;{self.access_token}",
            "Resource-Id": self.clone_resource_id,
        }

    def resolve_tts_resource_id(self, speaker: str) -> str:
        if speaker.startswith("S_"):
            return self.clone_resource_id
        return self.resource_id

    def resolve_speaker(self, character_id: str, language: str, gender: str) -> str:
        characters = self.voices_config.get("characters", {})
        if character_id in characters:
            return str(characters[character_id])

        defaults = self.voices_config.get("defaults", {})
        lang_defaults = defaults.get(language) or defaults.get(language.split("-")[0])
        if isinstance(lang_defaults, dict):
            gender_key = _normalize_gender(gender)
            if gender_key and gender_key in lang_defaults:
                return str(lang_defaults[gender_key])

        return self.default_speaker


def _optional_int_env(name: str, default: int = 0) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    return int(raw)


def _normalize_gender(gender: str) -> str:
    g = gender.strip().lower()
    if g in {"女", "female", "f"}:
        return "female"
    if g in {"男", "male", "m"}:
        return "male"
    return ""


def language_to_explicit(language: str) -> str | None:
    mapping = {
        "zh-CN": "zh",
        "zh": "zh",
        "ja-JP": "ja",
        "ja": "ja",
        "en-US": "en",
        "en": "en",
    }
    return mapping.get(language) or mapping.get(language.split("-")[0])
