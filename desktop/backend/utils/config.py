"""
Configuration management for OmniVoice Desktop.

Loads and merges default config with user config (TOML format).
"""

import os
import shutil
from pathlib import Path
from typing import Any, Optional

try:
    import tomllib  # Python 3.11+
except ImportError:
    import tomli as tomllib  # Fallback for Python 3.10


DEFAULT_CONFIG_PATH = Path(__file__).parent.parent.parent / "config" / "default_config.toml"
USER_CONFIG_DIR = Path(os.path.expanduser("~/.omnivoice"))
USER_CONFIG_PATH = USER_CONFIG_DIR / "config.toml"


def _deep_merge(base: dict, override: dict) -> dict:
    """Deep merge override into base dict."""
    result = base.copy()
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def load_config() -> dict[str, Any]:
    """Load configuration, merging defaults with user overrides.

    Priority: user config > default config
    """
    # Load defaults
    config = {}
    if DEFAULT_CONFIG_PATH.exists():
        with open(DEFAULT_CONFIG_PATH, "rb") as f:
            config = tomllib.load(f)

    # Load user overrides
    if USER_CONFIG_PATH.exists():
        with open(USER_CONFIG_PATH, "rb") as f:
            user_config = tomllib.load(f)
        config = _deep_merge(config, user_config)

    return config


def ensure_user_config() -> Path:
    """Ensure user config file exists (copy default if needed).

    Returns:
        Path to user config file.
    """
    USER_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    if not USER_CONFIG_PATH.exists() and DEFAULT_CONFIG_PATH.exists():
        shutil.copy2(DEFAULT_CONFIG_PATH, USER_CONFIG_PATH)
    return USER_CONFIG_PATH


def get_config_value(key_path: str, default: Any = None) -> Any:
    """Get a specific config value using dot-notation path.

    Example: get_config_value("engine.device") -> "auto"
    """
    config = load_config()
    keys = key_path.split(".")
    current = config
    for key in keys:
        if isinstance(current, dict) and key in current:
            current = current[key]
        else:
            return default
    return current
