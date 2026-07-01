from __future__ import annotations

import base64
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import requests

from .settings import VolcengineSettings

_TERMINAL_STATES = frozenset({"Success", "Active", "Failed", "Expired", "Reclaimed"})
_TRAINABLE_STATES = frozenset({"Unknown", "Success"})


@dataclass
class SpeakerStatus:
    speaker_id: str
    state: str
    available_training_times: int | None = None
    alias: str = ""
    demo_audio: str = ""

    @property
    def trainable(self) -> bool:
        if self.state not in _TRAINABLE_STATES:
            return False
        if self.available_training_times is not None and self.available_training_times <= 0:
            return False
        return True


class VolcengineCloneClient:
    """火山声音复刻训练客户端（upload / status / list）。"""

    def __init__(
        self,
        settings: VolcengineSettings | None = None,
        session: requests.Session | None = None,
    ) -> None:
        self.settings = settings or VolcengineSettings()
        self.session = session or requests.Session()

    def list_speakers(self, *, page_size: int = 100) -> list[SpeakerStatus]:
        speakers: list[SpeakerStatus] = []
        page_number = 1
        next_token: str | None = None

        while True:
            body: dict[str, Any] = {
                "appid": self.settings.app_id,
                "Action": "BatchListMegaTTSTrainStatus",
                "Version": "2023-11-07",
                "AppID": self.settings.app_id,
                "PageNumber": page_number,
                "PageSize": page_size,
            }
            if next_token:
                body["NextToken"] = next_token

            data = self._post_list(body)
            batch = _parse_speaker_batch(data)
            speakers.extend(batch.items)

            if batch.next_token:
                next_token = batch.next_token
                page_number = 1
                continue

            total = batch.total_count
            if total is not None and len(speakers) >= total:
                break
            if len(batch.items) < page_size:
                break
            page_number += 1

        return speakers

    def upload_training(
        self,
        speaker_id: str,
        audio_path: Path,
        transcript: str,
        *,
        language: int = 0,
    ) -> dict[str, Any]:
        encoded_data, audio_format = _encode_audio_file(audio_path)
        url = f"{self.settings.clone_base_url}/api/v1/mega_tts/audio/upload"
        audios = [
            {
                "audio_bytes": encoded_data,
                "audio_format": audio_format,
                "text": transcript.strip(),
            }
        ]
        payload = {
            "appid": self.settings.app_id,
            "speaker_id": speaker_id,
            "audios": audios,
            "source": 2,
            "language": language,
            "model_type": self.settings.clone_model_type,
        }
        response = self.session.post(
            url,
            headers=self.settings.build_clone_headers(),
            json=payload,
            timeout=120,
        )
        return _parse_response(response, action="upload")

    def get_training_status(self, speaker_id: str) -> SpeakerStatus:
        url = f"{self.settings.clone_base_url}/api/v1/mega_tts/status"
        payload = {
            "appid": self.settings.app_id,
            "speaker_id": speaker_id,
        }
        response = self.session.post(
            url,
            headers=self.settings.build_clone_headers(),
            json=payload,
            timeout=60,
        )
        data = _parse_response(response, action="status")
        return _speaker_from_status_payload(speaker_id, data)

    def train_and_wait(
        self,
        speaker_id: str,
        audio_path: Path,
        transcript: str,
        *,
        timeout_sec: int = 120,
        poll_interval_sec: float = 2.0,
    ) -> SpeakerStatus:
        self.upload_training(speaker_id, audio_path, transcript)
        deadline = time.monotonic() + timeout_sec
        last: SpeakerStatus | None = None

        while time.monotonic() < deadline:
            last = self.get_training_status(speaker_id)
            if last.state in _TERMINAL_STATES:
                if last.state in {"Success", "Active"}:
                    return last
                raise RuntimeError(
                    f"声音复刻训练失败: speaker_id={speaker_id}, state={last.state}"
                )
            time.sleep(poll_interval_sec)

        state = last.state if last else "unknown"
        raise TimeoutError(
            f"声音复刻训练超时（{timeout_sec}s）: speaker_id={speaker_id}, last_state={state}"
        )

    def _post_list(self, body: dict[str, Any]) -> dict[str, Any]:
        urls = _list_endpoint_candidates(self.settings)
        last_error: Exception | None = None

        for url in urls:
            try:
                response = self.session.post(
                    url,
                    headers=self.settings.build_clone_headers(),
                    json=body,
                    timeout=60,
                )
                return _parse_response(response, action="list")
            except (requests.HTTPError, RuntimeError, ValueError) as exc:
                last_error = exc
                continue

        hint = (
            "无法列出音色位。请确认已开通声音复刻 2.0，"
            "或在 .env 设置 VOLCENGINE_CLONE_LIST_URL。"
        )
        if last_error:
            raise RuntimeError(f"{hint} 最后错误: {last_error}") from last_error
        raise RuntimeError(hint)


