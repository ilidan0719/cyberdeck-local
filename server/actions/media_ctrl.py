"""Controlador de volumen maestro y teclas multimedia (Windows pycaw + fallback)."""

from __future__ import annotations

import logging
import sys
from typing import Any

logger = logging.getLogger(__name__)

MEDIA_KEY_MAP = {
    "playpause": "playpause",
    "play": "playpause",
    "pause": "playpause",
    "next": "nexttrack",
    "nexttrack": "nexttrack",
    "prev": "prevtrack",
    "previous": "prevtrack",
    "prevtrack": "prevtrack",
    "stop": "stop",
    "vol_up": "volumeup",
    "volumeup": "volumeup",
    "vol_down": "volumedown",
    "volumedown": "volumedown",
    "mute": "volumemute",
    "volumemute": "volumemute",
}

# Códigos VK de Windows para fallback directo via ctypes si pyautogui no está disponible
WIN_VK_MAP = {
    "playpause": 0xB3,
    "nexttrack": 0xB0,
    "prevtrack": 0xB1,
    "stop": 0xB2,
    "volumeup": 0xAF,
    "volumedown": 0xAE,
    "volumemute": 0xAD,
}


class MediaController:
    def __init__(self) -> None:
        self.is_windows = sys.platform == "win32"
        self._has_pycaw = False
        self._pyautogui: Any = None
        self._sim_volume = 65
        self._sim_muted = False
        self._init_backends()

    def _init_backends(self) -> None:
        if self.is_windows:
            try:
                import comtypes  # type: ignore  # noqa: F401
                import pycaw  # type: ignore  # noqa: F401

                self._has_pycaw = True
                logger.info("MediaController usando pycaw para volumen real de Windows")
            except Exception as exc:
                logger.warning("pycaw no disponible, usando teclas multimedia: %s", exc)

        try:
            import pyautogui  # type: ignore

            pyautogui.FAILSAFE = False
            self._pyautogui = pyautogui
        except Exception:
            self._pyautogui = None

    def _get_win_endpoint(self) -> Any:
        import comtypes  # type: ignore
        from ctypes import POINTER, cast
        from comtypes import CLSCTX_ALL  # type: ignore
        from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume  # type: ignore

        comtypes.CoInitialize()
        devices = AudioUtilities.GetSpeakers()
        # Compatibilidad con pycaw antiguo y reciente
        if hasattr(devices, "EndpointVolume"):
            return devices.EndpointVolume
        interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        return cast(interface, POINTER(IAudioEndpointVolume))

    def get_state(self) -> dict[str, Any]:
        if self._has_pycaw:
            try:
                import comtypes  # type: ignore

                ep = self._get_win_endpoint()
                level = round(float(ep.GetMasterVolumeLevelScalar()) * 100)
                muted = bool(ep.GetMute())
                comtypes.CoUninitialize()
                return {"volume": max(0, min(100, level)), "muted": muted, "simulated": False}
            except Exception as exc:
                logger.warning("Error leyendo volumen Windows: %s", exc)
        return {"volume": self._sim_volume, "muted": self._sim_muted, "simulated": True}

    def set_volume(self, level: int) -> dict[str, Any]:
        clamped = max(0, min(100, int(level)))
        if self._has_pycaw:
            try:
                import comtypes  # type: ignore

                ep = self._get_win_endpoint()
                ep.SetMasterVolumeLevelScalar(clamped / 100.0, None)
                if clamped > 0 and ep.GetMute():
                    ep.SetMute(0, None)
                comtypes.CoUninitialize()
                state = self.get_state()
                return {"ok": True, "detail": f"Volumen: {state['volume']}%", "media": state}
            except Exception as exc:
                logger.warning("Error ajustando volumen Windows: %s", exc)
        self._sim_volume = clamped
        if clamped > 0:
            self._sim_muted = False
        state = {"volume": self._sim_volume, "muted": self._sim_muted, "simulated": True}
        return {"ok": True, "simulated": True, "detail": f"Volumen (sim): {clamped}%", "media": state}

    def step_volume(self, delta: int) -> dict[str, Any]:
        current = self.get_state()
        return self.set_volume(current["volume"] + int(delta))

    def toggle_mute(self) -> dict[str, Any]:
        if self._has_pycaw:
            try:
                import comtypes  # type: ignore

                ep = self._get_win_endpoint()
                new_mute = not bool(ep.GetMute())
                ep.SetMute(1 if new_mute else 0, None)
                comtypes.CoUninitialize()
                state = self.get_state()
                label = "silenciado" if state["muted"] else "activo"
                return {"ok": True, "detail": f"Audio {label}", "media": state}
            except Exception as exc:
                logger.warning("Error cambiando mute Windows: %s", exc)
        self._sim_muted = not self._sim_muted
        state = {"volume": self._sim_volume, "muted": self._sim_muted, "simulated": True}
        label = "silenciado" if self._sim_muted else "activo"
        return {"ok": True, "simulated": True, "detail": f"Audio (sim) {label}", "media": state}

    def send_media_key(self, command: str) -> dict[str, Any]:
        cmd = command.strip().lower()
        mapped = MEDIA_KEY_MAP.get(cmd)
        if not mapped:
            return {"ok": False, "error": f"Comando multimedia desconocido: {command}"}

        # Para mute/volumen preferimos la API precisa si está disponible
        if mapped == "volumemute":
            return self.toggle_mute()
        if mapped == "volumeup":
            return self.step_volume(5)
        if mapped == "volumedown":
            return self.step_volume(-5)

        if self._pyautogui is not None:
            self._pyautogui.press(mapped)
            return {"ok": True, "simulated": False, "detail": f"Multimedia: {mapped}"}

        if self.is_windows and mapped in WIN_VK_MAP:
            import ctypes

            vk = WIN_VK_MAP[mapped]
            ctypes.windll.user32.keybd_event(vk, 0, 0, 0)
            ctypes.windll.user32.keybd_event(vk, 0, 2, 0)
            return {"ok": True, "simulated": False, "detail": f"Multimedia (VK): {mapped}"}

        logger.info("[SIM] media key: %s", mapped)
        return {"ok": True, "simulated": True, "detail": f"Multimedia (sim): {mapped}"}
