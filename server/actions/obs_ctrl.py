"""Controlador de OBS Studio vía OBS WebSocket v5 (obsws-python)."""

from __future__ import annotations

import logging
import threading
from typing import Any

logger = logging.getLogger(__name__)


class ObsController:
    def __init__(self, host: str = "127.0.0.1", port: int = 4455, password: str = "") -> None:
        self.host = host
        self.port = port
        self.password = password
        self._client: Any = None
        self._lock = threading.Lock()
        self.connected: bool = False
        self.last_error: str = ""
        self.current_scene: str = ""
        self.scenes: list[str] = []
        self.streaming: bool = False
        self.recording: bool = False
        self.record_paused: bool = False
        self.virtual_cam: bool = False
        self.muted_inputs: dict[str, bool] = {}

    def configure(self, host: str, port: int, password: str | None = None) -> None:
        self.host = host.strip() or "127.0.0.1"
        self.port = int(port)
        if password is not None:
            self.password = password

    def connect(self) -> dict[str, Any]:
        with self._lock:
            self._disconnect_locked()
            try:
                import obsws_python as obs  # type: ignore
            except Exception:
                self.last_error = "obsws-python no instalado"
                return {"ok": False, "error": self.last_error}

            try:
                client = obs.ReqClient(
                    host=self.host,
                    port=self.port,
                    password=self.password,
                    timeout=3,
                )
                self._client = client
                self.connected = True
                self.last_error = ""
                self._refresh_locked()
                logger.info("Conectado a OBS Studio en %s:%s", self.host, self.port)
                return {"ok": True, "detail": f"OBS conectado ({self.current_scene or 'OK'})", "obs": self.get_state()}
            except Exception as exc:
                self._client = None
                self.connected = False
                self.last_error = str(exc)
                logger.info("No se pudo conectar a OBS (%s:%s): %s", self.host, self.port, exc)
                return {"ok": False, "error": f"No se pudo conectar a OBS: {exc}", "obs": self.get_state()}

    def _disconnect_locked(self) -> None:
        if self._client is not None:
            try:
                self._client.disconnect()
            except Exception:
                pass
        self._client = None
        self.connected = False

    def disconnect(self) -> None:
        with self._lock:
            self._disconnect_locked()

    def _refresh_locked(self) -> None:
        if self._client is None:
            return
        try:
            scene_resp = self._client.get_scene_list()
            self.current_scene = getattr(scene_resp, "current_program_scene_name", "") or ""
            raw_scenes = getattr(scene_resp, "scenes", []) or []
            self.scenes = [s.get("sceneName", "") for s in raw_scenes if s.get("sceneName")][::-1]

            stream_resp = self._client.get_stream_status()
            self.streaming = bool(getattr(stream_resp, "output_active", False))

            rec_resp = self._client.get_record_status()
            self.recording = bool(getattr(rec_resp, "output_active", False))
            self.record_paused = bool(getattr(rec_resp, "output_paused", False))

            try:
                vc_resp = self._client.get_virtual_cam_status()
                self.virtual_cam = bool(getattr(vc_resp, "output_active", False))
            except Exception:
                self.virtual_cam = False

            try:
                inputs_resp = self._client.get_input_list()
                muted_map: dict[str, bool] = {}
                for inp in getattr(inputs_resp, "inputs", []) or []:
                    name = inp.get("inputName", "")
                    if not name:
                        continue
                    try:
                        m = self._client.get_input_mute(name)
                        muted_map[name] = bool(getattr(m, "input_muted", False))
                    except Exception:
                        continue
                self.muted_inputs = muted_map
            except Exception:
                pass
        except Exception as exc:
            logger.warning("OBS perdió conexión durante refresh: %s", exc)
            self._disconnect_locked()
            self.last_error = str(exc)

    def refresh(self) -> dict[str, Any]:
        with self._lock:
            if self.connected:
                self._refresh_locked()
        return self.get_state()

    def get_state(self) -> dict[str, Any]:
        return {
            "connected": self.connected,
            "host": self.host,
            "port": self.port,
            "current_scene": self.current_scene,
            "scenes": self.scenes,
            "streaming": self.streaming,
            "recording": self.recording,
            "record_paused": self.record_paused,
            "virtual_cam": self.virtual_cam,
            "muted_inputs": self.muted_inputs,
            "error": self.last_error,
        }

    def _ensure_connected(self) -> dict[str, Any] | None:
        if not self.connected or self._client is None:
            res = self.connect()
            if not res.get("ok"):
                return {
                    "ok": False,
                    "error": "OBS no conectado. Activa Herramientas → Ajustes del servidor WebSocket en OBS (puerto 4455).",
                    "obs": self.get_state(),
                }
        return None

    def set_scene(self, scene_name: str) -> dict[str, Any]:
        err = self._ensure_connected()
        if err:
            return err
        with self._lock:
            try:
                self._client.set_current_program_scene(scene_name)
                self.current_scene = scene_name
                return {"ok": True, "detail": f"Escena: {scene_name}", "obs": self.get_state()}
            except Exception as exc:
                self.last_error = str(exc)
                return {"ok": False, "error": f"Error cambiando escena: {exc}", "obs": self.get_state()}

    def toggle_stream(self) -> dict[str, Any]:
        err = self._ensure_connected()
        if err:
            return err
        with self._lock:
            try:
                resp = self._client.toggle_stream()
                self.streaming = bool(getattr(resp, "output_active", not self.streaming))
                label = "Transmisión iniciada" if self.streaming else "Transmisión detenida"
                return {"ok": True, "detail": label, "obs": self.get_state()}
            except Exception as exc:
                self.last_error = str(exc)
                return {"ok": False, "error": f"Error stream OBS: {exc}", "obs": self.get_state()}

    def toggle_record(self) -> dict[str, Any]:
        err = self._ensure_connected()
        if err:
            return err
        with self._lock:
            try:
                resp = self._client.toggle_record()
                self.recording = bool(getattr(resp, "output_active", not self.recording))
                if not self.recording:
                    self.record_paused = False
                label = "Grabando en OBS" if self.recording else "Grabación detenida"
                return {"ok": True, "detail": label, "obs": self.get_state()}
            except Exception as exc:
                self.last_error = str(exc)
                return {"ok": False, "error": f"Error grabación OBS: {exc}", "obs": self.get_state()}

    def pause_record(self) -> dict[str, Any]:
        err = self._ensure_connected()
        if err:
            return err
        with self._lock:
            try:
                self._client.toggle_record_pause()
                self._refresh_locked()
                return {
                    "ok": True,
                    "detail": "Grabación pausada" if self.record_paused else "Grabación reanudada",
                    "obs": self.get_state(),
                }
            except Exception as exc:
                self.last_error = str(exc)
                return {"ok": False, "error": f"Error pausa OBS: {exc}", "obs": self.get_state()}

    def toggle_input_mute(self, input_name: str) -> dict[str, Any]:
        err = self._ensure_connected()
        if err:
            return err
        with self._lock:
            try:
                resp = self._client.toggle_input_mute(input_name)
                muted = bool(getattr(resp, "input_muted", not self.muted_inputs.get(input_name, False)))
                self.muted_inputs[input_name] = muted
                label = "silenciado" if muted else "activo"
                return {"ok": True, "detail": f"{input_name}: {label}", "obs": self.get_state()}
            except Exception as exc:
                self.last_error = str(exc)
                return {"ok": False, "error": f"Error audio OBS ({input_name}): {exc}", "obs": self.get_state()}

    def toggle_virtual_cam(self) -> dict[str, Any]:
        err = self._ensure_connected()
        if err:
            return err
        with self._lock:
            try:
                resp = self._client.toggle_virtual_cam()
                self.virtual_cam = bool(getattr(resp, "output_active", not self.virtual_cam))
                label = "Cámara virtual activa" if self.virtual_cam else "Cámara virtual apagada"
                return {"ok": True, "detail": label, "obs": self.get_state()}
            except Exception as exc:
                self.last_error = str(exc)
                return {"ok": False, "error": f"Error cámara virtual OBS: {exc}", "obs": self.get_state()}

    def save_replay(self) -> dict[str, Any]:
        err = self._ensure_connected()
        if err:
            return err
        with self._lock:
            try:
                self._client.save_replay_buffer()
                return {"ok": True, "detail": "Replay guardado en OBS", "obs": self.get_state()}
            except Exception as exc:
                self.last_error = str(exc)
                return {"ok": False, "error": f"Error replay OBS: {exc}", "obs": self.get_state()}
