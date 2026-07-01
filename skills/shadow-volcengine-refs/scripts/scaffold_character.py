#!/usr/bin/env python3
"""按规范脚手架创建新角色（references + voices.yaml）。不创建 scripts 表行。"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
CHAR_ROOT = ROOT / "references" / "volcengine" / "characters"
VOICES = ROOT / "config" / "providers" / "volcengine" / "voices.yaml"
TEMPLATE = Path(__file__).resolve().parents[1] / "templates" / "character-manifest.yaml"

CHAR_ID_RE = re.compile(r"^[a-z][a-z0-9_]{1,48}$")


def main() -> int:
    parser = argparse.ArgumentParser(description="Scaffold a Volcengine character reference")
    parser.add_argument("character_id", help="snake_case，如 xiao_yan")
    parser.add_argument("display_name", help="显示名，如 萧炎")
    parser.add_argument("--speaker", required=True, help="火山 speaker id，如 zh_male_shaonianzixin_uranus_bigtts")
    parser.add_argument("--voice-instruction", default="", help="初始 voice_instruction.txt 内容")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    cid = args.character_id.strip()
    if not CHAR_ID_RE.match(cid):
        print(f"错误: character_id 须匹配 {CHAR_ID_RE.pattern}", file=sys.stderr)
        return 1

    char_dir = CHAR_ROOT / cid
    if char_dir.exists():
        print(f"错误: 已存在 {char_dir}", file=sys.stderr)
        return 1

    manifest_tpl = TEMPLATE.read_text(encoding="utf-8")
    manifest_body = (
        manifest_tpl.replace("{{CHARACTER_ID}}", cid)
        .replace("{{DISPLAY_NAME}}", args.display_name)
        .replace("{{SPEAKER_ID}}", args.speaker)
    )

    plan = [
        char_dir / "manifest.yaml",
        char_dir / "text" / "voice_instruction.txt",
        char_dir / "audio" / "README.md",
        char_dir / "image" / "README.md",
    ]

    if args.dry_run:
        print("将创建:")
        for p in plan:
            print(f"  {p.relative_to(ROOT)}")
        print("将更新 voices.yaml characters." + cid)
        return 0

    (char_dir / "text").mkdir(parents=True)
    (char_dir / "audio").mkdir(parents=True)
    (char_dir / "image").mkdir(parents=True)

    (char_dir / "manifest.yaml").write_text(manifest_body, encoding="utf-8")
    instruction = args.voice_instruction.strip() or f"{args.display_name}的默认语音指令（请按 skill 维护）。"
    (char_dir / "text" / "voice_instruction.txt").write_text(instruction + "\n", encoding="utf-8")

    audio_readme = CHAR_ROOT / "nalan_yanran" / "audio" / "README.md"
    image_readme = CHAR_ROOT / "nalan_yanran" / "image" / "README.md"
    if audio_readme.exists():
        (char_dir / "audio" / "README.md").write_text(audio_readme.read_text(encoding="utf-8"), encoding="utf-8")
    if image_readme.exists():
        (char_dir / "image" / "README.md").write_text(image_readme.read_text(encoding="utf-8"), encoding="utf-8")

    _upsert_voices(cid, args.speaker)

    print(f"已创建角色: {cid}")
    print("下一步: 若该角色将出现在新脚本，须在 scripts/*.md Characters 表添加一行")
    return 0


def _upsert_voices(character_id: str, speaker: str) -> None:
    data: dict = {}
    if VOICES.exists():
        with VOICES.open(encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
    chars = data.setdefault("characters", {})
    if character_id in chars:
        print(f"警告: voices.yaml 已有 {character_id}，跳过覆盖", file=sys.stderr)
        return
    chars[character_id] = speaker
    with VOICES.open("w", encoding="utf-8") as f:
        yaml.dump(data, f, allow_unicode=True, sort_keys=False, default_flow_style=False)


if __name__ == "__main__":
    sys.exit(main())
