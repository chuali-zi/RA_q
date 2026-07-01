from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


def mask_secret(value: str, *, visible: int = 4) -> str:
    value = value.strip()
    if not value:
        return "(未设置)"
    if len(value) <= visible * 2:
        return "*" * len(value)
    return f"{value[:visible]}...{value[-visible:]}"


@dataclass(frozen=True)
class AuthReport:
    provider: str
    ok: bool
    auth_mode: str
    message: str
    config: dict[str, Any] = field(default_factory=dict)
    headers_preview: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "provider": self.provider,
            "ok": self.ok,
            "auth_mode": self.auth_mode,
            "message": self.message,
            "config": self.config,
            "headers_preview": self.headers_preview,
        }
