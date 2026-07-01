from __future__ import annotations

import re
from pathlib import Path

from .models import Character, DialogueLine, Script, ScriptMeta

_SECTION_RE = re.compile(r"^##\s+(.+?)\s*$", re.MULTILINE)


def load_script(path: Path | str) -> Script:
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    sections = _split_sections(text)

    meta = _parse_meta(sections.get("Meta", ""))
    characters = _parse_characters(sections.get("Characters", ""))
    lines = _parse_dialogue(sections.get("Dialogue", ""))

    if not meta.script_id:
        raise ValueError(f"{path}: Meta 表缺少 script_id")
    if not lines:
        raise ValueError(f"{path}: Dialogue 表为空或解析失败")

    return Script(
        meta=meta,
        characters=tuple(characters),
        lines=tuple(lines),
        source_path=str(path.resolve()),
    )


def list_scripts(scripts_dir: Path) -> list[Path]:
    if not scripts_dir.exists():
        return []
    return sorted(scripts_dir.glob("*.md"))


def _split_sections(text: str) -> dict[str, str]:
    matches = list(_SECTION_RE.finditer(text))
    sections: dict[str, str] = {}
    for i, match in enumerate(matches):
        name = match.group(1).strip()
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        sections[name] = text[start:end]
    return sections


def _parse_markdown_table(section_text: str) -> list[list[str]]:
    rows: list[list[str]] = []
    for raw_line in section_text.splitlines():
        line = raw_line.strip()
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if not cells:
            continue
        if all(set(cell) <= {"-", ":", " "} for cell in cells):
            continue
        rows.append(cells)
    return rows


def _parse_meta(section_text: str) -> ScriptMeta:
    table = _parse_markdown_table(section_text)
    raw: dict[str, str] = {}
    for row in table:
        if len(row) < 2:
            continue
        key = _clean_cell(row[0])
        value = _clean_cell(row[1])
        raw[key] = value

    duration = raw.get("target_duration_sec")
    return ScriptMeta(
        script_id=raw.get("script_id", ""),
        title=raw.get("title", ""),
        source=raw.get("source", ""),
        language=raw.get("language", "zh-CN"),
        scene=raw.get("scene", ""),
        target_duration_sec=float(duration) if duration else None,
        note=raw.get("note", ""),
        raw=raw,
    )


def _parse_characters(section_text: str) -> list[Character]:
    table = _parse_markdown_table(section_text)
    if not table:
        return []

    header = [h.lower() for h in table[0]]
    characters: list[Character] = []
    for row in table[1:]:
        data = {header[i]: _clean_cell(row[i]) for i in range(min(len(header), len(row)))}
        character_id = data.get("character_id", "")
        if not character_id:
            continue
        characters.append(
            Character(
                character_id=character_id,
                name=data.get("name", ""),
                gender=data.get("gender", ""),
                age_hint=data.get("age_hint", ""),
                voice_note=data.get("voice_note", ""),
            )
        )
    return characters


def _parse_dialogue(section_text: str) -> list[DialogueLine]:
    table = _parse_markdown_table(section_text)
    if not table:
        return []

    header = [h.lower() for h in table[0]]
    lines: list[DialogueLine] = []
    for row in table[1:]:
        data = {header[i]: _clean_cell(row[i]) for i in range(min(len(header), len(row)))}
        line_id = data.get("line_id", "")
        text = data.get("text", "")
        if not line_id or not text:
            continue
        est = data.get("est_sec")
        lines.append(
            DialogueLine(
                line_id=line_id,
                character_id=data.get("character_id", ""),
                text=text,
                emotion=data.get("emotion", ""),
                direction=data.get("direction", ""),
                est_sec=float(est) if est else None,
            )
        )
    return lines


def _clean_cell(value: str) -> str:
    value = value.strip()
    if value.startswith("`") and value.endswith("`"):
        return value[1:-1]
    return value
