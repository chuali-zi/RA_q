from __future__ import annotations

import wave
from pathlib import Path


def concat_audio_files(paths: list[Path], output_path: Path, audio_format: str) -> None:
    """将同格式分句音频按顺序拼接为一条完整录音。"""
    if not paths:
        raise ValueError("没有可拼接的音频文件")
    fmt = audio_format.lower()
    if fmt == "mp3":
        _concat_mp3(paths, output_path)
    elif fmt == "wav":
        _concat_wav(paths, output_path)
    else:
        raise ValueError(f"暂不支持拼接格式: {audio_format}（当前支持 mp3、wav）")


def _concat_mp3(paths: list[Path], output_path: Path) -> None:
    # 同源 TTS 参数下，mp3 帧直接拼接在多数播放器中可正常播放。
    output_path.write_bytes(b"".join(path.read_bytes() for path in paths))


def _concat_wav(paths: list[Path], output_path: Path) -> None:
    frames: list[bytes] = []
    params: tuple[int, int, int, str, str] | None = None

    for path in paths:
        with wave.open(str(path), "rb") as wav_in:
            current = (
                wav_in.getnchannels(),
                wav_in.getsampwidth(),
                wav_in.getframerate(),
                wav_in.getcomptype(),
                wav_in.getcompname(),
            )
            if params is None:
                params = current
            elif current != params:
                raise ValueError(f"WAV 参数不一致，无法拼接: {path.name}")
            frames.append(wav_in.readframes(wav_in.getnframes()))

    if params is None:
        raise ValueError("没有可拼接的 WAV 数据")

    nchannels, sampwidth, framerate, comptype, compname = params
    with wave.open(str(output_path), "wb") as wav_out:
        wav_out.setnchannels(nchannels)
        wav_out.setsampwidth(sampwidth)
        wav_out.setframerate(framerate)
        wav_out.setcomptype(comptype, compname)
        for chunk in frames:
            wav_out.writeframes(chunk)
