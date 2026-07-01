from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import requests

from shadow.core.models import Script
from shadow.core.script_loader import list_scripts, load_script
from shadow.providers.registry import get_provider, list_providers
from shadow.references.loader import (
    list_reference_characters,
    list_reference_scripts,
    load_character_refs,
    load_script_refs,
)
from shadow.references import resolve_volcengine_line_at_index
from shadow.settings import AppSettings
from shadow.cli.clone_cmds import register_clone_commands
from shadow.providers.volcengine.clone_ops import (
    load_character_clone_config,
    train_character_clone,
)


def _resolve_script_path(app: AppSettings, script_arg: str) -> Path:
    candidate = Path(script_arg)
    if candidate.exists():
        return candidate.resolve()

    from_scripts = app.scripts_dir / script_arg
    if from_scripts.exists():
        return from_scripts.resolve()

    with_suffix = app.scripts_dir / f"{script_arg}.md"
    if with_suffix.exists():
        return with_suffix.resolve()

    raise FileNotFoundError(
        f"找不到脚本: {script_arg}（已搜索当前路径与 {app.scripts_dir}）"
    )


def _add_provider_arg(parser: argparse.ArgumentParser, app: AppSettings) -> None:
    parser.add_argument(
        "-p",
        "--provider",
        default=app.default_provider,
        help=f"配音模型工具（默认: {app.default_provider}）",
    )


def build_parser() -> argparse.ArgumentParser:
    app = AppSettings()
    parser = argparse.ArgumentParser(
        prog="shadow",
        description="AI 配音对比测试 — 从 scripts/ 读取脚本，按 provider 合成",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    providers_cmd = sub.add_parser("providers", help="列出已注册的配音模型工具")
    providers_cmd.set_defaults(func=cmd_providers)

    auth_cmd = sub.add_parser("auth", help="本地鉴权检查（不调用远程 API）")
    _add_provider_arg(auth_cmd, app)
    auth_cmd.add_argument(
        "--json",
        action="store_true",
        help="以 JSON 格式输出",
    )
    auth_cmd.set_defaults(func=cmd_auth)

    list_cmd = sub.add_parser("list", help="列出 scripts/ 目录下的测试脚本")
    list_cmd.set_defaults(func=cmd_list)

    refs_cmd = sub.add_parser("refs", help="管理/预览多模态参考素材")
    refs_sub = refs_cmd.add_subparsers(dest="refs_command", required=True)

    refs_list_cmd = refs_sub.add_parser("list", help="列出 references/ 下的 manifest")
    refs_list_cmd.set_defaults(func=cmd_refs_list)

    refs_show_cmd = refs_sub.add_parser("show", help="预览脚本各台词解析后的 API 参考参数")
    refs_show_cmd.add_argument("script", help="脚本路径或文件名")
    refs_show_cmd.add_argument("--json", action="store_true", help="JSON 输出")
    refs_show_cmd.set_defaults(func=cmd_refs_show)

    show_cmd = sub.add_parser("show", help="解析并打印脚本 JSON")
    show_cmd.add_argument("script", help="脚本路径或文件名（不含 .md 亦可）")
    show_cmd.set_defaults(func=cmd_show)

    dry_cmd = sub.add_parser("dry-run", help="预览合成计划，不调用 API")
    _add_provider_arg(dry_cmd, app)
    dry_cmd.add_argument("script", help="脚本路径或文件名")
    dry_cmd.add_argument("-o", "--output-dir", help="输出目录（覆盖默认 provider 子目录）")
    dry_cmd.set_defaults(func=cmd_dry_run)

    synth_cmd = sub.add_parser("synthesize", help="调用配音 API 合成台词")
    _add_provider_arg(synth_cmd, app)
    synth_cmd.add_argument("script", help="脚本路径或文件名")
    synth_cmd.add_argument("-o", "--output-dir", help="输出目录（覆盖默认 provider 子目录）")
    synth_cmd.set_defaults(func=cmd_synthesize)

    run_cmd = sub.add_parser("run", help="可选先训练复刻音色，再合成脚本")
    _add_provider_arg(run_cmd, app)
    run_cmd.add_argument("script", help="脚本路径或文件名")
    run_cmd.add_argument("-o", "--output-dir", help="输出目录（覆盖默认 provider 子目录）")
    run_cmd.add_argument(
        "--with-clone",
        action="store_true",
        help="合成前对脚本涉及角色执行声音复刻训练",
    )
    run_cmd.add_argument(
        "--retrain",
        action="store_true",
        help="与 --with-clone 联用：强制重新训练",
    )
    run_cmd.add_argument("--clone-timeout", type=int, default=120, help="复刻轮询超时秒数")
    run_cmd.set_defaults(func=cmd_run)

    register_clone_commands(sub)

    return parser


def cmd_providers(_: argparse.Namespace) -> int:
    for name, display in list_providers():
        print(f"{name}\t{display}")
    return 0


def cmd_auth(args: argparse.Namespace) -> int:
    provider = get_provider(args.provider)
    report = provider.verify_auth()

    if args.json:
        print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))
    else:
        status = "通过" if report.ok else "失败"
        print(f"Provider: {provider.display_name} ({report.provider})")
        print(f"状态: {status}")
        print(f"鉴权方式: {report.auth_mode}")
        print(f"说明: {report.message}\n")

        if report.config:
            print("配置:")
            for key, value in report.config.items():
                print(f"  {key}: {value}")
            print()

        if report.headers_preview:
            print("请求头预览（敏感字段已脱敏）:")
            for key, value in report.headers_preview.items():
                print(f"  {key}: {value}")

    return 0 if report.ok else 1


