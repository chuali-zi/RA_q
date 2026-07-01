from __future__ import annotations

from shadow.paths import PROVIDERS_CONFIG_DIR
from shadow.providers.auth import AuthReport, mask_secret

from .settings import VolcengineSettings

_SENSITIVE_HEADER_KEYS = frozenset({"X-Api-Key", "X-Api-Access-Key"})


def verify_volcengine_auth(settings: VolcengineSettings | None = None) -> AuthReport:
    """本地鉴权检查：读取 .env、校验必填项、构建请求头。不发起网络请求。"""
    settings = settings or VolcengineSettings()

    try:
        settings.ensure_auth()
        headers = settings.build_headers()
    except ValueError as exc:
        return AuthReport(
            provider="volcengine",
            ok=False,
            auth_mode=_detect_auth_mode(settings),
            message=str(exc),
        )

    auth_mode = _detect_auth_mode(settings)
    voices_path = PROVIDERS_CONFIG_DIR / "volcengine" / "voices.yaml"

    config = {
        "auth_mode": auth_mode,
        "resource_id": settings.resource_id,
        "tts_url": settings.tts_url,
        "uid": settings.uid,
        "audio_format": settings.audio_format,
        "sample_rate": settings.sample_rate,
        "speech_rate": settings.speech_rate,
        "loudness_rate": settings.loudness_rate,
        "pitch_rate": settings.pitch_rate,
        "default_speaker": settings.default_speaker,
        "voices_config": str(voices_path),
        "character_mappings": len(settings.voices_config.get("characters", {})),
    }
    if auth_mode == "api_key":
        config["api_key"] = mask_secret(settings.api_key or "")
    else:
        config["app_id"] = settings.app_id
        config["access_key"] = mask_secret(settings.access_key or "")

    try:
        settings.ensure_clone_auth()
        config["clone_auth"] = "configured"
        config["clone_resource_id"] = settings.clone_resource_id
        config["clone_base_url"] = settings.clone_base_url
    except ValueError as exc:
        config["clone_auth"] = str(exc)

    headers_preview = {
        key: mask_secret(value) if key in _SENSITIVE_HEADER_KEYS else value
        for key, value in headers.items()
    }

    return AuthReport(
        provider="volcengine",
        ok=True,
        auth_mode=auth_mode,
        message="鉴权配置完整（本地校验通过，未调用远程 API）",
        config=config,
        headers_preview=headers_preview,
    )


def _detect_auth_mode(settings: VolcengineSettings) -> str:
    if settings.api_key:
        return "api_key"
    if settings.app_id and settings.access_key:
        return "app_id_access_key"
    return "unset"
