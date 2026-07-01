from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class RefAsset:
    """单条参考素材。"""

    ref_id: str
    ref_type: str  # text | audio | image
    path: Path | None = None
    inline: str = ""
    description: str = ""
    purpose: str = ""
    api_fields: tuple[str, ...] = ()
    meta: dict[str, Any] = field(default_factory=dict)

    def exists(self) -> bool:
        if self.inline.strip():
            return True
        if self.description.strip():
            return True
        return self.path is not None and self.path.exists()


@dataclass
class CharacterRefs:
    character_id: str
    display_name: str = ""
    speaker: str | None = None
    clone_speaker_id: str | None = None
    assets: dict[str, RefAsset] = field(default_factory=dict)
    source_path: Path | None = None


@dataclass
class ScriptRefs:
    script_id: str
    scene_asset: RefAsset | None = None
    line_assets: dict[str, dict[str, RefAsset]] = field(default_factory=dict)
    reuse_section_id: bool = True
    source_path: Path | None = None


@dataclass
class ResolvedVolcengineRefs:
    """解析后、可直接映射到火山 API 的参考信息。"""

    context_text: str | None = None
    text_override: str | None = None
    speaker_override: str | None = None
    additions: dict[str, Any] = field(default_factory=dict)
    applied_refs: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def final_text(self, line_text: str) -> str:
        return self.text_override or line_text
