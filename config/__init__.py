# config/__init__.py

from pathlib import Path
import yaml

from .settings import settings


def load_prompt_config() -> dict:
    """Load prompt configuration from YAML file."""
    config_path = Path(__file__).parent / "prompt_style.yaml"
    if config_path.exists():
        with open(config_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    return {}


prompt_config = load_prompt_config()

__all__ = ["settings", "prompt_config"]
