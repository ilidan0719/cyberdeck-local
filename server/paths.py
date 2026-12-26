"""Resolución de rutas compatible con ejecución normal y ejecutable PyInstaller (.exe)."""

from __future__ import annotations

import os
import sys
from pathlib import Path


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def get_bundle_dir() -> Path:
    """Carpeta de recursos de solo lectura (web/, config.default.json, sounds/ base)."""
    if is_frozen() and hasattr(sys, "_MEIPASS"):
        return Path(getattr(sys, "_MEIPASS"))
    return Path(__file__).resolve().parent


def get_data_dir() -> Path:
    """Carpeta escribible para config.json y audios del Soundboard."""
    if is_frozen():
        if sys.platform == "win32":
            base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
            target = (Path(base) / "CyberDeckLocal") if base else (Path.home() / "CyberDeckLocal")
        else:
            target = Path.home() / ".cyberdeck-local"
        target.mkdir(parents=True, exist_ok=True)
        return target
    return Path(__file__).resolve().parent
