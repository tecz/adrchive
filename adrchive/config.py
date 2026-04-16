"""Load .adr-config.yml with fallback defaults."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml


DEFAULTS = {
    "adr_dir": "doc/adr",
    "draft_dir": "doc/adr/drafts",
    "min_confidence": 0.75,
    "notify": "terminal",
    "classifier_model": "claude-haiku-4-5-20251001",
    "drafter_model": "claude-sonnet-4-6-20250514",
    "editor_on_promote": False,
    "min_new_messages": 4,
    "session_ttl_days": 7,
    "suggested_tags": [],
}

CONFIG_FILENAME = ".adr-config.yml"


@dataclass
class Config:
    adr_dir: str = DEFAULTS["adr_dir"]
    draft_dir: str = DEFAULTS["draft_dir"]
    min_confidence: float = DEFAULTS["min_confidence"]
    notify: str = DEFAULTS["notify"]
    classifier_model: str = DEFAULTS["classifier_model"]
    drafter_model: str = DEFAULTS["drafter_model"]
    editor_on_promote: bool = DEFAULTS["editor_on_promote"]
    min_new_messages: int = DEFAULTS["min_new_messages"]
    session_ttl_days: int = DEFAULTS["session_ttl_days"]
    suggested_tags: list[str] = field(default_factory=list)

    # Resolved absolute paths (set by load_config)
    project_dir: Path = field(default_factory=lambda: Path.cwd())

    @property
    def adr_path(self) -> Path:
        return self.project_dir / self.adr_dir

    @property
    def draft_path(self) -> Path:
        return self.project_dir / self.draft_dir

    @property
    def index_path(self) -> Path:
        return self.adr_path / "INDEX.md"


def load_config(project_dir: Path | str) -> Config:
    """Load config from .adr-config.yml in *project_dir*, falling back to defaults."""
    project_dir = Path(project_dir).resolve()
    config_file = project_dir / CONFIG_FILENAME

    overrides: dict = {}
    if config_file.is_file():
        try:
            with open(config_file) as f:
                raw = yaml.safe_load(f)
        except yaml.YAMLError:
            raw = None
        if isinstance(raw, dict):
            overrides = raw

    # Only apply keys that Config actually accepts
    valid_keys = {f.name for f in Config.__dataclass_fields__.values() if f.name != "project_dir"}
    filtered = {k: v for k, v in overrides.items() if k in valid_keys}

    return Config(project_dir=project_dir, **filtered)
