"""Aplicación de escritorio nativa CyberDeck Local (sin navegador externo)."""

from __future__ import annotations

import logging
import os
import sys
import threading
import time
import urllib.request
from pathlib import Path
from typing import Any

from paths import get_bundle_dir, get_data_dir, is_frozen


def _configure_windowed_stdio() -> Path:
    """En modo --noconsole de PyInstaller, sys.stdout/stderr son None y uvicorn falla si no se redirigen."""
    data_dir = get_data_dir()
    log_path = data_dir / "cyberdeck.log"
    if sys.stdout is None or sys.stderr is None:
        log_file = open(log_path, "a", encoding="utf-8", buffering=1)
        if sys.stdout is None:
            sys.stdout = log_file
        if sys.stderr is None:
            sys.stderr = log_file
    return log_path


LOG_PATH = _configure_windowed_stdio()

# Importar después de asegurar stdout/stderr válidos
import uvicorn  # noqa: E402
import main as server_main  # noqa: E402

logger = logging.getLogger("cyberdeck.desktop")


def _wait_for_server(url: str, timeout: float = 15.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1.0) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(0.15)
    return False


class EmbeddedServer:
    def __init__(self, host: str, port: int) -> None:
        self.host = host
        self.port = port
        self._server: uvicorn.Server | None = None
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        config = uvicorn.Config(
            server_main.app,
            host=self.host,
            port=self.port,
            log_level="info",
            use_colors=False,
            access_log=False,
        )
        self._server = uvicorn.Server(config)
        # Evita que uvicorn intente instalar manejadores de señales fuera del hilo principal
        self._server.install_signal_handlers = lambda: None  # type: ignore[method-assign]
        self._thread = threading.Thread(target=self._server.run, name="cyberdeck-uvicorn", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        if self._server is not None:
            self._server.should_exit = True
        if self._thread is not None:
            self._thread.join(timeout=3.0)


def _create_tray_icon(window_ref: dict[str, Any], on_quit: Any) -> Any:
    """Crea un ícono opcional en la bandeja del sistema de Windows."""
    try:
        import pystray  # type: ignore
        from PIL import Image, ImageDraw  # type: ignore

        bundle_ico = get_bundle_dir() / "cyberdeck.ico"
        if bundle_ico.exists():
            image = Image.open(bundle_ico).convert("RGBA")
        else:
            image = Image.new("RGBA", (64, 64), (6, 7, 13, 255))
            d = ImageDraw.Draw(image)
            d.rounded_rectangle([4, 4, 60, 60], radius=14, outline=(0, 240, 255, 255), width=4)
            d.rectangle([16, 16, 28, 28], fill=(0, 240, 255, 255))
            d.rectangle([36, 16, 48, 28], fill=(255, 43, 214, 255))
            d.rectangle([16, 36, 28, 48], fill=(168, 85, 247, 255))
            d.rectangle([36, 36, 48, 48], fill=(57, 255, 20, 255))

        def _show(_icon: Any, _item: Any) -> None:
            win = window_ref.get("window")
            if win is not None:
                try:
                    win.restore()
                    win.show()
                except Exception:
                    pass

        def _exit(_icon: Any, _item: Any) -> None:
            on_quit()

        menu = pystray.Menu(
            pystray.MenuItem("Abrir CyberDeck", _show, default=True),
            pystray.MenuItem("Salir", _exit),
        )
        icon = pystray.Icon("CyberDeckLocal", image, "CyberDeck Local", menu)
        icon.run_detached()
        return icon
    except Exception as exc:
        logger.debug("Bandeja del sistema no iniciada: %s", exc)
        return None


def main() -> None:
    port = server_main.store.config.server.port
    host = server_main.store.config.server.host
    local_url = f"http://127.0.0.1:{port}"
    health_url = f"{local_url}/api/health"

    embedded = EmbeddedServer(host=host, port=port)
    embedded.start()
    _wait_for_server(health_url, timeout=15.0)

    try:
        import webview  # type: ignore
    except Exception as exc:
        logger.warning("pywebview no disponible (%s), abriendo navegador como respaldo", exc)
        import webbrowser

        webbrowser.open(local_url)
        try:
            while True:
                time.sleep(1.0)
        except KeyboardInterrupt:
            embedded.stop()
        return

    window_ref: dict[str, Any] = {}
    tray_ref: dict[str, Any] = {}
    quitting = {"flag": False}

    def shutdown_app() -> None:
        if quitting["flag"]:
            return
        quitting["flag"] = True
        tray = tray_ref.get("icon")
        if tray is not None:
            try:
                tray.stop()
            except Exception:
                pass
        win = window_ref.get("window")
        if win is not None:
            try:
                win.destroy()
            except Exception:
                pass
        embedded.stop()

    window = webview.create_window(
        title="CyberDeck Local",
        url=local_url,
        width=1280,
        height=820,
        min_size=(960, 620),
        background_color="#06070D",
        resizable=True,
        text_select=True,
    )
    window_ref["window"] = window

    def on_closed() -> None:
        if not quitting["flag"]:
            quitting["flag"] = True
            tray = tray_ref.get("icon")
            if tray is not None:
                try:
                    tray.stop()
                except Exception:
                    pass
            embedded.stop()

    window.events.closed += on_closed
    tray_ref["icon"] = _create_tray_icon(window_ref, shutdown_app)

    storage_dir = str(get_data_dir() / "webview")
    os.makedirs(storage_dir, exist_ok=True)
    # En Windows usa Edge WebView2 nativo (integrado en Windows 10/11)
    gui_backend = "edgechromium" if sys.platform == "win32" else None
    try:
        webview.start(
            gui=gui_backend,
            storage_path=storage_dir,
            private_mode=False,
        )
    except Exception as exc:
        logger.exception("Fallo abriendo ventana nativa: %s", exc)
        if is_frozen():
            import webbrowser

            webbrowser.open(local_url)
            try:
                while not quitting["flag"]:
                    time.sleep(1.0)
            except KeyboardInterrupt:
                pass
    finally:
        shutdown_app()


if __name__ == "__main__":
    main()
