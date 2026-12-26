"""Persistencia de configuración JSON para Stream Deck Local."""

from __future__ import annotations

import json
import secrets
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from paths import get_bundle_dir, get_data_dir

BUNDLE_DIR = get_bundle_dir()
DATA_DIR = get_data_dir()
CONFIG_PATH = DATA_DIR / "config.json"
DEFAULT_CONFIG_PATH = BUNDLE_DIR / "config.default.json"


class ServerSettings(BaseModel):
    host: str = "0.0.0.0"
    port: int = 8765
    token: str = ""
    require_token_remote: bool = True


class ObsSettings(BaseModel):
    host: str = "127.0.0.1"
    port: int = 4455
    password: str = ""
    auto_connect: bool = True


class GridSettings(BaseModel):
    columns: int = Field(default=4, ge=2, le=8)
    rows: int = Field(default=2, ge=1, le=6)


class DeckButton(BaseModel):
    id: str
    label: str
    icon: str = "apps-outline"
    color: str = "#2563EB"
    action: str
    params: dict[str, Any] = Field(default_factory=dict)


class DeckPage(BaseModel):
    id: str
    name: str
    icon: str = "grid"
    buttons: list[DeckButton] = Field(default_factory=list)


class AppConfig(BaseModel):
    server: ServerSettings = Field(default_factory=ServerSettings)
    obs: ObsSettings = Field(default_factory=ObsSettings)
    grid: GridSettings = Field(default_factory=GridSettings)
    pages: list[DeckPage] = Field(default_factory=list)


class ConfigStore:
    def __init__(self, path: Path = CONFIG_PATH, default_path: Path = DEFAULT_CONFIG_PATH) -> None:
        self.path = path
        self.default_path = default_path
        self.config: AppConfig = self._load()

    def _load(self) -> AppConfig:
        source = self.path if self.path.exists() else self.default_path
        raw = json.loads(source.read_text(encoding="utf-8"))
        cfg = AppConfig.model_validate(raw)
        changed = False
        if not cfg.server.token:
            cfg.server.token = f"{secrets.randbelow(900000) + 100000}"
            changed = True
        if not self.path.exists() or changed:
            self.save(cfg)
        return cfg

    def save(self, cfg: AppConfig | None = None) -> AppConfig:
        if cfg is not None:
            self.config = cfg
        self.path.write_text(
            json.dumps(self.config.model_dump(), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        return self.config

    def public_dict(self) -> dict[str, Any]:
        """Devuelve la configuración sin exponer el token ni contraseña de OBS."""
        data = self.config.model_dump()
        data["server"]["token"] = "***" if data["server"]["token"] else ""
        data["obs"]["has_password"] = bool(data["obs"].get("password"))
        data["obs"]["password"] = ""
        return data

    def regenerate_token(self) -> str:
        self.config.server.token = f"{secrets.randbelow(900000) + 100000}"
        self.save()
        return self.config.server.token

    def find_button(self, button_id: str) -> DeckButton | None:
        for page in self.config.pages:
            for btn in page.buttons:
                if btn.id == button_id:
                    return btn
        return None
