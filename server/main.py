"""Servidor principal FastAPI + WebSockets para Stream Deck Local (Cyberpunk Edition)."""

from __future__ import annotations

import asyncio
import io
import json
import logging
import platform
import socket
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import (
    Depends,
    FastAPI,
    File,
    HTTPException,
    Query,
    Request,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel

from actions.keyboard_ctrl import KeyboardController
from actions.media_ctrl import MediaController
from actions.obs_ctrl import ObsController
from actions.soundboard_ctrl import SoundboardController
from actions.system_ctrl import SystemController
from config_store import AppConfig, ConfigStore, DeckPage, GridSettings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("streamdeck")

import shutil
import threading
import webbrowser
from paths import get_bundle_dir, get_data_dir, is_frozen

BUNDLE_DIR = get_bundle_dir()
DATA_DIR = get_data_dir()
WEB_DIR = BUNDLE_DIR / "web"
SOUNDS_DIR = DATA_DIR / "sounds"

# Si se ejecuta como .exe, copiar los sonidos demo empaquetados a la carpeta escribible
if is_frozen():
    _bundled_sounds = BUNDLE_DIR / "sounds"
    SOUNDS_DIR.mkdir(parents=True, exist_ok=True)
    if _bundled_sounds.exists():
        for _f in _bundled_sounds.iterdir():
            if _f.is_file() and not (SOUNDS_DIR / _f.name).exists():
                try:
                    shutil.copy2(_f, SOUNDS_DIR / _f.name)
                except Exception:
                    pass

store = ConfigStore()
keyboard_ctrl = KeyboardController()
media_ctrl = MediaController()
system_ctrl = SystemController()
soundboard_ctrl = SoundboardController(SOUNDS_DIR)
obs_ctrl = ObsController(
    host=store.config.obs.host,
    port=store.config.obs.port,
    password=store.config.obs.password,
)


def get_local_ip() -> str:
    """Obtiene la IP LAN principal de la PC sin enviar tráfico real."""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.connect(("8.8.8.8", 80))
        ip = sock.getsockname()[0]
        sock.close()
        return ip
    except Exception:
        try:
            return socket.gethostbyname(socket.gethostname())
        except Exception:
            return "127.0.0.1"


def get_pairing_payload() -> dict[str, Any]:
    return {
        "type": "streamdeck-local",
        "name": socket.gethostname() or "Mi PC",
        "host": get_local_ip(),
        "port": store.config.server.port,
        "token": store.config.server.token,
    }


def is_loopback(host: str | None) -> bool:
    if not host:
        return False
    return host in ("127.0.0.1", "::1", "localhost", "testclient")


def verify_token_value(client_host: str | None, supplied: str | None) -> bool:
    if is_loopback(client_host):
        return True
    if not store.config.server.require_token_remote:
        return True
    expected = store.config.server.token
    if not expected:
        return True
    return bool(supplied) and supplied.strip() == expected


async def require_auth(request: Request) -> None:
    client_host = request.client.host if request.client else None
    token = request.headers.get("X-Deck-Token") or request.query_params.get("token")
    if not verify_token_value(client_host, token):
        raise HTTPException(status_code=401, detail="Token de emparejamiento inválido o faltante")


async def require_local(request: Request) -> None:
    client_host = request.client.host if request.client else None
    token = request.headers.get("X-Deck-Token") or request.query_params.get("token")
    if not is_loopback(client_host) and not verify_token_value(client_host, token):
        raise HTTPException(status_code=403, detail="Solo disponible desde la PC local o con token válido")


def get_full_status() -> dict[str, Any]:
    return {
        "pc_name": socket.gethostname() or "Mi PC",
        "platform": sys.platform,
        "keyboard_simulated": keyboard_ctrl.simulated,
        "media": media_ctrl.get_state(),
        "discord": keyboard_ctrl.get_discord_state(),
        "system": system_ctrl.get_metrics(),
        "sounds": soundboard_ctrl.list_sounds(),
        "obs": obs_ctrl.get_state(),
        "clients": len(manager.connections),
    }


def execute_action(
    action: str,
    params: dict[str, Any] | None = None,
    phase: str | None = None,
) -> dict[str, Any]:
    p = params or {}
    act = action.strip().lower()
    try:
        # Teclado / Macros
        if act == "hotkey":
            keys = str(p.get("keys", ""))
            if phase == "down":
                return keyboard_ctrl.key_down(keys)
            if phase == "up":
                return keyboard_ctrl.key_up(keys)
            return keyboard_ctrl.hotkey(keys)
        if act == "key":
            return keyboard_ctrl.press_key(str(p.get("key", "")))
        if act == "text":
            return keyboard_ctrl.type_text(str(p.get("text", "")))
        if act == "macro":
            steps = p.get("steps", [])
            return keyboard_ctrl.run_macro(steps if isinstance(steps, list) else [])

        # Discord
        if act == "discord_mute":
            return keyboard_ctrl.discord_toggle_mute(str(p.get("keys", "ctrl+shift+m")))
        if act == "discord_deafen":
            return keyboard_ctrl.discord_toggle_deafen(str(p.get("keys", "ctrl+shift+d")))
        if act == "discord_ptt":
            return keyboard_ctrl.discord_ptt(
                str(p.get("keys", "ctrl+shift+p")),
                phase=phase or str(p.get("phase", "tap")),
                hold_ms=int(p.get("hold_ms", 1200)),
            )

        # Sistema Windows
        if act == "system_lock":
            return system_ctrl.lock_pc()
        if act == "system_sleep":
            return system_ctrl.sleep_pc()
        if act == "system_taskmgr":
            return system_ctrl.open_task_manager()
        if act in ("system_cpu", "system_ram", "system_monitor"):
            return system_ctrl.show_metrics_toast()

        # Soundboard
        if act == "sound_play":
            return soundboard_ctrl.play(str(p.get("file", "")), int(p.get("volume", 85)))
        if act == "sound_stop_all":
            return soundboard_ctrl.stop_all()

        # Multimedia y volumen
        if act == "media":
            return media_ctrl.send_media_key(str(p.get("command", "playpause")))
        if act == "volume_set":
            return media_ctrl.set_volume(int(p.get("level", 50)))
        if act == "volume_step":
            return media_ctrl.step_volume(int(p.get("delta", 5)))
        if act == "volume_mute":
            return media_ctrl.toggle_mute()

        # OBS Studio
        if act == "obs_scene":
            return obs_ctrl.set_scene(str(p.get("scene", "")))
        if act == "obs_toggle_stream":
            return obs_ctrl.toggle_stream()
        if act == "obs_toggle_record":
            return obs_ctrl.toggle_record()
        if act == "obs_pause_record":
            return obs_ctrl.pause_record()
        if act == "obs_toggle_mute":
            return obs_ctrl.toggle_input_mute(str(p.get("input", "Mic/Aux")))
        if act == "obs_toggle_virtualcam":
            return obs_ctrl.toggle_virtual_cam()
        if act == "obs_save_replay":
            return obs_ctrl.save_replay()

        return {"ok": False, "error": f"Acción desconocida: {action}"}
    except Exception as exc:
        logger.exception("Error ejecutando acción %s", action)
        return {"ok": False, "error": str(exc)}


class ConnectionManager:
    def __init__(self) -> None:
        self.connections: set[WebSocket] = set()

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self.connections.add(ws)

    def disconnect(self, ws: WebSocket) -> None:
        self.connections.discard(ws)

    async def broadcast(self, message: dict[str, Any]) -> None:
        if not self.connections:
            return
        dead: list[WebSocket] = []
        payload = json.dumps(message, ensure_ascii=False)
        for ws in list(self.connections):
            try:
                await ws.send_text(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)


manager = ConnectionManager()


async def status_poller() -> None:
    """Sincroniza periódicamente OBS, volumen, Discord y telemetría CPU/RAM hacia los clientes."""
    last_snapshot = ""
    while True:
        await asyncio.sleep(2.0)
        if not manager.connections:
            continue
        try:
            await asyncio.to_thread(obs_ctrl.refresh)
            status = get_full_status()
            snap = json.dumps(status, sort_keys=True, ensure_ascii=False)
            if snap != last_snapshot:
                last_snapshot = snap
                await manager.broadcast({"type": "status", "status": status})
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.debug("Error en status_poller: %s", exc)


def print_startup_banner() -> None:
    payload = get_pairing_payload()
    ip = payload["host"]
    port = payload["port"]
    token = payload["token"]
    print("\n" + "=" * 60)
    print("  STREAM DECK LOCAL // CYBERPUNK EDITION (WINDOWS)")
    print("=" * 60)
    print(f"  Panel PC (config + QR):  http://localhost:{port}")
    print(f"  Dirección LAN (móvil):   {ip}:{port}")
    print(f"  Código / Token:          {token}")
    print(f"  Carpeta Soundboard:      {SOUNDS_DIR}")
    print(f"  OBS Studio configurado:  {store.config.obs.host}:{store.config.obs.port}")
    print(f"  Modo teclado:            {'SIMULADO' if keyboard_ctrl.simulated else 'REAL'}")
    print("=" * 60)
    try:
        import qrcode  # type: ignore

        qr = qrcode.QRCode(border=1)
        qr.add_data(json.dumps(payload, separators=(",", ":")))
        qr.make(fit=True)
        print("  Escanea este QR desde la app móvil:\n")
        qr.print_ascii(invert=True)
    except Exception:
        print("  Abre http://localhost:%d en tu navegador para ver el código QR." % port)
    print()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if store.config.obs.auto_connect:
        asyncio.create_task(asyncio.to_thread(obs_ctrl.connect))
    poller = asyncio.create_task(status_poller())
    print_startup_banner()
    yield
    poller.cancel()
    obs_ctrl.disconnect()


app = FastAPI(title="Stream Deck Local — Cyberpunk Edition", version="2.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ExecuteRequest(BaseModel):
    button_id: str | None = None
    action: str | None = None
    params: dict[str, Any] = {}
    phase: str | None = None


class DeckUpdateRequest(BaseModel):
    grid: GridSettings
    pages: list[DeckPage]


class ObsUpdateRequest(BaseModel):
    host: str = "127.0.0.1"
    port: int = 4455
    password: str | None = None
    auto_connect: bool = True


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(WEB_DIR / "index.html")


@app.get("/api/health")
async def health() -> dict[str, Any]:
    return {
        "ok": True,
        "name": socket.gethostname() or "Mi PC",
        "os": platform.system(),
        "version": "2.0.0",
    }


@app.get("/api/pairing", dependencies=[Depends(require_local)])
async def pairing_info() -> dict[str, Any]:
    payload = get_pairing_payload()
    return {
        **payload,
        "qr_text": json.dumps(payload, separators=(",", ":")),
        "dashboard_url": f"http://localhost:{payload['port']}",
        "require_token_remote": store.config.server.require_token_remote,
    }


@app.post("/api/pairing/regenerate", dependencies=[Depends(require_local)])
async def pairing_regenerate() -> dict[str, Any]:
    new_token = store.regenerate_token()
    payload = get_pairing_payload()
    return {
        **payload,
        "token": new_token,
        "qr_text": json.dumps(payload, separators=(",", ":")),
    }


@app.get("/api/qr.png", dependencies=[Depends(require_local)])
async def pairing_qr_png() -> Response:
    try:
        import qrcode  # type: ignore

        payload = json.dumps(get_pairing_payload(), separators=(",", ":"))
        img = qrcode.make(payload)
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return Response(content=buf.getvalue(), media_type="image/png")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"No se pudo generar QR: {exc}") from exc


@app.get("/api/config", dependencies=[Depends(require_auth)])
async def get_config() -> dict[str, Any]:
    return store.public_dict()


@app.put("/api/config", dependencies=[Depends(require_auth)])
async def update_config(body: DeckUpdateRequest) -> dict[str, Any]:
    cfg = AppConfig(
        server=store.config.server,
        obs=store.config.obs,
        grid=body.grid,
        pages=body.pages,
    )
    store.save(cfg)
    public = store.public_dict()
    await manager.broadcast({"type": "config_updated", "config": public})
    return {"ok": True, "config": public}


@app.get("/api/status", dependencies=[Depends(require_auth)])
async def get_status() -> dict[str, Any]:
    await asyncio.to_thread(obs_ctrl.refresh)
    return get_full_status()


@app.get("/api/sounds", dependencies=[Depends(require_auth)])
async def list_sounds() -> dict[str, Any]:
    return {"sounds": soundboard_ctrl.list_sounds(), "dir": str(SOUNDS_DIR)}


@app.post("/api/sounds/upload", dependencies=[Depends(require_local)])
async def upload_sound(file: UploadFile = File(...)) -> dict[str, Any]:
    content = await file.read()
    res = await asyncio.to_thread(soundboard_ctrl.save_uploaded, file.filename or "", content)
    if not res.get("ok"):
        raise HTTPException(status_code=400, detail=res.get("error", "Error subiendo audio"))
    await manager.broadcast({"type": "status", "status": get_full_status()})
    return res


@app.delete("/api/sounds/{filename}", dependencies=[Depends(require_local)])
async def delete_sound(filename: str) -> dict[str, Any]:
    res = await asyncio.to_thread(soundboard_ctrl.delete_sound, filename)
    if not res.get("ok"):
        raise HTTPException(status_code=404, detail=res.get("error", "No encontrado"))
    await manager.broadcast({"type": "status", "status": get_full_status()})
    return res


@app.post("/api/execute", dependencies=[Depends(require_auth)])
async def api_execute(body: ExecuteRequest) -> dict[str, Any]:
    if body.button_id:
        btn = store.find_button(body.button_id)
        if not btn:
            raise HTTPException(status_code=404, detail="Botón no encontrado")
        result = await asyncio.to_thread(execute_action, btn.action, btn.params, body.phase)
    elif body.action:
        result = await asyncio.to_thread(execute_action, body.action, body.params, body.phase)
    else:
        raise HTTPException(status_code=400, detail="Debes indicar button_id o action")

    status = get_full_status()
    await manager.broadcast({"type": "status", "status": status})
    return {**result, "status": status}


@app.put("/api/obs", dependencies=[Depends(require_local)])
async def update_obs(body: ObsUpdateRequest) -> dict[str, Any]:
    store.config.obs.host = body.host.strip() or "127.0.0.1"
    store.config.obs.port = max(1, min(65535, int(body.port)))
    if body.password is not None and body.password != "":
        store.config.obs.password = body.password
    elif body.password == "":
        store.config.obs.password = ""
    store.config.obs.auto_connect = body.auto_connect
    store.save()
    obs_ctrl.configure(store.config.obs.host, store.config.obs.port, store.config.obs.password)
    res = await asyncio.to_thread(obs_ctrl.connect)
    status = get_full_status()
    await manager.broadcast({"type": "status", "status": status})
    return {**res, "config": store.public_dict(), "status": status}


@app.post("/api/obs/connect", dependencies=[Depends(require_auth)])
async def reconnect_obs() -> dict[str, Any]:
    res = await asyncio.to_thread(obs_ctrl.connect)
    status = get_full_status()
    await manager.broadcast({"type": "status", "status": status})
    return {**res, "status": status}


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket, token: str | None = Query(default=None)) -> None:
    client_host = ws.client.host if ws.client else None
    if not verify_token_value(client_host, token):
        await ws.close(code=4401, reason="Token inválido")
        return

    await manager.connect(ws)
    try:
        await ws.send_text(
            json.dumps(
                {
                    "type": "init",
                    "config": store.public_dict(),
                    "status": get_full_status(),
                },
                ensure_ascii=False,
            )
        )
        await manager.broadcast({"type": "status", "status": get_full_status()})

        while True:
            raw = await ws.receive_text()
            try:
                msg = json.loads(raw)
            except Exception:
                await ws.send_text(json.dumps({"type": "error", "error": "JSON inválido"}))
                continue

            mtype = str(msg.get("type", "")).lower()
            req_id = msg.get("request_id")

            if mtype == "ping":
                await ws.send_text(json.dumps({"type": "pong", "request_id": req_id}))
                continue

            if mtype == "refresh":
                await asyncio.to_thread(obs_ctrl.refresh)
                await ws.send_text(
                    json.dumps(
                        {
                            "type": "init",
                            "config": store.public_dict(),
                            "status": get_full_status(),
                        },
                        ensure_ascii=False,
                    )
                )
                continue

            if mtype in ("press", "press_down", "press_up"):
                button_id = str(msg.get("button_id", ""))
                btn = store.find_button(button_id)
                phase = "down" if mtype == "press_down" else "up" if mtype == "press_up" else None
                if not btn:
                    res = {"ok": False, "error": "Botón no encontrado"}
                else:
                    res = await asyncio.to_thread(execute_action, btn.action, btn.params, phase)
                status = get_full_status()
                await ws.send_text(
                    json.dumps(
                        {
                            "type": "action_result",
                            "request_id": req_id,
                            "button_id": button_id,
                            "result": res,
                        },
                        ensure_ascii=False,
                    )
                )
                await manager.broadcast({"type": "status", "status": status})
                continue

            if mtype == "action":
                action = str(msg.get("action", ""))
                params = msg.get("params") or {}
                phase = msg.get("phase")
                res = await asyncio.to_thread(execute_action, action, params, phase)
                status = get_full_status()
                await ws.send_text(
                    json.dumps(
                        {
                            "type": "action_result",
                            "request_id": req_id,
                            "action": action,
                            "result": res,
                        },
                        ensure_ascii=False,
                    )
                )
                await manager.broadcast({"type": "status", "status": status})
                continue

            if mtype == "set_volume":
                level = int(msg.get("level", 50))
                res = await asyncio.to_thread(media_ctrl.set_volume, level)
                status = get_full_status()
                await manager.broadcast({"type": "status", "status": status})
                await ws.send_text(
                    json.dumps(
                        {"type": "action_result", "request_id": req_id, "result": res},
                        ensure_ascii=False,
                    )
                )
                continue

            if mtype == "save_config":
                try:
                    raw_cfg = msg.get("config") or {}
                    grid = GridSettings.model_validate(raw_cfg.get("grid", store.config.grid.model_dump()))
                    pages = [DeckPage.model_validate(p) for p in raw_cfg.get("pages", [])]
                    cfg = AppConfig(
                        server=store.config.server,
                        obs=store.config.obs,
                        grid=grid,
                        pages=pages,
                    )
                    store.save(cfg)
                    public = store.public_dict()
                    await manager.broadcast({"type": "config_updated", "config": public})
                    await ws.send_text(
                        json.dumps(
                            {"type": "action_result", "request_id": req_id, "result": {"ok": True, "detail": "Deck guardado"}},
                            ensure_ascii=False,
                        )
                    )
                except Exception as exc:
                    await ws.send_text(
                        json.dumps(
                            {"type": "action_result", "request_id": req_id, "result": {"ok": False, "error": str(exc)}},
                            ensure_ascii=False,
                        )
                    )
                continue

    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(ws)
        await manager.broadcast({"type": "status", "status": get_full_status()})


if __name__ == "__main__":
    import uvicorn

    if is_frozen():
        url = f"http://localhost:{store.config.server.port}"
        threading.Timer(1.5, lambda: webbrowser.open(url)).start()

    try:
        uvicorn.run(
            app,
            host=store.config.server.host,
            port=store.config.server.port,
            reload=False,
            use_colors=not is_frozen(),
        )
    except Exception as exc:
        print(f"\n[ERROR] No se pudo iniciar CyberDeck Local: {exc}")
        if is_frozen():
            input("\nPresiona Enter para cerrar...")
        raise
