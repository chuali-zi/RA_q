from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from shadow.core.models import Script

if TYPE_CHECKING:
    from shadow.providers.auth import AuthReport


@dataclass
class LineOutput:
    line_id: str
    character_id: str
    speaker: str
    text: str
    output_path: Path
    logid: str | None = None


class TTSProvider(ABC):
    """配音模型工具的统一接口。新增模型时实现此抽象类并注册到 registry。"""

    name: str
    display_name: str

    @abstractmethod
    def synthesize_script(
        self,
        script: Script,
        *,
        output_dir: Path | None = None,
        dry_run: bool = False,
    ) -> list[LineOutput]:
        raise NotImplementedError

    def verify_auth(self) -> AuthReport:
        raise NotImplementedError(f"{self.name} 尚未实现本地鉴权检查")