def cmd_list(_: argparse.Namespace) -> int:
    app = AppSettings()
    scripts = list_scripts(app.scripts_dir)
    if not scripts:
        print(f"scripts 目录为空: {app.scripts_dir}")
        return 0
    for path in scripts:
        script = load_script(path)
        print(f"{path.name}\t{script.meta.script_id}\t{script.meta.title}")
    return 0


def cmd_refs_list(_: argparse.Namespace) -> int:
    print("脚本参考:")
    manifests = list_reference_scripts()
    if not manifests:
        print("  (空)")
    for path in manifests:
        print(f"  {path.parent.name}")

    print("\n角色参考:")
    char_manifests = list_reference_characters()
    if not char_manifests:
        print("  (空)")
    for path in char_manifests:
        print(f"  {path.parent.name}")
    return 0


def cmd_refs_show(args: argparse.Namespace) -> int:
    app = AppSettings()
    path = _resolve_script_path(app, args.script)
    script = load_script(path)
    character_map = script.character_map()
    payload = []

    for line_index, line in enumerate(script.lines):
        character = character_map.get(line.character_id)
        resolved = resolve_volcengine_line_at_index(script, line, line_index, character=character)
        payload.append(
            {
                "line_id": line.line_id,
                "character_id": line.character_id,
                "text": resolved.final_text(line.text),
                "context_text": resolved.context_text,
                "speaker_override": resolved.speaker_override,
                "applied_refs": resolved.applied_refs,
                "warnings": resolved.warnings,
            }
        )

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    print(f"脚本: {script.meta.title} ({script.meta.script_id})\n")
    for item in payload:
        print(f"[{item['line_id']}] {item['character_id']}")
        print(f"  合成文本: {item['text']}")
        print(f"  context_texts: {item['context_text']}")
        if item["speaker_override"]:
            print(f"  speaker_override: {item['speaker_override']}")
        if item["applied_refs"]:
            print(f"  applied_refs: {', '.join(item['applied_refs'])}")
        if item["warnings"]:
            for warning in item["warnings"]:
                print(f"  ⚠ {warning}")
        print()
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    app = AppSettings()
    path = _resolve_script_path(app, args.script)
    script = load_script(path)
    print(json.dumps(script.to_dict(), ensure_ascii=False, indent=2))
    return 0


def _output_dir(
    app: AppSettings, provider: str, script: Script, override: str | None
) -> Path:
    if override:
        return Path(override)
    return app.script_output_dir(provider, script.source_path)


def cmd_dry_run(args: argparse.Namespace) -> int:
    app = AppSettings()
    path = _resolve_script_path(app, args.script)
    script = load_script(path)
    provider = get_provider(args.provider)
    output_dir = _output_dir(app, provider.name, script, args.output_dir)
    results = provider.synthesize_script(script, output_dir=output_dir, dry_run=True)

    print(f"Provider: {provider.display_name} ({provider.name})")
    print(f"脚本: {script.meta.title} ({script.meta.script_id})")
    print(f"语言: {script.meta.language}  台词数: {len(results)}")
    print(f"输出目录: {output_dir}\n")

    character_map = script.character_map()
    for line_index, item in enumerate(results):
        line = script.lines[line_index]
        print(
            f"[{item.line_id}] {item.character_id} | {item.speaker}\n"
            f"  文本: {item.text}\n"
            f"  文件: lines/{item.output_path.name}"
        )
        if provider.name == "volcengine":
            resolved = resolve_volcengine_line_at_index(
                script, line, line_index, character=character_map.get(item.character_id)
            )
            if resolved.context_text:
                print(f"  context_texts: {resolved.context_text}")
            if resolved.applied_refs:
                print(f"  refs: {', '.join(resolved.applied_refs)}")
        print()
    return 0


def cmd_synthesize(args: argparse.Namespace) -> int:
    app = AppSettings()
    path = _resolve_script_path(app, args.script)
    script = load_script(path)
    provider = get_provider(args.provider)
    output_dir = _output_dir(app, provider.name, script, args.output_dir)
    results = provider.synthesize_script(script, output_dir=output_dir)

    print(f"Provider: {provider.display_name}")
    print(f"合成完成: {script.meta.title}")
    print(f"输出目录: {output_dir.resolve()}\n")
    for item in results:
        print(f"[{item.line_id}] -> lines/{item.output_path.name}  (logid={item.logid})")
    full_audio = (
        output_dir / f"{script.meta.script_id}_full.{provider.settings.audio_format}"
    )
    if full_audio.exists():
        print(f"\n完整版 -> {full_audio.name}")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    app = AppSettings()
    path = _resolve_script_path(app, args.script)
    script = load_script(path)

    if args.with_clone:
        character_ids = sorted({line.character_id for line in script.lines})
        for character_id in character_ids:
            config = load_character_clone_config(character_id)
            needs_train = args.retrain or not config.speaker_id
            if not needs_train:
                print(f"[clone] 跳过 {character_id}（已有 speaker_id={config.speaker_id}）")
                continue
            print(f"[clone] 训练 {character_id} ...")
            speaker_id = train_character_clone(
                character_id,
                retrain=args.retrain,
                timeout_sec=args.clone_timeout,
            )
            print(f"[clone] 完成 {character_id} -> {speaker_id}")

    return cmd_synthesize(args)


def main(argv: list[str] | None = None) -> int:
    if sys.platform == "win32":
        for stream in (sys.stdout, sys.stderr):
            reconfigure = getattr(stream, "reconfigure", None)
            if callable(reconfigure):
                reconfigure(encoding="utf-8")

    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (ValueError, FileNotFoundError, RuntimeError, TimeoutError) as exc:
        print(f"错误: {exc}", file=sys.stderr)
        return 1
    except requests.HTTPError as exc:
        print(f"HTTP 错误: {exc}", file=sys.stderr)
        return 1
