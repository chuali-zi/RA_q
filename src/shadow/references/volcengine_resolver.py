from __future__ import annotations

import re

from shadow.core.models import Character, DialogueLine, Script

from .loader import load_character_refs, load_script_refs
from .models import CharacterRefs, RefAsset, ResolvedVolcengineRefs, ScriptRefs


def resolve_volcengine_line_at_index(
    script: Script,
    line: DialogueLine,
    line_index: int,
    *,
    character: Character | None = None,
    script_refs: ScriptRefs | None = None,
    character_refs: CharacterRefs | None = None,
) -> ResolvedVolcengineRefs:
    """按脚本内行序解析参考；每句都保留完整 prompt 参考。"""
    script_refs = script_refs or load_script_refs(script.meta.script_id)
    return resolve_volcengine_line(
        script,
        line,
        character=character,
        script_refs=script_refs,
        character_refs=character_refs,
        include_scene=True,
    )


def resolve_volcengine_line(
    script: Script,
    line: DialogueLine,
    *,
    character: Character | None = None,
    script_refs: ScriptRefs | None = None,
    character_refs: CharacterRefs | None = None,
    include_scene: bool = True,
) -> ResolvedVolcengineRefs:
    script_refs = script_refs or load_script_refs(script.meta.script_id)
    character_refs = character_refs or load_character_refs(line.character_id)

    result = ResolvedVolcengineRefs()
    context_parts: list[str] = []

    if include_scene and script_refs and script_refs.scene_asset:
        _apply_asset(script_refs.scene_asset, context_parts, result)

    if character_refs:
        if character_refs.clone_speaker_id:
            result.speaker_override = character_refs.clone_speaker_id
            result.applied_refs.append("clone.speaker_id")
        elif character_refs.speaker:
            result.speaker_override = character_refs.speaker

        for asset in character_refs.assets.values():
            _apply_asset(asset, context_parts, result)

    line_assets: dict = {}
    if script_refs:
        line_assets = script_refs.line_assets.get(line.line_id, {})
        for ref_id, asset in line_assets.items():
            if ref_id == "_line_meta":
                continue
            _apply_asset(asset, context_parts, result)

        meta_asset = line_assets.get("_line_meta")
        if meta_asset:
            _apply_line_meta(meta_asset.meta, context_parts, result)

    _apply_line_script_hints(line, line_assets, context_parts, result)

    has_structured_refs = bool(
        (script_refs and (script_refs.scene_asset or line_assets))
        or (character_refs and character_refs.assets)
    )
    if not has_structured_refs and character and character.voice_note:
        context_parts.append(f"角色设定：{character.voice_note}")
        result.applied_refs.append("script.voice_note")

    if context_parts:
        # 官方文档：context_texts 列表仅第一个元素生效，合并为单条指令
        result.context_text = _join_context_parts(context_parts)

    return result


def _apply_asset(asset: RefAsset, context_parts: list[str], result: ResolvedVolcengineRefs) -> None:
    if asset.ref_type == "audio" and asset.purpose == "voice_clone":
        result.warnings.append(
            f"参考 [{asset.ref_id}] 为声音复刻训练素材，合成时需使用训练后的 speaker_id，"
            f"不会随请求上传音频文件。"
        )
        result.applied_refs.append(f"audio:{asset.ref_id}(clone_training_only)")
        return

    text_value = asset.inline or asset.description
    if asset.ref_type == "image":
        if text_value:
            context_parts.append(f"画面参考：{text_value}")
            result.applied_refs.append(f"image:{asset.ref_id}->context_texts")
        elif asset.path:
            result.warnings.append(
                f"图片参考 [{asset.ref_id}] 未配置 description/description_file，"
                "火山 TTS API 不支持直传图片，请补充文本描述。"
            )
        return

    if "context_texts" in asset.api_fields and text_value:
        context_parts.append(text_value)
        result.applied_refs.append(f"{asset.ref_type}:{asset.ref_id}->context_texts")
        return

    if asset.path and not text_value:
        result.warnings.append(f"参考 [{asset.ref_id}] 文件存在但无可用于 API 的文本内容。")


def _apply_line_meta(
    meta: dict,
    context_parts: list[str],
    result: ResolvedVolcengineRefs,
) -> None:
    voice_tag = meta.get("voice_tag")
    if voice_tag:
        context_parts.append(_voice_tag_to_context(str(voice_tag)))
        result.applied_refs.append("line.voice_tag->context_texts")
    if meta.get("use_tag_parser"):
        result.warnings.append(
            "manifest 中 use_tag_parser 已弃用：voice_tag 仅注入 context_texts，不再写入台词 text。"
        )

    if meta.get("text"):
        result.text_override = str(meta["text"])


def _voice_tag_to_context(voice_tag: str) -> str:
    tag = voice_tag.strip()
    if tag.startswith("[") and tag.endswith("]"):
        tag = tag[1:-1].strip()
    return tag


def _line_has_manifest_refs(line_assets: dict) -> bool:
    return any(key != "_line_meta" for key in line_assets)


def _line_has_voice_tag(line_assets: dict) -> bool:
    meta_asset = line_assets.get("_line_meta")
    return bool(meta_asset and meta_asset.meta.get("voice_tag"))


def _apply_line_script_hints(
    line: DialogueLine,
    line_assets: dict,
    context_parts: list[str],
    result: ResolvedVolcengineRefs,
) -> None:
    if line.emotion:
        context_parts.append(f"请用{line.emotion}的语气说话")
        result.applied_refs.append("script.emotion")
    if line.direction:
        context_parts.append(_clean_prompt_hint(line.direction))
        result.applied_refs.append("script.direction")


def _join_context_parts(parts: list[str]) -> str:
    normalized = _dedupe_parts(parts)
    if not normalized:
        return ""
    text = "。".join(part.rstrip("。.!！?？") for part in normalized)
    if not text.endswith("。"):
        text += "。"
    return text


def _dedupe_parts(parts: list[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for part in parts:
        normalized = _clean_prompt_hint(part)
        if not normalized:
            continue
        key = _dedupe_key(normalized)
        if key in seen:
            continue
        seen.add(key)
        ordered.append(normalized)
    return ordered


def _clean_prompt_hint(value: str) -> str:
    return re.sub(r"[*_`]+", "", value.strip())


def _dedupe_key(value: str) -> str:
    text = _clean_prompt_hint(value)
    return re.sub(r"[\s，,。.!！?？；;：:#「」“”\"'（）()\[\]]+", "", text)
