from __future__ import annotations

import json
from pathlib import Path

from shadow.audio import concat_audio_files
from shadow.core.models import Script
from shadow.providers.base import LineOutput, TTSProvider
from shadow.references import load_script_refs, resolve_volcengine_line_at_index
from shadow.settings import AppSettings

from .auth import verify_volcengine_auth
from .client import VolcengineTTSClient, new_section_id
from .settings import VolcengineSettings


class VolcengineProvider(TTSProvider):
    name = "volcengine"
    display_name = "火山引擎 · 豆包语音合成"

    def __init__(
        self,
        settings: VolcengineSettings | None = None,
        app_settings: AppSettings | None = None,
    ) -> None:
        self.settings = settings or VolcengineSettings()
        self.app_settings = app_settings or AppSettings()

    def verify_auth(self):
        return verify_volcengine_auth(self.settings)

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

        character_map = script.character_map()
        script_refs = load_script_refs(script.meta.script_id)
        section_id = new_section_id() if not script_refs or script_refs.reuse_section_id else None
        client = VolcengineTTSClient(self.settings)
        results: list[LineOutput] = []
        manifest_lines: list[dict] = []

        for line_index, line in enumerate(script.lines):
            character = character_map.get(line.character_id)
            gender = character.gender if character else ""
            resolved = resolve_volcengine_line_at_index(
                script,
                line,
                line_index,
                character=character,
                script_refs=script_refs,
            )

            speaker = resolved.speaker_override or self.settings.resolve_speaker(
                line.character_id,
                script.meta.language,
                gender,
            )
            final_text = resolved.final_text(line.text)

            filename = (
                f"{script.meta.script_id}_{line.line_id}_{line.character_id}"
                f".{self.settings.audio_format}"
            )
            output_path = lines_dir / filename

            line_manifest = {
                "line_id": line.line_id,
                "character_id": line.character_id,
                "speaker": speaker,
                "text": final_text,
                "output_path": str(output_path),
                "context_text": resolved.context_text,
                "applied_refs": resolved.applied_refs,
                "warnings": resolved.warnings,
            }

            if dry_run:
                results.append(
                    LineOutput(
                        line_id=line.line_id,
                        character_id=line.character_id,
                        speaker=speaker,
                        text=final_text,
                        output_path=output_path,
                    )
                )
                manifest_lines.append(line_manifest)
                continue

            result = client.synthesize(
                text=final_text,
                speaker=speaker,
                language=script.meta.language,
                context_text=resolved.context_text,
                section_id=section_id,
                additions_extra=resolved.additions,
                resource_id=self.settings.resolve_tts_resource_id(speaker),
            )
            output_path.write_bytes(result.audio)
            line_manifest["logid"] = result.logid
            manifest_lines.append(line_manifest)
            results.append(
                LineOutput(
                    line_id=line.line_id,
                    character_id=line.character_id,
                    speaker=speaker,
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
            "section_id": section_id,
            "lines": manifest_lines,
        }
        if not dry_run and results:
            concat_audio_files(
                [item.output_path for item in results],
                full_audio_path,
                self.settings.audio_format,
            )
            manifest["full_audio"] = str(full_audio_path)
            manifest_path.write_text(
                json.dumps(manifest, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )

        return results
