#!/usr/bin/env python3
"""按规范脚手架创建新配音脚本 + references/scripts manifest。"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCRIPTS_DIR = ROOT / "scripts"
REF_SCRIPT_DIR = ROOT / "references" / "volcengine" / "scripts"
TEMPLATE = Path(__file__).resolve().parents[1] / "templates" / "script.md"
MANIFEST_TEMPLATE = Path(__file__).resolve().parents[1] / "templates" / "script-manifest.yaml"

SCRIPT_ID_RE = re.compile(r"^[a-z][a-z0-9_-]{1,56}-\d{3}$")
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def main() -> int:
    parser = argparse.ArgumentParser(description="Scaffold a dubbing script + refs manifest")
    parser.add_argument("slug", help="脚本文件名（无 .md），如 my-scene")
    parser.add_argument("script_id", help="如 my-scene-001")
    parser.add_argument("title", help="脚本标题")
    parser.add_argument("--language", default="zh-CN")
    parser.add_argument("--scene", default="（请填写场景）")
    parser.add_argument("--source", default="")
    parser.add_argument("--note", default="")
    parser.add_argument("--target-duration", default="30")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    slug = args.slug.strip()
    script_id = args.script_id.strip()

    if not SLUG_RE.match(slug):
        print(f"错误: slug 须匹配 {SLUG_RE.pattern}", file=sys.stderr)
        return 1
    if not SCRIPT_ID_RE.match(script_id):
        print(f"错误: script_id 建议格式 name-001，须匹配 {SCRIPT_ID_RE.pattern}", file=sys.stderr)
        return 1
    if script_id.rsplit("-", 1)[0].replace("_", "-") not in slug and slug not in script_id:
        print("警告: slug 与 script_id 前缀不一致，请确认", file=sys.stderr)

    script_path = SCRIPTS_DIR / f"{slug}.md"
    ref_dir = REF_SCRIPT_DIR / script_id

    if script_path.exists():
        print(f"错误: 已存在 {script_path}", file=sys.stderr)
        return 1
    if ref_dir.exists():
        print(f"错误: 已存在 {ref_dir}", file=sys.stderr)
        return 1

    body = (
        TEMPLATE.read_text(encoding="utf-8")
        .replace("{{TITLE}}", args.title)
        .replace("{{SUBTITLE}}", "待补充")
        .replace("{{SCRIPT_ID}}", script_id)
        .replace("{{SOURCE}}", args.source or "待补充")
        .replace("{{LANGUAGE}}", args.language)
        .replace("{{SCENE}}", args.scene)
        .replace("{{TARGET_DURATION_SEC}}", str(args.target_duration))
        .replace("{{NOTE}}", args.note or "待补充")
        .replace("{{CHARACTER_ID}}", "REPLACE_ME")
        .replace("{{CHARACTER_NAME}}", "待填")
        .replace("{{GENDER}}", "待填")
        .replace("{{AGE_HINT}}", "待填")
        .replace("{{VOICE_NOTE}}", "待填")
        .replace("{{LINE_TEXT}}", "待填台词")
        .replace("{{EMOTION}}", "待填")
        .replace("{{DIRECTION}}", "待填")
        .replace("{{EST_SEC}}", "3.0")
        .replace("{{STAGE_NOTE_1}}", "待补充舞台说明")
    )

    manifest_body = (
        MANIFEST_TEMPLATE.read_text(encoding="utf-8").replace("{{SCRIPT_ID}}", script_id)
    )
    scene_text = args.scene + "\n"

    if args.dry_run:
        print(f"将创建 {script_path.relative_to(ROOT)}")
        print(f"将创建 {ref_dir.relative_to(ROOT)}/...")
        return 0

    script_path.write_text(body, encoding="utf-8")
    (ref_dir / "text").mkdir(parents=True)
    (ref_dir / "image").mkdir(parents=True)
    (ref_dir / "manifest.yaml").write_text(manifest_body, encoding="utf-8")
    (ref_dir / "text" / "scene_context.txt").write_text(scene_text, encoding="utf-8")

    image_readme = REF_SCRIPT_DIR / "doupo-tuihun-001" / "image" / "README.md"
    if image_readme.exists():
        (ref_dir / "image" / "README.md").write_text(
            image_readme.read_text(encoding="utf-8"), encoding="utf-8"
        )

    print(f"已创建脚本: {script_path.name}")
    print(f"已创建参考: references/volcengine/scripts/{script_id}/")
    print("下一步: 编辑 Characters / Dialogue 表，REPLACE_ME 改为真实 character_id")
    print(f"校验: PYTHONPATH=src python -m shadow show {slug}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
