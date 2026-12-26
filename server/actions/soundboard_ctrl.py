"""Controlador de efectos de sonido / soundboard (MP3, WAV, OGG)."""

from __future__ import annotations

import logging
import math
import struct
import sys
import wave
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {".mp3", ".wav", ".ogg"}


def _write_synth_wav(path: Path, segments: list[tuple[float, float, float]], sample_rate: int = 22050) -> None:
    """Genera un efecto WAV corto sintetizado (sin dependencias externas)."""
    frames = bytearray()
    for freq_start, freq_end, duration in segments:
        total = max(1, int(sample_rate * duration))
        phase = 0.0
        for i in range(total):
            t = i / total
            freq = freq_start + (freq_end - freq_start) * t
            env = math.sin(math.pi * t) ** 0.5
            # ligera armónica para sonido cyberpunk/arcade
            val = (
                0.7 * math.sin(phase)
                + 0.25 * math.sin(phase * 2.0)
                + 0.05 * math.sin(phase * 3.0)
            )
            sample = max(-32767, min(32767, int(val * env * 22000)))
            frames += struct.pack("<h", sample)
            phase += 2.0 * math.pi * freq / sample_rate

    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(bytes(frames))


class SoundboardController:
    def __init__(self, sounds_dir: Path) -> None:
        self.sounds_dir = sounds_dir
        self.sounds_dir.mkdir(parents=True, exist_ok=True)
        self._ensure_demo_sounds()
        self._mixer_ready = False
        self._pygame: Any = None
        self.last_played: str = ""
        self._init_audio()

    def _ensure_demo_sounds(self) -> None:
        demos: dict[str, list[tuple[float, float, float]]] = {
            "airhorn.wav": [(440, 460, 0.16), (0, 0, 0.03), (440, 455, 0.16), (0, 0, 0.03), (440, 420, 0.42)],
            "laser.wav": [(1600, 220, 0.24)],
            "powerup.wav": [(330, 440, 0.10), (440, 554, 0.10), (554, 659, 0.10), (659, 880, 0.22)],
            "fail.wav": [(392, 370, 0.22), (349, 329, 0.22), (293, 210, 0.42)],
            "alert.wav": [(880, 880, 0.11), (0, 0, 0.05), (1175, 1175, 0.14)],
            "glitch.wav": [(900, 180, 0.06), (220, 1400, 0.06), (1200, 140, 0.09), (600, 950, 0.08)],
            "notify.wav": [(587, 587, 0.09), (880, 880, 0.18)],
        }
        for filename, segments in demos.items():
            target = self.sounds_dir / filename
            if not target.exists():
                try:
                    _write_synth_wav(target, segments)
                except Exception as exc:
                    logger.debug("No se pudo crear sonido demo %s: %s", filename, exc)

    def _init_audio(self) -> None:
        try:
            import pygame  # type: ignore

            pygame.mixer.init()
            self._pygame = pygame
            self._mixer_ready = True
            logger.info("SoundboardController activo con pygame.mixer")
        except Exception as exc:
            self._pygame = None
            self._mixer_ready = False
            logger.warning("pygame.mixer no disponible (modo fallback/simulación): %s", exc)

    def list_sounds(self) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        for entry in sorted(self.sounds_dir.iterdir()):
            if entry.is_file() and entry.suffix.lower() in ALLOWED_EXTENSIONS:
                items.append(
                    {
                        "file": entry.name,
                        "name": entry.stem,
                        "size_kb": round(entry.stat().st_size / 1024, 1),
                    }
                )
        return items

    def resolve_safe_path(self, filename: str) -> Path | None:
        clean = Path(filename).name
        if not clean:
            return None
        target = (self.sounds_dir / clean).resolve()
        if target.parent != self.sounds_dir.resolve():
            return None
        if target.suffix.lower() not in ALLOWED_EXTENSIONS:
            return None
        return target

    def play(self, filename: str, volume: int = 85) -> dict[str, Any]:
        target = self.resolve_safe_path(filename)
        if target is None or not target.exists():
            return {
                "ok": False,
                "error": f"Audio '{filename}' no encontrado. Súbelo en el panel PC → Soundboard.",
            }
        vol = max(0.0, min(1.0, float(volume) / 100.0))
        self.last_played = target.name

        if self._mixer_ready and self._pygame is not None:
            try:
                sound = self._pygame.mixer.Sound(str(target))
                sound.set_volume(vol)
                sound.play()
                return {"ok": True, "detail": f"Sonando: {target.stem}", "sound": target.name}
            except Exception as exc:
                logger.warning("Error reproduciendo con pygame (%s): %s", target.name, exc)

        if sys.platform == "win32" and target.suffix.lower() == ".wav":
            try:
                import winsound  # type: ignore

                winsound.PlaySound(str(target), winsound.SND_FILENAME | winsound.SND_ASYNC)
                return {"ok": True, "detail": f"Sonando (WAV): {target.stem}", "sound": target.name}
            except Exception as exc:
                return {"ok": False, "error": f"Error reproduciendo WAV: {exc}"}

        logger.info("[SIM] soundboard play: %s (vol=%s%%)", target.name, int(vol * 100))
        return {
            "ok": True,
            "simulated": True,
            "detail": f"Sonido (sim): {target.stem}",
            "sound": target.name,
        }

    def stop_all(self) -> dict[str, Any]:
        if self._mixer_ready and self._pygame is not None:
            try:
                self._pygame.mixer.stop()
                return {"ok": True, "detail": "Sonidos detenidos"}
            except Exception:
                pass
        if sys.platform == "win32":
            try:
                import winsound  # type: ignore

                winsound.PlaySound(None, winsound.SND_PURGE)
                return {"ok": True, "detail": "Sonidos detenidos"}
            except Exception:
                pass
        return {"ok": True, "simulated": True, "detail": "Sonidos detenidos (sim)"}

    def save_uploaded(self, filename: str, content: bytes) -> dict[str, Any]:
        clean = Path(filename).name
        ext = Path(clean).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            return {"ok": False, "error": "Formato no soportado. Usa .mp3, .wav o .ogg."}
        if len(content) > 15 * 1024 * 1024:
            return {"ok": False, "error": "El archivo supera el límite de 15 MB."}
        safe_name = "".join(c if c.isalnum() or c in "._- " else "_" for c in clean).strip()
        if not safe_name:
            return {"ok": False, "error": "Nombre de archivo inválido."}
        target = self.sounds_dir / safe_name
        target.write_bytes(content)
        return {"ok": True, "file": safe_name, "sounds": self.list_sounds()}

    def delete_sound(self, filename: str) -> dict[str, Any]:
        target = self.resolve_safe_path(filename)
        if target is None or not target.exists():
            return {"ok": False, "error": "Archivo no encontrado."}
        target.unlink()
        return {"ok": True, "sounds": self.list_sounds()}
