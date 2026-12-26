"""Controlador de atajos de teclado, push-to-talk, escritura y macros."""

from __future__ import annotations

import logging
import sys
import time
from typing import Any

logger = logging.getLogger(__name__)

# Mapeo de nombres amigables a nombres de teclas de pyautogui
KEY_ALIASES: dict[str, str] = {
    "control": "ctrl",
    "ctl": "ctrl",
    "cmd": "win",
    "super": "win",
    "windows": "win",
    "meta": "win",
    "option": "alt",
    "return": "enter",
    "esc": "escape",
    "del": "delete",
    "ins": "insert",
    "pgup": "pageup",
    "pgdn": "pagedown",
    "spacebar": "space",
    "backtick": "`",
    "grave": "`",
}


class KeyboardController:
    def __init__(self) -> None:
        self._pyautogui: Any = None
        self.simulated: bool = True
        self._held_combos: set[str] = set()
        self.discord_muted: bool = False
        self.discord_deafened: bool = False
        self.discord_ptt_active: bool = False
        self._init_backend()

    def _init_backend(self) -> None:
        try:
            import pyautogui  # type: ignore

            pyautogui.FAILSAFE = False
            pyautogui.PAUSE = 0.02
            self._pyautogui = pyautogui
            self.simulated = False
            logger.info("KeyboardController activo con pyautogui (%s)", sys.platform)
        except Exception as exc:
            self._pyautogui = None
            self.simulated = True
            logger.warning("KeyboardController en modo simulación: %s", exc)

    def _normalize_key(self, raw: str) -> str:
        k = raw.strip().lower()
        return KEY_ALIASES.get(k, k)

    def _parse_combo(self, combo: str) -> list[str]:
        parts = [self._normalize_key(p) for p in combo.replace(" ", "").split("+")]
        return [p for p in parts if p]

    def get_discord_state(self) -> dict[str, Any]:
        return {
            "muted": self.discord_muted,
            "deafened": self.discord_deafened,
            "ptt_active": self.discord_ptt_active,
        }

    def hotkey(self, keys: str) -> dict[str, Any]:
        parsed = self._parse_combo(keys)
        if not parsed:
            return {"ok": False, "error": "Combinación de teclas vacía"}
        if self.simulated or self._pyautogui is None:
            logger.info("[SIM] hotkey: %s", " + ".join(parsed))
            return {"ok": True, "simulated": True, "detail": f"Atajo simulado: {'+'.join(parsed)}"}

        if len(parsed) == 1:
            self._pyautogui.press(parsed[0])
        else:
            self._pyautogui.hotkey(*parsed)
        logger.info("Ejecutado hotkey: %s", "+".join(parsed))
        return {"ok": True, "simulated": False, "detail": f"Atajo enviado: {'+'.join(parsed)}"}

    def key_down(self, keys: str) -> dict[str, Any]:
        parsed = self._parse_combo(keys)
        if not parsed:
            return {"ok": False, "error": "Combinación vacía"}
        combo_id = "+".join(parsed)
        self._held_combos.add(combo_id)
        if self.simulated or self._pyautogui is None:
            logger.info("[SIM] key_down: %s", combo_id)
            return {"ok": True, "simulated": True, "detail": f"Manteniendo: {combo_id}"}
        for k in parsed:
            self._pyautogui.keyDown(k)
        return {"ok": True, "simulated": False, "detail": f"Manteniendo: {combo_id}"}

    def key_up(self, keys: str) -> dict[str, Any]:
        parsed = self._parse_combo(keys)
        if not parsed:
            return {"ok": False, "error": "Combinación vacía"}
        combo_id = "+".join(parsed)
        self._held_combos.discard(combo_id)
        if self.simulated or self._pyautogui is None:
            logger.info("[SIM] key_up: %s", combo_id)
            return {"ok": True, "simulated": True, "detail": f"Soltado: {combo_id}"}
        for k in reversed(parsed):
            self._pyautogui.keyUp(k)
        return {"ok": True, "simulated": False, "detail": f"Soltado: {combo_id}"}

    def discord_toggle_mute(self, keys: str = "ctrl+shift+m") -> dict[str, Any]:
        res = self.hotkey(keys)
        if res.get("ok"):
            self.discord_muted = not self.discord_muted
            if not self.discord_muted and self.discord_deafened:
                self.discord_deafened = False
            label = "Discord: Mic silenciado" if self.discord_muted else "Discord: Mic activo"
            return {**res, "detail": label, "discord": self.get_discord_state()}
        return res

    def discord_toggle_deafen(self, keys: str = "ctrl+shift+d") -> dict[str, Any]:
        res = self.hotkey(keys)
        if res.get("ok"):
            self.discord_deafened = not self.discord_deafened
            if self.discord_deafened:
                self.discord_muted = True
            label = "Discord: Ensordecido" if self.discord_deafened else "Discord: Audio activo"
            return {**res, "detail": label, "discord": self.get_discord_state()}
        return res

    def discord_ptt(self, keys: str = "ctrl+shift+p", phase: str = "tap", hold_ms: int = 1200) -> dict[str, Any]:
        p = phase.strip().lower()
        if p == "down":
            self.discord_ptt_active = True
            res = self.key_down(keys)
            return {**res, "detail": "PTT activo (hablando)", "discord": self.get_discord_state()}
        if p == "up":
            self.discord_ptt_active = False
            res = self.key_up(keys)
            return {**res, "detail": "PTT liberado", "discord": self.get_discord_state()}
        # Modo toque rápido: mantiene el PTT brevemente
        self.discord_ptt_active = True
        self.key_down(keys)
        time.sleep(max(0.1, min(hold_ms / 1000.0, 5.0)))
        self.key_up(keys)
        self.discord_ptt_active = False
        return {
            "ok": True,
            "simulated": self.simulated,
            "detail": "PTT enviado",
            "discord": self.get_discord_state(),
        }

    def press_key(self, key: str) -> dict[str, Any]:
        normalized = self._normalize_key(key)
        if not normalized:
            return {"ok": False, "error": "Tecla vacía"}
        if self.simulated or self._pyautogui is None:
            logger.info("[SIM] key: %s", normalized)
            return {"ok": True, "simulated": True, "detail": f"Tecla simulada: {normalized}"}
        self._pyautogui.press(normalized)
        return {"ok": True, "simulated": False, "detail": f"Tecla enviada: {normalized}"}

    def type_text(self, text: str) -> dict[str, Any]:
        if not text:
            return {"ok": False, "error": "Texto vacío"}
        if self.simulated or self._pyautogui is None:
            logger.info("[SIM] text: %s", text)
            return {"ok": True, "simulated": True, "detail": f"Texto simulado ({len(text)} chars)"}

        try:
            from pynput.keyboard import Controller as PynputKeyboard  # type: ignore

            kb = PynputKeyboard()
            kb.type(text)
            return {"ok": True, "simulated": False, "detail": f"Texto escrito ({len(text)} chars)"}
        except Exception:
            self._pyautogui.write(text, interval=0.01)
            return {"ok": True, "simulated": False, "detail": f"Texto escrito ({len(text)} chars)"}

    def run_macro(self, steps: list[dict[str, Any]]) -> dict[str, Any]:
        if not steps:
            return {"ok": False, "error": "La macro no tiene pasos"}
        executed = 0
        for step in steps[:40]:
            stype = str(step.get("type", "hotkey")).lower()
            value = str(step.get("value", ""))
            if stype == "delay":
                ms = max(0, min(int(step.get("ms", 100)), 5000))
                time.sleep(ms / 1000.0)
            elif stype == "hotkey":
                self.hotkey(value)
            elif stype == "key":
                self.press_key(value)
            elif stype == "text":
                self.type_text(value)
            executed += 1
        return {
            "ok": True,
            "simulated": self.simulated,
            "detail": f"Macro ejecutada ({executed} pasos)",
        }
