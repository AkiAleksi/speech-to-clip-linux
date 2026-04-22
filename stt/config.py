"""User configuration loaded from ~/.config/speech-to-clip/config.toml."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field, asdict
from pathlib import Path

from platformdirs import user_config_dir, user_cache_dir

APP_NAME = "speech-to-clip"

CONFIG_DIR = Path(user_config_dir(APP_NAME))
CONFIG_PATH = CONFIG_DIR / "config.toml"
CACHE_DIR = Path(user_cache_dir(APP_NAME))
MODEL_DIR = CACHE_DIR / "models"


@dataclass
class Config:
    # Whisper model: tiny | base | small | medium | large-v3
    # small is the minimum viable for Finnish; medium is noticeably better.
    model: str = "small"
    # int8 is the CPU sweet spot (fastest, minor quality loss).
    compute_type: str = "int8"
    device: str = "cpu"
    language: str = "fi"
    # Microphone sample rate. Whisper expects 16 kHz internally; we record at 16k directly.
    sample_rate: int = 16000
    # Auto-paste into the focused window after transcription.
    auto_paste: bool = True
    # Max recording length in seconds (safety valve).
    max_recording_seconds: int = 120
    # Global hotkey — pynput syntax. Examples:
    #   "<ctrl>+<alt>+<space>"  (default)
    #   "<ctrl>+<shift>+r"
    #   "<super>+v"
    hotkey: str = "<ctrl>+<alt>+<space>"

    @classmethod
    def load(cls) -> "Config":
        if not CONFIG_PATH.exists():
            return cls()
        with CONFIG_PATH.open("rb") as f:
            data = tomllib.load(f)
        known = {k: v for k, v in data.items() if k in cls.__dataclass_fields__}
        return cls(**known)

    def ensure_dirs(self) -> None:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        MODEL_DIR.mkdir(parents=True, exist_ok=True)
