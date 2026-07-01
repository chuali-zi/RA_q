#!/usr/bin/env python3
"""校验 references/volcengine 目录结构与 manifest 基本合法性。"""

from __future__ import annotations

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
REFS = ROOT / "references" / "volcengine"
CHAR_DIR = REFS / "characters"
SCRIPT_DIR = REFS / "scripts"


def main() -> int:
    errors: list[str] = []
    warnings: list[str] = []

    if not REFS.exists():
        errors.append(f"缺少目录: {REFS}")
        _report(errors, warnings)
        return 1

    for manifest in sorted(CHAR_DIR.glob("*/manifest.yaml")):
        _check_character(manifest, errors, warnings)

    for manifest in sorted(SCRIPT_DIR.glob("*/manifest.yaml")):
        _check_script(manifest, errors, warnings)

    _report(errors, warnings)
    return 1 if errors else 0


def _check_character(path: Path, errors: list[str], warnings: list[str]) -> None:
    data = _load_yaml(path)
    cid = data.get("character_id")
    folder = path.parent.name
    if cid != folder:
        errors.append(f"{path}: character_id={cid!r} 与目录名 {folder!r} 不一致")

    volc = data.get("volcengine") or {}
    for ref_id, ref in (volc.get("refs") or {}).items():
        _check_ref_asset(path.parent, f"refs.{ref_id}", ref, errors, warnings)

    clone = volc.get("clone") or {}
    prompt = clone.get("prompt_audio")
    if prompt:
        audio_path = path.parent / prompt
        if not audio_path.exists():
            warnings.append(f"{path}: clone 音频不存在 {prompt}")
        transcript_file = clone.get("transcript_file")
        transcript_inline = clone.get("transcript")
        if not transcript_file and not transcript_inline:
            warnings.append(
                f"{path}: clone 已配置 prompt_audio 但缺少 transcript_file 或 transcript"
            )
        elif transcript_file:
            transcript_path = path.parent / transcript_file
            if not transcript_path.exists():
                warnings.append(f"{path}: clone 训练文本不存在 {transcript_file}")


def _check_script(path: Path, errors: list[str], warnings: list[str]) -> None:
    data = _load_yaml(path)
    sid = data.get("script_id")
    folder = path.parent.name
    if sid != folder:
        errors.append(f"{path}: script_id={sid!r} 与目录名 {folder!r} 不一致")

    volc = data.get("volcengine") or {}
    scene = volc.get("scene")
    if scene:
        _check_ref_asset(path.parent, "scene", scene, errors, warnings)


def _check_ref_asset(
    base: Path,
    label: str,
    ref: dict,
    errors: list[str],
    warnings: list[str],
) -> None:
    if not isinstance(ref, dict):
        errors.append(f"{base}/manifest.yaml: {label} 不是对象")
        return

    ref_type = ref.get("type", "text")
    file_path = ref.get("file")
    if file_path:
        resolved = base / file_path
        if not resolved.exists() and ref_type != "image":
            warnings.append(f"{base}: {label} 文件不存在 {file_path}")

    if ref_type == "image":
        desc_file = ref.get("description_file")
        inline_desc = ref.get("description", "")
        if desc_file:
            if not (base / desc_file).exists():
                errors.append(f"{base}: {label} 缺少 description_file {desc_file}")
        elif not inline_desc:
            warnings.append(f"{base}: {label} 图片参考无 description，API 无法使用")


def _load_yaml(path: Path) -> dict:
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _report(errors: list[str], warnings: list[str]) -> None:
    if errors:
        print("ERRORS:")
        for item in errors:
            print(f"  - {item}")
    if warnings:
        print("WARNINGS:")
        for item in warnings:
            print(f"  - {item}")
    if not errors and not warnings:
        print("OK: references/volcengine 校验通过")
    elif not errors:
        print("OK with warnings")


if __name__ == "__main__":
    sys.exit(main())
