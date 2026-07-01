from __future__ import annotations

from shadow.providers.base import TTSProvider
from shadow.providers.cartesia import CartesiaProvider
from shadow.providers.volcengine import VolcengineProvider

_PROVIDERS: dict[str, type[TTSProvider]] = {
    VolcengineProvider.name: VolcengineProvider,
    CartesiaProvider.name: CartesiaProvider,
}


def list_providers() -> list[tuple[str, str]]:
    return [(cls.name, cls.display_name) for cls in _PROVIDERS.values()]


def get_provider(name: str) -> TTSProvider:
    key = name.strip().lower()
    if key not in _PROVIDERS:
        available = ", ".join(sorted(_PROVIDERS))
        raise ValueError(f"未知 provider: {name!r}，可用: {available}")
    return _PROVIDERS[key]()