@dataclass
class _SpeakerBatch:
    items: list[SpeakerStatus]
    next_token: str | None = None
    total_count: int | None = None


def _list_endpoint_candidates(settings: VolcengineSettings) -> list[str]:
    if settings.clone_list_url:
        return [settings.clone_list_url]
    base = settings.clone_base_url
    return [
        f"{base}/api/v1/mega_tts/train_status/list",
        f"{base}/api/v1/mega_tts/speaker/list",
        f"{base}/api/v1/mega_tts/status/list",
    ]


def _encode_audio_file(file_path: Path) -> tuple[str, str]:
    audio_data = file_path.read_bytes()
    encoded_data = base64.b64encode(audio_data).decode("utf-8")
    audio_format = file_path.suffix.lstrip(".").lower() or "wav"
    return encoded_data, audio_format


def _parse_response(response: requests.Response, *, action: str) -> dict[str, Any]:
    try:
        response.raise_for_status()
    except requests.HTTPError as exc:
        message = _extract_error_message(response)
        raise RuntimeError(f"火山声音复刻 {action} HTTP 错误: {message}") from exc

    try:
        data = response.json()
    except ValueError as exc:
        raise RuntimeError(f"火山声音复刻 {action} 返回非 JSON: {response.text[:200]}") from exc

    if not isinstance(data, dict):
        raise RuntimeError(f"火山声音复刻 {action} 返回格式异常: {data!r}")

    base_resp = data.get("BaseResp") or {}
    if isinstance(base_resp, dict):
        code = base_resp.get("StatusCode")
        if code not in (None, 0):
            message = base_resp.get("StatusMessage") or data.get("message") or data
            raise RuntimeError(f"火山声音复刻 {action} 失败: {message}")

    if data.get("code") not in (None, 0):
        message = data.get("message") or data
        raise RuntimeError(f"火山声音复刻 {action} 失败: {message}")

    return data


def _extract_error_message(response: requests.Response) -> str:
    try:
        data = response.json()
    except ValueError:
        return response.text[:300]
    if isinstance(data, dict):
        base_resp = data.get("BaseResp") or {}
        if isinstance(base_resp, dict) and base_resp.get("StatusMessage"):
            return str(base_resp["StatusMessage"])
        if data.get("message"):
            return str(data["message"])
    return response.text[:300]


def _parse_speaker_batch(data: dict[str, Any]) -> _SpeakerBatch:
    result = data.get("Result") or data.get("result") or data.get("data") or data
    if isinstance(result, dict) and "result" in result:
        result = result["result"]

    statuses = []
    if isinstance(result, dict):
        statuses = result.get("Statuses") or result.get("statuses") or []
    elif isinstance(data.get("Statuses"), list):
        statuses = data["Statuses"]

    items = [_speaker_from_mapping(item) for item in statuses if isinstance(item, dict)]
    next_token = None
    total_count = None
    if isinstance(result, dict):
        next_token = result.get("NextToken") or result.get("nextToken")
        total_count = result.get("TotalCount") or result.get("totalCount")
    return _SpeakerBatch(items=items, next_token=next_token, total_count=total_count)


def _speaker_from_mapping(item: dict[str, Any]) -> SpeakerStatus:
    speaker_id = str(
        item.get("SpeakerID")
        or item.get("speaker_id")
        or item.get("speakerID")
        or ""
    )
    state = str(item.get("State") or item.get("state") or "Unknown")
    times = item.get("AvailableTrainingTimes")
    if times is None:
        times = item.get("availableTrainingTimes")
    available = int(times) if times is not None else None
    return SpeakerStatus(
        speaker_id=speaker_id,
        state=state,
        available_training_times=available,
        alias=str(item.get("Alias") or item.get("alias") or ""),
        demo_audio=str(item.get("DemoAudio") or item.get("demoAudio") or ""),
    )


def _speaker_from_status_payload(speaker_id: str, data: dict[str, Any]) -> SpeakerStatus:
    status = data.get("status") or data.get("State") or data.get("state")
    if isinstance(status, dict):
        return _speaker_from_mapping({"SpeakerID": speaker_id, **status})
    if status is not None:
        return SpeakerStatus(speaker_id=speaker_id, state=str(status))
    return _speaker_from_mapping({"SpeakerID": speaker_id, **data})
