from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

from .paths import PROJECT_ROOT


class AppSettings:
    """项目级配置：路径、默认 provider 等。"""

    def __init__(self, env_file: Path | None = None) -> None:
        load_dotenv(env_file or PROJECT_ROOT / ".env")

        scripts_dir = os.getenv("SHADOW_SCRIPTS_DIR", "scripts").strip()
        output_root = os.getenv("SHADOW_OUTPUT_DIR", "output").strip()
        self.default_provider = os.getenv("SHADOW_DEFAULT_PROVIDER", "volcengine").strip()

        self.scripts_dir = (PROJECT_ROOT / scripts_dir).resolve()
        self.output_root = (PROJECT_ROOT / output_root).resolve()

    def provider_output_dir(self, provider: str) -> Path:
        return self.output_root / provider

    def script_output_dir(self, provider: str, script_source_path: str | Path) -> Path:
        slug = Path(script_source_path).stem
        return self.provider_output_dir(provider) / slug
