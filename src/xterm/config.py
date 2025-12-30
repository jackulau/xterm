"""
Configuration management for xterm.

This module handles loading and saving configuration for the xterm CLI.
Configuration can be provided via environment variables or a JSON config file.

Environment Variables:
    X_API_KEY / TWITTER_API_KEY
    X_API_SECRET / TWITTER_API_SECRET
    X_ACCESS_TOKEN / TWITTER_ACCESS_TOKEN
    X_ACCESS_TOKEN_SECRET / TWITTER_ACCESS_TOKEN_SECRET
    X_BEARER_TOKEN / TWITTER_BEARER_TOKEN (optional)

Config File Location:
    ~/.xterm/config.json (or $XDG_CONFIG_HOME/xterm/config.json)
"""

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


class ConfigError(Exception):
    """Raised when configuration is missing or invalid."""
    pass


@dataclass
class Config:
    """
    Configuration for xterm API access.

    Attributes:
        api_key: X.com API key (consumer key)
        api_secret: X.com API secret (consumer secret)
        access_token: OAuth access token
        access_token_secret: OAuth access token secret
        bearer_token: Optional bearer token for app-only auth
    """
    api_key: str
    api_secret: str
    access_token: str
    access_token_secret: str
    bearer_token: Optional[str] = None

    @property
    def is_valid(self) -> bool:
        """Check if all required fields are present and non-empty."""
        return all([
            self.api_key,
            self.api_secret,
            self.access_token,
            self.access_token_secret,
        ])


def get_config_dir() -> Path:
    """Get the xterm config directory."""
    xdg_config = os.environ.get("XDG_CONFIG_HOME")
    if xdg_config:
        return Path(xdg_config) / "xterm"
    return Path.home() / ".xterm"


def get_config_file() -> Path:
    """Get the path to the config file."""
    return get_config_dir() / "config.json"


def load_config_from_env() -> Optional[Config]:
    """Load configuration from environment variables."""
    api_key = os.environ.get("X_API_KEY") or os.environ.get("TWITTER_API_KEY")
    api_secret = os.environ.get("X_API_SECRET") or os.environ.get("TWITTER_API_SECRET")
    access_token = os.environ.get("X_ACCESS_TOKEN") or os.environ.get("TWITTER_ACCESS_TOKEN")
    access_token_secret = os.environ.get("X_ACCESS_TOKEN_SECRET") or os.environ.get("TWITTER_ACCESS_TOKEN_SECRET")
    bearer_token = os.environ.get("X_BEARER_TOKEN") or os.environ.get("TWITTER_BEARER_TOKEN")

    if all([api_key, api_secret, access_token, access_token_secret]):
        return Config(
            api_key=api_key,
            api_secret=api_secret,
            access_token=access_token,
            access_token_secret=access_token_secret,
            bearer_token=bearer_token,
        )
    return None


def load_config_from_file() -> Optional[Config]:
    """Load configuration from config file."""
    config_file = get_config_file()
    if not config_file.exists():
        return None

    try:
        with open(config_file, "r") as f:
            data = json.load(f)

        return Config(
            api_key=data.get("api_key", ""),
            api_secret=data.get("api_secret", ""),
            access_token=data.get("access_token", ""),
            access_token_secret=data.get("access_token_secret", ""),
            bearer_token=data.get("bearer_token"),
        )
    except (json.JSONDecodeError, KeyError) as e:
        raise ConfigError(f"Invalid config file: {e}")


def get_config() -> Config:
    """Get configuration from environment or file.

    Environment variables take precedence over config file.
    """
    # Try environment first
    config = load_config_from_env()
    if config and config.is_valid:
        return config

    # Try config file
    config = load_config_from_file()
    if config and config.is_valid:
        return config

    raise ConfigError(
        "No valid configuration found. "
        "Set X_API_KEY, X_API_SECRET, X_ACCESS_TOKEN, X_ACCESS_TOKEN_SECRET "
        "environment variables or create ~/.xterm/config.json"
    )


def save_config(config: Config) -> None:
    """Save configuration to file."""
    config_dir = get_config_dir()
    config_dir.mkdir(parents=True, exist_ok=True)

    config_file = get_config_file()
    with open(config_file, "w") as f:
        json.dump({
            "api_key": config.api_key,
            "api_secret": config.api_secret,
            "access_token": config.access_token,
            "access_token_secret": config.access_token_secret,
            "bearer_token": config.bearer_token,
        }, f, indent=2)

    # Set restrictive permissions
    config_file.chmod(0o600)
