from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from shadow.paths import REFERENCES_ROOT

from .models import CharacterRefs, RefAsset, ScriptRefs

_PROVIDER = "volcengine"
_CHARACTERS_DIR = REFERENCES_ROOT / _PROVIDER / "characters"
_SCRIPTS_DIR = REFERENCES_ROOT / _PROVIDER / "scripts"


def load_character_refs(character_id: str) -> CharacterRefs | None:
    manifest_path = _CHARACTERS_DIR / character_id / "manifest.yaml"
    if not manifest_path.exists():
        return None

    data = _read_yaml(manifest_path)
    volc = data.get("volcengine") or {}
    clone = volc.get("clone") or {}

    assets: dict[str, RefAsset] = {}
    for ref_id, ref_data in (volc.get("refs") or {}).items():
        asset = _parse_ref_asset(ref_id, ref_data, manifest_path.parent)
        if asset:
            assets[ref_id] = asset

    return CharacterRefs(
        character_id=character_id,
        display_name=data.get("display_name", ""),
        speaker=volc.get("speaker"),
        clone_speaker_id=clone.get("speaker_id"),
        assets=assets,
        source_path=manifest_path,
    )


def load_script_refs(script_id: str) -> ScriptRefs | None:
    manifest_path = _SCRIPTS_DIR / script_id / "manifest.yaml"
    if not manifest_path.exists():
        return None

    data = _read_yaml(manifest_path)
    volc = data.get("volcengine") or {}
    session = volc.get("session") or {}

    scene_asset = None
    scene = volc.get("scene")
    if scene:
        scene_asset = _parse_ref_asset("scene", scene, manifest_path.parent)

    line_assets: dict[str, dict[str, RefAsset]] = {}
    for line_id, line_data in (volc.get("lines") or {}).items():
        refs = line_data.get("refs") or {}
        parsed: dict[str, RefAsset] = {}
        for ref_id, ref_data in refs.items():
            asset = _parse_ref_asset(ref_id, ref_data, manifest_path.parent)
            if asset:
                parsed[ref_id] = asset
        line_meta = {k: v for k, v in line_data.items() if k != "refs"}
        if line_meta:
            parsed["_line_meta"] = RefAsset(
                ref_id="_line_meta",
                ref_type="meta",
                meta=line_meta,
            )
        if parsed:
            line_assets[line_id] = parsed

    return ScriptRefs(
        script_id=script_id,
        scene_asset=scene_asset,
        line_assets=line_assets,
        reuse_section_id=session.get("reuse_section_id", True),
        source_path=manifest_path,
    )


def list_reference_scripts() -> list[Path]:
    root = _SCRIPTS_DIR
    if not root.exists():
        return []
    return sorted(p / "manifest.yaml" for p in root.iterdir() if p.is_dir())


def list_reference_characters() -> list[Path]:
    root = _CHARACTERS_DIR
    if not root.exists():
        return []
    return sorted(p / "manifest.yaml" for p in root.iterdir() if p.is_dir())


def _read_yaml(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _parse_ref_asset(ref_id: str, data: dict[str, Any], base_dir: Path) -> RefAsset | None:
    if not data:
        return None

    ref_type = str(data.get("type", "text"))
    path_value = data.get("file") or data.get("path")
    resolved_path = (base_dir / path_value).resolve() if path_value else None

    description = str(data.get("description", ""))
    description_file = data.get("description_file")
    if description_file:
        desc_path = base_dir / description_file
        if desc_path.exists():
            description = desc_path.read_text(encoding="utf-8").strip()

    inline = str(data.get("inline", ""))
    if not inline and ref_type == "text" and resolved_path and resolved_path.exists():
        inline = resolved_path.read_text(encoding="utf-8").strip()

    api_fields = tuple(data.get("api_fields") or _default_api_fields(ref_type, data))

    return RefAsset(
        ref_id=ref_id,
        ref_type=ref_type,
        path=resolved_path,
        inline=inline,
        description=description,
        purpose=str(data.get("purpose", "")),
        api_fields=api_fields,
        meta={k: v for k, v in data.items() if k not in {
            "type", "file", "path", "inline", "description", "description_file",
            "purpose", "api_fields",
        }},
    )


def _default_api_fields(ref_type: str, data: dict[str, Any]) -> list[str]:
    if data.get("api_fields"):
        return list(data["api_fields"])
    if ref_type == "text":
        return ["context_texts"]
    if ref_type == "image":
        return ["context_texts"]
    if ref_type == "audio":
        purpose = str(data.get("purpose", ""))
        if purpose == "voice_clone":
            return ["speaker"]
        return ["context_texts"]
    return []
