from __future__ import annotations

import json
from pathlib import Path

from shadow.audio import concat_audio_files
from shadow.core.models import Script
from shadow.providers.base import LineOutput, TTSProvider
from shadow.references import load_script_refs, resolve_volcengine_line_at_index
from shadow.settings import AppSettings

from .auth import verify_cartesia_auth
from .client import CartesiaTTSClient
from .settings import CartesiaSettings, cartesia_emotion


class CartesiaProvider(TTSProvider):
    name = "cartesia"
    display_name = "Cartesia · Sonic 3.5"

    def __init__(
        self,
        settings: CartesiaSettings | None = None,
        app_settings: AppSettings | None = None,
    ) -> None:
        self.settings = settings or CartesiaSettings()
        self.app_settings = app_settings or AppSettings()

    def verify_auth(self):
        return verify_cartesia_auth(self.settings)

    def synthesize_script(
        self,
        script: Script,
        *,
        output_dir: Path | None = None,
        dry_run: bool = False,
    ) -> list[LineOutput]:
        output_dir = output_dir or self.app_settings.script_output_dir(
            self.name, script.source_path
        )
        lines_dir = output_dir / "lines"
        lines_dir.mkdir(parents=True, exist_ok=True)
        if not dry_run:
            self.settings.ensure_auth()

        character_map = script.character_map()
        script_refs = load_script_refs(script.meta.script_id)
        client = CartesiaTTSClient(self.settings)
        results: list[LineOutput] = []
        manifest_lines: list[dict] = []

        for line_index, line in enumerate(script.lines):
            character = character_map.get(line.character_id)
            gender = character.gender if character else ""
            voice_id = self.settings.resolve_voice_id(
                line.character_id,
                script.meta.language,
                gender,
            )
            resolved_refs = resolve_volcengine_line_at_index(
                script,
                line,
                line_index,
                character=character,
                script_refs=script_refs,
            )
            final_text = resolved_refs.final_text(line.text)
            generation_config = _line_generation_config(self.settings, line.emotion, line.direction)

            filename = (
                f"{script.meta.script_id}_{line.line_id}_{line.character_id}"
                f".{self.settings.audio_format}"
            )
            output_path = lines_dir / filename

            line_manifest = {
                "line_id": line.line_id,
                "character_id": line.character_id,
                "voice_id": voice_id,
                "text": final_text,
                "output_path": str(output_path),
                "emotion": line.emotion,
                "direction": line.direction,
                "context_text": resolved_refs.context_text,
                "applied_refs": resolved_refs.applied_refs,
                "api_mapped_refs": _cartesia_mapped_refs(generation_config),
                "generation_config": generation_config,
                "warnings": [
                    "Cartesia / Sonic 没有隐藏 context_texts 字段；完整 refs 仅写入 manifest 审计，API 侧只映射 voice_id 与 generation_config，transcript 保持纯台词。"
                ],
            }

            if dry_run:
                results.append(
                    LineOutput(
                        line_id=line.line_id,
                        character_id=line.character_id,
                        speaker=voice_id,
                        text=final_text,
                        output_path=output_path,
                    )
                )
                manifest_lines.append(line_manifest)
                continue

            result = client.synthesize(
                text=final_text,
                voice_id=voice_id,
                language=script.meta.language,
                emotion=line.emotion,
                generation_config=generation_config,
            )
            output_path.write_bytes(result.audio)
            line_manifest["logid"] = result.logid
            manifest_lines.append(line_manifest)
            results.append(
                LineOutput(
                    line_id=line.line_id,
                    character_id=line.character_id,
                    speaker=voice_id,
                    text=final_text,
                    output_path=output_path,
                    logid=result.logid,
                )
            )

        full_audio_path = output_dir / (
            f"{script.meta.script_id}_full.{self.settings.audio_format}"
        )
        manifest_path = output_dir / f"{script.meta.script_id}_manifest.json"
        manifest: dict = {
            "provider": self.name,
            "script_id": script.meta.script_id,
            "title": script.meta.title,
            "source_path": script.source_path,
            "output_dir": str(output_dir),
            "lines_dir": str(lines_dir),
            "dry_run": dry_run,
            "model_id": self.settings.model_id,
            "lines": manifest_lines,
        }
        if not dry_run and results:
            concat_audio_files(
                [item.output_path for item in results],
                full_audio_path,
                self.settings.audio_format,
            )
            manifest["full_audio"] = str(full_audio_path)

        if not dry_run:
            manifest_path.write_text(
                json.dumps(manifest, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )

        return results


def _line_generation_config(
    settings: CartesiaSettings,
    emotion: str,
    direction: str,
) -> dict:
    config = settings.build_generation_config(emotion)
    mapped_emotion = cartesia_emotion(emotion)
    if mapped_emotion:
        config["emotion"] = mapped_emotion

    delivery_text = f"{emotion} {direction}"
    if any(token in delivery_text for token in ("语速放缓", "一字一顿", "冷峻")):
        config["speed"] = min(config.get("speed", 1.0), 0.85)
    elif any(token in delivery_text for token in ("短促", "爆发", "掷地有声")):
        config["speed"] = max(config.get("speed", 1.0), 1.05)

    if any(token in delivery_text for token in ("爆发", "掷地有声", "高光")):
        config["volume"] = max(config.get("volume", 1.0), 1.1)

    return config


def _cartesia_mapped_refs(generation_config: dict) -> list[str]:
    mapped = ["voice_id", "transcript"]
    if "emotion" in generation_config:
        mapped.append("script.emotion->generation_config.emotion")
    if "speed" in generation_config:
        mapped.append("script.direction->generation_config.speed")
    if "volume" in generation_config:
        mapped.append("script.direction->generation_config.volume")
    return mapped
