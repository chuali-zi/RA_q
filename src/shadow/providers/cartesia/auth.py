from __future__ import annotations

from shadow.paths import PROVIDERS_CONFIG_DIR
from shadow.providers.auth import AuthReport, mask_secret

from .settings import CartesiaSettings


_SENSITIVE_HEADER_KEYS = frozenset({"Authorization"})


def verify_cartesia_auth(settings: CartesiaSettings | None = None) -> AuthReport:
    """Local auth check: read .env and build headers without calling Cartesia."""
    settings = settings or CartesiaSettings()

    try:
        settings.ensure_auth()
        headers = settings.build_headers()
    except ValueError as exc:
        return AuthReport(
            provider="cartesia",
            ok=False,
            auth_mode=_detect_auth_mode(settings),
            message=str(exc),
        )

    voices_path = PROVIDERS_CONFIG_DIR / "cartesia" / "voices.yaml"
    config = {
        "base_url": settings.base_url,
        "tts_url": settings.tts_bytes_url,
        "api_version": settings.api_version,
        "model_id": settings.model_id,
        "audio_format": settings.audio_format,
        "sample_rate": settings.sample_rate,
        "bit_rate": settings.bit_rate,
        "raw_encoding": settings.raw_encoding,
        "speed": settings.speed,
        "volume": settings.volume,
        "default_voice_id": settings.default_voice_id or "(未设置)",
        "default_female_voice_id": settings.default_female_voice_id or "(未设置)",
        "default_male_voice_id": settings.default_male_voice_id or "(未设置)",
        "voices_config": str(voices_path),
        "character_mappings": len(settings.voices_config.get("characters", {})),
    }

    headers_preview = {
        key: mask_secret(value) if key in _SENSITIVE_HEADER_KEYS else value
        for key, value in headers.items()
    }

    return AuthReport(
        provider="cartesia",
        ok=True,
        auth_mode="api_key",
        message="鉴权配置完整（本地校验通过，未调用远程 API）",
        config=config,
        headers_preview=headers_preview,
    )


def _detect_auth_mode(settings: CartesiaSettings) -> str:
    if settings.api_key:
        return "api_key"
    return "unset"
