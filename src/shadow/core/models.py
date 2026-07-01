from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ScriptMeta:
    script_id: str
    title: str
    source: str = ""
    language: str = "zh-CN"
    scene: str = ""
    target_duration_sec: float | None = None
    note: str = ""
    raw: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Character:
    character_id: str
    name: str
    gender: str = ""
    age_hint: str = ""
    voice_note: str = ""


@dataclass(frozen=True)
class DialogueLine:
    line_id: str
    character_id: str
    text: str
    emotion: str = ""
    direction: str = ""
    est_sec: float | None = None


@dataclass(frozen=True)
class Script:
    meta: ScriptMeta
    characters: tuple[Character, ...]
    lines: tuple[DialogueLine, ...]
    source_path: str = ""

    def character_map(self) -> dict[str, Character]:
        return {c.character_id: c for c in self.characters}

    def to_dict(self) -> dict[str, Any]:
        return {
            "meta": {
                "script_id": self.meta.script_id,
                "title": self.meta.title,
                "source": self.meta.source,
                "language": self.meta.language,
                "scene": self.meta.scene,
                "target_duration_sec": self.meta.target_duration_sec,
                "note": self.meta.note,
            },
            "characters": [
                {
                    "character_id": c.character_id,
                    "name": c.name,
                    "gender": c.gender,
                    "age_hint": c.age_hint,
                    "voice_note": c.voice_note,
                }
                for c in self.characters
            ],
            "lines": [
                {
                    "line_id": line.line_id,
                    "character_id": line.character_id,
                    "text": line.text,
                    "emotion": line.emotion,
                    "direction": line.direction,
                    "est_sec": line.est_sec,
                }
                for line in self.lines
            ],
        }
