import os
import tomllib
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class Settings:
    chat_base_url: str
    chat_model: str
    chat_api_key: str
    chat_temperature: float | None
    embed_base_url: str
    embed_model: str
    embed_api_key: str
    admin_token: str
    retention_days: int


@dataclass(frozen=True)
class Company:
    id: str
    name: str
    description: str
    tone: str
    contact: str
    path: Path


def load_settings(env=os.environ) -> Settings:
    required = ["CHAT_BASE_URL", "CHAT_MODEL", "CHAT_API_KEY",
                "EMBED_BASE_URL", "EMBED_MODEL", "EMBED_API_KEY", "ADMIN_TOKEN"]
    missing = [key for key in required if not env.get(key, "").strip()]
    if missing:
        raise ConfigError(f"Missing in .env: {', '.join(missing)}. See .env.example.")
    if len(env["ADMIN_TOKEN"]) < 16:
        raise ConfigError("ADMIN_TOKEN must be at least 16 characters.")
    try:
        temperature = float(env["CHAT_TEMPERATURE"]) if env.get("CHAT_TEMPERATURE") else None
        retention_days = int(env.get("RETENTION_DAYS") or 30)
    except ValueError as exc:
        raise ConfigError(f"CHAT_TEMPERATURE and RETENTION_DAYS must be numbers: {exc}") from exc
    if retention_days < 1:
        raise ConfigError("RETENTION_DAYS must be 1 or more.")
    return Settings(
        **{key.lower(): env[key].strip() for key in required},
        chat_temperature=temperature,
        retention_days=retention_days,
    )


def load_companies(root: Path = ROOT / "companies") -> dict[str, Company]:
    companies = {}
    for path in sorted(root.iterdir()):
        if not path.is_dir() or path.name.startswith("_"):
            continue
        file = path / "company.toml"
        try:
            data = tomllib.loads(file.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError) as exc:
            raise ConfigError(f"Cannot read {file}: {exc}") from exc
        fields = ["name", "description", "tone", "contact"]
        missing = [f for f in fields if not str(data.get(f, "")).strip()]
        if missing:
            raise ConfigError(f"Missing in {file}: {', '.join(missing)}")
        if not any((path / "docs").glob("*.md")):
            raise ConfigError(f"{path / 'docs'} needs at least one .md file.")
        companies[path.name] = Company(path.name, *(str(data[f]) for f in fields), path)
    if not companies:
        raise ConfigError(f"No companies in {root}. Copy _template to add one.")
    return companies
