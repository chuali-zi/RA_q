from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from shadow.paths import PROVIDERS_CONFIG_DIR, REFERENCES_ROOT
from shadow.references.loader import list_reference_characters

from .clone_client import SpeakerStatus, VolcengineCloneClient
from .settings import VolcengineSettings

_CHARACTERS_DIR = REFERENCES_ROOT / "volcengine" / "characters"
_VOICES_PATH = PROVIDERS_CONFIG_DIR / "volcengine" / "voices.yaml"
_NO_SLOT_HINT = (
    "账号下没有可用的复刻音色位（S_xxx）。请一次性在火山控制台开通「声音复刻 2.0 + 后付费音色」，"
    "创建应用后通常会赠送试用位；开通后执行 `python -m shadow clone list` 确认。"
)


@dataclass
class CharacterCloneConfig:
    character_id: str
    manifest_path: Path
    prompt_audio: Path
    transcript: str
    speaker_id: str | None = None
    transcript_file: Path | None = None


def load_character_clone_config(character_id: str) -> CharacterCloneConfig:
    manifest_path = _CHARACTERS_DIR / character_id / "manifest.yaml"
    if not manifest_path.exists():
        raise FileNotFoundError(f"角色参考不存在: {manifest_path}")

    data = _read_yaml(manifest_path)
    if data.get("character_id") != character_id:
        raise ValueError(
            f"{manifest_path}: character_id={data.get('character_id')!r} "
            f"与目录名 {character_id!r} 不一致"
        )

    volc = data.get("volcengine") or {}
    clone = volc.get("clone") or {}
    prompt_rel = clone.get("prompt_audio") or "audio/clone_prompt.wav"
    prompt_audio = (manifest_path.parent / prompt_rel).resolve()
    if not prompt_audio.exists():
        raise FileNotFoundError(f"复刻训练音频不存在: {prompt_audio}")

    transcript_file = None
    transcript = ""
    transcript_rel = clone.get("transcript_file")
    if transcript_rel:
        transcript_file = (manifest_path.parent / transcript_rel).resolve()
        if not transcript_file.exists():
            raise FileNotFoundError(f"复刻训练文本不存在: {transcript_file}")
        transcript = transcript_file.read_text(encoding="utf-8").strip()
    inline = str(clone.get("transcript") or "").strip()
    if inline:
        transcript = inline

    if not transcript:
        raise ValueError(
            f"{character_id}: 缺少复刻训练文本。请在 manifest 配置 "
            f"clone.transcript_file 或 clone.transcript。"
        )

    speaker_id = clone.get("speaker_id")
    if speaker_id in (None, "null", ""):
        speaker_id = None
    else:
        speaker_id = str(speaker_id)

    return CharacterCloneConfig(
        character_id=character_id,
        manifest_path=manifest_path,
        prompt_audio=prompt_audio,
        transcript=transcript,
        speaker_id=speaker_id,
        transcript_file=transcript_file,
    )


def list_bound_speaker_ids() -> dict[str, str]:
    mapping: dict[str, str] = {}
    for manifest in list_reference_characters():
        data = _read_yaml(manifest)
        cid = manifest.parent.name
        clone = (data.get("volcengine") or {}).get("clone") or {}
        speaker_id = clone.get("speaker_id")
        if speaker_id and speaker_id not in (None, "null", ""):
            mapping[str(speaker_id)] = cid
    return mapping


def pick_speaker_for_character(
    character_id: str,
    speakers: list[SpeakerStatus],
    *,
    preferred_speaker_id: str | None = None,
) -> str:
    if preferred_speaker_id:
        return preferred_speaker_id

    config = load_character_clone_config(character_id)
    if config.speaker_id:
        return config.speaker_id

    bound = list_bound_speaker_ids()
    candidates = [
        s
        for s in speakers
        if s.speaker_id and s.trainable and s.speaker_id not in bound
    ]
    if not candidates:
        candidates = [s for s in speakers if s.speaker_id and s.trainable]

    if not candidates:
        unknown = [s for s in speakers if s.speaker_id]
        if not unknown:
            raise RuntimeError(_NO_SLOT_HINT)
        raise RuntimeError(
            f"{_NO_SLOT_HINT}\n"
            f"当前列到 {len(unknown)} 个 slot，但均不可训练。"
            "可用 `shadow clone train {character_id} --speaker-id S_xxx` 指定。"
        )

    def _rank(item: SpeakerStatus) -> tuple[int, int]:
        state_rank = 0 if item.state == "Unknown" else 1
        times = item.available_training_times
        times_rank = -(times if times is not None else 999)
        return (state_rank, times_rank)

    candidates.sort(key=_rank)
    return candidates[0].speaker_id


def train_character_clone(
    character_id: str,
    *,
    speaker_id: str | None = None,
    retrain: bool = False,
    timeout_sec: int = 120,
    settings: VolcengineSettings | None = None,
) -> str:
    settings = settings or VolcengineSettings()
    client = VolcengineCloneClient(settings)
    config = load_character_clone_config(character_id)

    if config.speaker_id and not retrain and not speaker_id:
        status = client.get_training_status(config.speaker_id)
        if status.state in {"Success", "Active"}:
            return config.speaker_id

    speakers = client.list_speakers()
    chosen = pick_speaker_for_character(
        character_id,
        speakers,
        preferred_speaker_id=speaker_id,
    )

    client.train_and_wait(
        chosen,
        config.prompt_audio,
        config.transcript,
        timeout_sec=timeout_sec,
    )
    write_character_speaker_id(character_id, chosen)
    return chosen


def write_character_speaker_id(character_id: str, speaker_id: str) -> None:
    config = load_character_clone_config(character_id)
    data = _read_yaml(config.manifest_path)
    volc = data.setdefault("volcengine", {})
    clone = volc.setdefault("clone", {})
    clone["speaker_id"] = speaker_id
    _write_yaml(config.manifest_path, data)
    _update_voices_yaml(character_id, speaker_id)


def get_character_training_status(
    character_id: str,
    *,
    settings: VolcengineSettings | None = None,
) -> SpeakerStatus:
    config = load_character_clone_config(character_id)
    if not config.speaker_id:
        raise ValueError(
            f"{character_id} 尚未绑定 speaker_id。先执行 `shadow clone train {character_id}`。"
        )
    client = VolcengineCloneClient(settings)
    return client.get_training_status(config.speaker_id)


def _update_voices_yaml(character_id: str, speaker_id: str) -> None:
    if _VOICES_PATH.exists():
        data = _read_yaml(_VOICES_PATH)
    else:
        data = {"defaults": {}, "characters": {}}
    characters = data.setdefault("characters", {})
    characters[character_id] = speaker_id
    _write_yaml(_VOICES_PATH, data)


def _read_yaml(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _write_yaml(path: Path, data: dict[str, Any]) -> None:
    path.write_text(
        yaml.safe_dump(data, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
