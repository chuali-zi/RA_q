from __future__ import annotations

from pathlib import Path

# src/shadow/paths.py → parents[2] = 项目根目录
PROJECT_ROOT = Path(__file__).resolve().parents[2]

CONFIG_DIR = PROJECT_ROOT / "config"
PROVIDERS_CONFIG_DIR = CONFIG_DIR / "providers"
SCRIPTS_DIR = PROJECT_ROOT / "scripts"
OUTPUT_ROOT = PROJECT_ROOT / "output"
REFERENCES_ROOT = PROJECT_ROOT / "references"
