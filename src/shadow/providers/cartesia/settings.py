from __future__ import annotations

import os
from pathlib import Path

import yaml
from dotenv import load_dotenv

from shadow.paths import PROJECT_ROOT, PROVIDERS_CONFIG_DIR


class CartesiaSettings:
    """Cartesia Sonic TTS provider settings."""

    name = "cartesia"

    def __init__(self, env_file: Path | None = None) -> None:
        load_dotenv(env_file or PROJECT_ROOT / ".env")

        self.api_key = os.getenv("CARTESIA_API_KEY", "").strip() or None
        self.base_url = os.getenv("CARTESIA_BASE_URL", "https://api.cartesia.ai").strip().rstrip("/")
        self.api_version = os.getenv("CARTESIA_VERSION", "2026-03-01").strip()
        self.model_id = os.getenv("CARTESIA_MODEL_ID", "sonic-3.5").strip()
        self.default_voice_id = os.getenv("CARTESIA_DEFAULT_VOICE_ID", "").strip() or None
        self.default_female_voice_id = (
            os.getenv("CARTESIA_DEFAULT_FEMALE_VOICE_ID", "").strip() or None
        )
        self.default_male_voice_id = (
            os.getenv("CARTESIA_DEFAULT_MALE_VOICE_ID", "").strip() or None
        )

        self.audio_format = os.getenv("CARTESIA_AUDIO_FORMAT", "mp3").strip().lower()
        self.sample_rate = int(os.getenv("CARTESIA_SAMPLE_RATE", "44100"))
        self.bit_rate = int(os.getenv("CARTESIA_BIT_RATE", "128000"))
        self.raw_encoding = os.getenv("CARTESIA_RAW_ENCODING", "pcm_s16le").strip()
        self.speed = _optional_float_env("CARTESIA_SPEED", 1.0)
        self.volume = _optional_float_env("CARTESIA_VOLUME", 1.0)

        voices_path = PROVIDERS_CONFIG_DIR / "cartesia" / "voices.yaml"
        self.voices_config = self._load_voices(voices_path)

    @property
    def tts_bytes_url(self) -> str:
        return f"{self.base_url}/tts/bytes"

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
        raise ValueError("Cartesia 鉴权未配置：请在 .env 中设置 CARTESIA_API_KEY。")

    def ensure_voice_id(self, voice_id: str | None) -> str:
        if voice_id and voice_id != "UNCONFIGURED":
            return voice_id
        raise ValueError(
            "Cartesia voice_id 未配置：请设置 CARTESIA_DEFAULT_FEMALE_VOICE_ID / "
            "CARTESIA_DEFAULT_MALE_VOICE_ID 或 CARTESIA_DEFAULT_VOICE_ID，"
            "也可以在 config/providers/cartesia/voices.yaml 为角色/语言配置 voice id。"
        )

    def build_headers(self) -> dict[str, str]:
        self.ensure_auth()
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Cartesia-Version": self.api_version,
            "Content-Type": "application/json",
        }

    def build_output_format(self) -> dict:
        if self.audio_format == "mp3":
            return {
                "container": "mp3",
                "sample_rate": self.sample_rate,
                "bit_rate": self.bit_rate,
            }
        if self.audio_format == "wav":
            return {
                "container": "wav",
                "encoding": self.raw_encoding,
                "sample_rate": self.sample_rate,
            }
        raise ValueError(
            f"Cartesia 暂不支持输出格式: {self.audio_format}（当前支持 mp3、wav）"
        )

    def build_generation_config(self, emotion: str | None = None) -> dict:
        config: dict[str, float | str] = {}
        if self.speed != 1.0:
            config["speed"] = self.speed
        if self.volume != 1.0:
            config["volume"] = self.volume
        mapped_emotion = cartesia_emotion(emotion or "")
        if mapped_emotion:
            config["emotion"] = mapped_emotion
        return config

    def resolve_voice_id(self, character_id: str, language: str, gender: str) -> str:
        characters = self.voices_config.get("characters", {})
        if character_id in characters:
            return str(characters[character_id])

        defaults = self.voices_config.get("defaults", {})
        lang_defaults = defaults.get(language) or defaults.get(language.split("-")[0])
        if isinstance(lang_defaults, dict):
            gender_key = _normalize_gender(gender)
            if gender_key and gender_key in lang_defaults:
                return str(lang_defaults[gender_key])
            if "default" in lang_defaults:
                return str(lang_defaults["default"])
        elif isinstance(lang_defaults, str):
            return lang_defaults

        gender_key = _normalize_gender(gender)
        if gender_key == "female" and self.default_female_voice_id:
            return self.default_female_voice_id
        if gender_key == "male" and self.default_male_voice_id:
            return self.default_male_voice_id

        return self.default_voice_id or "UNCONFIGURED"


def _optional_float_env(name: str, default: float) -> float:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    return float(raw)


def _normalize_gender(gender: str) -> str:
    g = gender.strip().lower()
    if g in {"女", "female", "f"}:
        return "female"
    if g in {"男", "male", "m"}:
        return "male"
    return ""


def language_to_cartesia(language: str) -> str | None:
    mapping = {
        "zh-CN": "zh",
        "zh": "zh",
        "ja-JP": "ja",
        "ja": "ja",
        "en-US": "en",
        "en": "en",
        "ko-KR": "ko",
        "ko": "ko",
    }
    return mapping.get(language) or mapping.get(language.split("-")[0])


def cartesia_emotion(emotion: str) -> str | None:
    normalized = emotion.strip().lower()
    exact = {
        "": None,
        "neutral": "neutral",
        "calm": "calm",
        "happy": "happy",
        "excited": "excited",
        "angry": "angry",
        "sad": "sad",
        "scared": "scared",
        "content": "content",
        "surprised": "surprised",
        "confident": "confident",
        "determined": "determined",
        "平静": "calm",
        "开心": "happy",
        "兴奋": "excited",
        "愤怒": "angry",
        "怒": "angry",
        "悲伤": "sad",
        "害怕": "scared",
        "惊讶": "surprised",
        "坚定": "determined",
    }
    if normalized in exact:
        return exact[normalized]

    substring_priority = (
        ("怒", "angry"),
        ("讥讽", "sarcastic"),
        ("嘲讽", "sarcastic"),
        ("爆发", "determined"),
        ("铮铮", "determined"),
        ("决绝", "determined"),
        ("坚定", "determined"),
        ("冷峻", "distant"),
        ("冷淡", "distant"),
        ("居高临下", "distant"),
        ("平静", "calm"),
        ("克制", "calm"),
        ("悲", "sad"),
        ("害怕", "scared"),
        ("惊", "surprised"),
    )
    for needle, mapped in substring_priority:
        if needle in normalized:
            return mapped
    return None
