"""Controlador de acciones de sistema Windows y telemetría CPU/RAM en vivo."""

from __future__ import annotations

import logging
import subprocess
import sys
import time
from typing import Any

logger = logging.getLogger(__name__)


class SystemController:
    def __init__(self) -> None:
        self.is_windows = sys.platform == "win32"
        self._psutil: Any = None
        self._init_psutil()

    def _init_psutil(self) -> None:
        try:
            import psutil  # type: ignore

            # Calienta el contador de CPU
            psutil.cpu_percent(interval=None)
            self._psutil = psutil
            logger.info("SystemController monitorizando CPU/RAM con psutil")
        except Exception as exc:
            logger.warning("psutil no disponible, telemetría en modo básico: %s", exc)
            self._psutil = None

    def get_metrics(self) -> dict[str, Any]:
        if self._psutil is None:
            return {
                "cpu_percent": 0.0,
                "ram_percent": 0.0,
                "ram_used_gb": 0.0,
                "ram_total_gb": 0.0,
                "disk_percent": 0.0,
                "uptime_minutes": 0,
                "battery_percent": None,
                "battery_plugged": None,
                "available": False,
            }

        try:
            cpu = round(float(self._psutil.cpu_percent(interval=None)), 1)
            mem = self._psutil.virtual_memory()
            ram_pct = round(float(mem.percent), 1)
            ram_used = round(float(mem.used) / (1024**3), 1)
            ram_total = round(float(mem.total) / (1024**3), 1)
            disk_root = "C:\\" if self.is_windows else "/"
            try:
                disk_pct = round(float(self._psutil.disk_usage(disk_root).percent), 1)
            except Exception:
                disk_pct = 0.0
            uptime_min = max(0, int((time.time() - float(self._psutil.boot_time())) / 60))

            bat_pct = None
            bat_plugged = None
            try:
                bat = self._psutil.sensors_battery()
                if bat is not None:
                    bat_pct = round(float(bat.percent))
                    bat_plugged = bool(bat.power_plugged)
            except Exception:
                pass

            return {
                "cpu_percent": cpu,
                "ram_percent": ram_pct,
                "ram_used_gb": ram_used,
                "ram_total_gb": ram_total,
                "disk_percent": disk_pct,
                "uptime_minutes": uptime_min,
                "battery_percent": bat_pct,
                "battery_plugged": bat_plugged,
                "available": True,
            }
        except Exception as exc:
            logger.warning("Error leyendo métricas del sistema: %s", exc)
            return {
                "cpu_percent": 0.0,
                "ram_percent": 0.0,
                "ram_used_gb": 0.0,
                "ram_total_gb": 0.0,
                "disk_percent": 0.0,
                "uptime_minutes": 0,
                "battery_percent": None,
                "battery_plugged": None,
                "available": False,
            }

    def lock_pc(self) -> dict[str, Any]:
        if self.is_windows:
            try:
                import ctypes

                ok = ctypes.windll.user32.LockWorkStation()
                if ok:
                    return {"ok": True, "detail": "PC bloqueada"}
                return {"ok": False, "error": "Windows rechazó el bloqueo"}
            except Exception as exc:
                return {"ok": False, "error": f"Error bloqueando PC: {exc}"}
        logger.info("[SIM] lock_pc")
        return {"ok": True, "simulated": True, "detail": "Bloqueo de PC simulado (solo Windows)"}

    def sleep_pc(self) -> dict[str, Any]:
        if self.is_windows:
            try:
                import ctypes

                # SetSuspendState(hibernate=0, force=0, wakeup_events_disabled=0)
                ok = ctypes.windll.powrprof.SetSuspendState(0, 0, 0)
                if ok:
                    return {"ok": True, "detail": "Suspendiendo PC..."}
                subprocess.Popen(
                    ["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"],
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                return {"ok": True, "detail": "Suspendiendo PC..."}
            except Exception as exc:
                return {"ok": False, "error": f"Error suspendiendo PC: {exc}"}
        logger.info("[SIM] sleep_pc")
        return {"ok": True, "simulated": True, "detail": "Suspensión simulada (solo Windows)"}

    def open_task_manager(self) -> dict[str, Any]:
        if self.is_windows:
            try:
                subprocess.Popen(["taskmgr.exe"])
                return {"ok": True, "detail": "Administrador de tareas abierto"}
            except Exception as exc:
                return {"ok": False, "error": f"No se pudo abrir Taskmgr: {exc}"}
        logger.info("[SIM] open_task_manager")
        return {"ok": True, "simulated": True, "detail": "Admin. de tareas simulado (solo Windows)"}

    def show_metrics_toast(self) -> dict[str, Any]:
        m = self.get_metrics()
        if not m["available"]:
            return {"ok": False, "error": "Instala psutil para leer CPU y RAM."}
        detail = f"CPU {m['cpu_percent']}% · RAM {m['ram_percent']}% ({m['ram_used_gb']}/{m['ram_total_gb']} GB)"
        return {"ok": True, "detail": detail, "system": m}
