"""
Configuration Management
Handles loading and validation of configuration from files
"""

import json
import yaml
import logging
from pathlib import Path
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class Config:
    """
    Configuration manager for Suno automation.
    Supports both JSON and YAML configuration files.
    """

    DEFAULT_CONFIG = {
        "browser": {
            "headless": False,
            "user_data_dir": "./suno_data",
            "locale": "en-US",
            "timezone": "America/New_York",
            "proxy": None,
        },
        "suno": {
            "base_url": "https://suno.com",
            "login_url": "https://suno.com/login",
            "create_url": "https://suno.com/create",
        },
        "credentials": {
            "email": None,
            "password": None,
            "use_google_oauth": False,
        },
        "generation": {
            "default_style": "custom",
            "default_genre": None,
            "max_retries": 3,
            "wait_timeout": 300,  # seconds
        },
        "download": {
            "output_dir": "./suno_output",
            "format": "mp3",
        },
        "logging": {
            "level": "INFO",
            "file": "./suno_automation.log",
        },
    }

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize configuration.

        Args:
            config_path: Path to configuration file (JSON or YAML)
        """
        self.config = self.DEFAULT_CONFIG.copy()

        if config_path:
            self.load_from_file(config_path)

    def load_from_file(self, path: str) -> None:
        """
        Load configuration from file.

        Args:
            path: Path to configuration file
        """
        config_path = Path(path)

        if not config_path.exists():
            logger.warning(f"Config file not found: {path}, using defaults")
            return

        try:
            with open(config_path, "r", encoding="utf-8") as f:
                if config_path.suffix.lower() in [".yaml", ".yml"]:
                    loaded_config = yaml.safe_load(f)
                elif config_path.suffix.lower() == ".json":
                    loaded_config = json.load(f)
                else:
                    raise ValueError(f"Unsupported config format: {config_path.suffix}")

            # Merge with defaults
            self._deep_merge(self.config, loaded_config)
            logger.info(f"Loaded configuration from {path}")

        except Exception as e:
            logger.error(f"Error loading config file: {e}")
            raise

    def _deep_merge(self, base: Dict, update: Dict) -> None:
        """
        Deep merge update dict into base dict.

        Args:
            base: Base dictionary to update
            update: Dictionary with updates
        """
        for key, value in update.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._deep_merge(base[key], value)
            else:
                base[key] = value

    def get(self, key_path: str, default: Any = None) -> Any:
        """
        Get configuration value by dot-separated path.

        Args:
            key_path: Dot-separated path (e.g., "browser.headless")
            default: Default value if key not found

        Returns:
            Configuration value or default
        """
        keys = key_path.split(".")
        value = self.config

        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default

        return value

    def set(self, key_path: str, value: Any) -> None:
        """
        Set configuration value by dot-separated path.

        Args:
            key_path: Dot-separated path (e.g., "browser.headless")
            value: Value to set
        """
        keys = key_path.split(".")
        config = self.config

        for key in keys[:-1]:
            if key not in config:
                config[key] = {}
            config = config[key]

        config[keys[-1]] = value

    def save_to_file(self, path: str, format: str = "yaml") -> None:
        """
        Save current configuration to file.

        Args:
            path: Path to save configuration
            format: Output format ("yaml" or "json")
        """
        config_path = Path(path)
        config_path.parent.mkdir(parents=True, exist_ok=True)

        with open(config_path, "w", encoding="utf-8") as f:
            if format.lower() == "yaml":
                yaml.dump(self.config, f, default_flow_style=False, sort_keys=False)
            else:
                json.dump(self.config, f, indent=2)

        logger.info(f"Saved configuration to {path}")

    def to_dict(self) -> Dict[str, Any]:
        """Return configuration as dictionary."""
        return self.config.copy()

    def validate(self) -> bool:
        """
        Validate configuration.

        Returns:
            True if valid, False otherwise
        """
        required_keys = [
            "browser",
            "suno",
            "generation",
            "download",
            "logging",
        ]

        for key in required_keys:
            if key not in self.config:
                logger.error(f"Missing required config section: {key}")
                return False

        return True

    @classmethod
    def create_default_config(cls, path: str = "config.yaml") -> "Config":
        """
        Create default configuration file.

        Args:
            path: Path to save default config

        Returns:
            Config instance
        """
        config = cls()
        config.save_to_file(path, format="yaml")
        logger.info(f"Created default config at {path}")
        return config


def setup_logging(config: Config) -> logging.Logger:
    """
    Setup logging based on configuration.

    Args:
        config: Configuration instance

    Returns:
        Configured logger
    """
    log_level = getattr(logging, config.get("logging.level", "INFO").upper())
    log_file = config.get("logging.file", "suno_automation.log")

    # Create logs directory if needed
    Path(log_file).parent.mkdir(parents=True, exist_ok=True)

    # Configure root logger
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )

    return logging.getLogger(__name__)
