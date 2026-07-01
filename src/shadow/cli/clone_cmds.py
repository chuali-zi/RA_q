from __future__ import annotations

import argparse

from shadow.providers.volcengine.clone_client import VolcengineCloneClient
from shadow.providers.volcengine.clone_ops import (
    get_character_training_status,
    list_bound_speaker_ids,
    train_character_clone,
)
from shadow.providers.volcengine.settings import VolcengineSettings


def register_clone_commands(sub: argparse._SubParsersAction) -> None:
    clone_cmd = sub.add_parser("clone", help="火山声音复刻：列出/训练/查询音色位")
    clone_sub = clone_cmd.add_subparsers(dest="clone_command", required=True)

    list_cmd = clone_sub.add_parser("list", help="列出账号下复刻音色位 S_xxx")
    list_cmd.add_argument("--json", action="store_true", help="JSON 输出")
    list_cmd.set_defaults(func=cmd_clone_list)

    train_cmd = clone_sub.add_parser("train", help="用角色参考音频训练并写回 manifest")
    train_cmd.add_argument("character_id", help="角色 character_id，如 megumin")
    train_cmd.add_argument("--speaker-id", help="指定已有 S_xxx slot（默认自动选择）")
    train_cmd.add_argument("--retrain", action="store_true", help="即使已有 speaker_id 也重新训练")
    train_cmd.add_argument("--timeout", type=int, default=120, help="轮询超时秒数")
    train_cmd.set_defaults(func=cmd_clone_train)

    status_cmd = clone_sub.add_parser("status", help="查询角色已绑定 speaker 的训练状态")
    status_cmd.add_argument("character_id", help="角色 character_id")
    status_cmd.set_defaults(func=cmd_clone_status)


def cmd_clone_list(args: argparse.Namespace) -> int:
    settings = VolcengineSettings()
    client = VolcengineCloneClient(settings)
    speakers = client.list_speakers()
    bound = list_bound_speaker_ids()

    if args.json:
        import json

        payload = [
            {
                "speaker_id": s.speaker_id,
                "state": s.state,
                "available_training_times": s.available_training_times,
                "alias": s.alias,
                "bound_character": bound.get(s.speaker_id),
                "trainable": s.trainable,
            }
            for s in speakers
        ]
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    if not speakers:
        print("未找到任何复刻音色位（S_xxx）。")
        print(
            "请先在火山控制台开通「声音复刻 2.0 + 后付费音色」，"
            "创建应用后通常会赠送试用位。"
        )
        return 1

    print(f"共 {len(speakers)} 个音色位:\n")
    for item in speakers:
        bound_to = bound.get(item.speaker_id)
        extra = f"  bound={bound_to}" if bound_to else ""
        times = (
            f"  train_left={item.available_training_times}"
            if item.available_training_times is not None
            else ""
        )
        print(
            f"{item.speaker_id}\t{item.state}\ttrainable={item.trainable}"
            f"{times}{extra}"
        )
    return 0


def cmd_clone_train(args: argparse.Namespace) -> int:
    speaker_id = train_character_clone(
        args.character_id,
        speaker_id=args.speaker_id,
        retrain=args.retrain,
        timeout_sec=args.timeout,
    )
    print(f"训练完成: {args.character_id} -> {speaker_id}")
    print(f"已写回 manifest.yaml 与 config/providers/volcengine/voices.yaml")
    return 0


def cmd_clone_status(args: argparse.Namespace) -> int:
    status = get_character_training_status(args.character_id)
    print(f"character: {args.character_id}")
    print(f"speaker_id: {status.speaker_id}")
    print(f"state: {status.state}")
    if status.available_training_times is not None:
        print(f"available_training_times: {status.available_training_times}")
    return 0
