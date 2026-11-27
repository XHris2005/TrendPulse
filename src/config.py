import os
from pathlib import Path
import yaml
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
CONFIG_FILE = BASE_DIR / "config.yaml"
ENV_FILE = BASE_DIR / ".env"

load_dotenv(ENV_FILE)

def get_env_variable(key: str, default: str = "") -> str:
    return os.getenv(key, default)

def set_env_variable(key: str, value: str):
    os.environ[key] = value
    lines = []
    if ENV_FILE.exists():
        lines = ENV_FILE.read_text(encoding="utf-8").splitlines()
    
    updated = False
    new_lines = []
    for line in lines:
        if line.startswith(f"{key}="):
            new_lines.append(f"{key}={value}")
            updated = True
        else:
            new_lines.append(line)
    if not updated:
        new_lines.append(f"{key}={value}")
    
    ENV_FILE.write_text("\n".join(new_lines) + "\n", encoding="utf-8")

def load_config() -> dict:
    if not CONFIG_FILE.exists():
        return {}
    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}

def get_gemini_api_key() -> str:
    return os.getenv("GEMINI_API_KEY", "").strip()

def has_gemini_key() -> bool:
    key = get_gemini_api_key()
    return bool(key and key != "your_gemini_api_key_here")

def get_app_password() -> str:
    return os.getenv("APP_PASSWORD", "").strip()
