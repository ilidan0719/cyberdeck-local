import { ActionResult, ConnectionProfile, DeckConfig, LiveStatus } from '../types';

export type WsCallbacks = {
  onConnectionChange: (state: 'connecting' | 'connected' | 'disconnected' | 'auth_error') => void;
  onInit: (config: DeckConfig, status: LiveStatus) => void;
  onConfigUpdated: (config: DeckConfig) => void;
  onStatus: (status: LiveStatus) => void;
  onActionResult: (buttonId: string | undefined, result: ActionResult) => void;
};

export class DeckWsClient {
  private ws: WebSocket | null = null;
  private profile: ConnectionProfile | null = null;
  private callbacks: WsCallbacks;
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null;
  private pingTimer: ReturnType<typeof setInterval> | null = null;
  private manualClose = false;
  private attempt = 0;

  constructor(callbacks: WsCallbacks) {
    this.callbacks = callbacks;
  }

  connect(profile: ConnectionProfile): void {
    this.manualClose = false;
    this.profile = profile;
    this.cleanupTimers();
    this.closeSocketOnly();
    this.openSocket();
  }

  disconnect(): void {
    this.manualClose = true;
    this.profile = null;
    this.cleanupTimers();
    this.closeSocketOnly();
    this.callbacks.onConnectionChange('disconnected');
  }

  private closeSocketOnly(): void {
    if (this.ws) {
      try {
        this.ws.onopen = null;
        this.ws.onclose = null;
        this.ws.onerror = null;
        this.ws.onmessage = null;
        this.ws.close();
      } catch {
        // ignore
      }
      this.ws = null;
    }
  }

  private cleanupTimers(): void {
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
    if (this.pingTimer) {
      clearInterval(this.pingTimer);
      this.pingTimer = null;
    }
  }

  private openSocket(): void {
    if (!this.profile) return;
    const { host, port, token } = this.profile;
    const cleanHost = host.replace(/^https?:\/\//i, '').replace(/^wss?:\/\//i, '').replace(/\/+$/, '');
    const query = token ? `?token=${encodeURIComponent(token)}` : '';
    const url = `ws://${cleanHost}:${port}/ws${query}`;

    this.callbacks.onConnectionChange('connecting');
    const ws = new WebSocket(url);
    this.ws = ws;

    ws.onopen = () => {
      this.attempt = 0;
      this.callbacks.onConnectionChange('connected');
      this.pingTimer = setInterval(() => {
        this.send({ type: 'ping' });
      }, 15000);
    };

    ws.onmessage = (ev) => {
      try {
        const msg = JSON.parse(String(ev.data));
        if (msg.type === 'init') {
          this.callbacks.onInit(msg.config, msg.status);
        } else if (msg.type === 'config_updated') {
          this.callbacks.onConfigUpdated(msg.config);
        } else if (msg.type === 'status') {
          this.callbacks.onStatus(msg.status);
        } else if (msg.type === 'action_result') {
          this.callbacks.onActionResult(msg.button_id, msg.result || { ok: false, error: 'Sin respuesta' });
        }
      } catch {
        // ignore malformed packets
      }
    };

    ws.onclose = (ev) => {
      this.cleanupTimers();
      this.ws = null;
      if (this.manualClose) return;
      if (ev.code === 4401) {
        this.callbacks.onConnectionChange('auth_error');
        return;
      }
      this.callbacks.onConnectionChange('disconnected');
      this.scheduleReconnect();
    };

    ws.onerror = () => {
      // onclose handles retry
    };
  }

  private scheduleReconnect(): void {
    if (this.manualClose || !this.profile) return;
    const delay = Math.min(8000, 800 * Math.pow(1.5, this.attempt));
    this.attempt += 1;
    this.reconnectTimer = setTimeout(() => this.openSocket(), delay);
  }

  private send(payload: Record<string, any>): boolean {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) return false;
    this.ws.send(JSON.stringify(payload));
    return true;
  }

  pressButton(buttonId: string): boolean {
    return this.send({
      type: 'press',
      button_id: buttonId,
      request_id: `${Date.now()}`,
    });
  }

  pressDown(buttonId: string): boolean {
    return this.send({
      type: 'press_down',
      button_id: buttonId,
      request_id: `${Date.now()}`,
    });
  }

  pressUp(buttonId: string): boolean {
    return this.send({
      type: 'press_up',
      button_id: buttonId,
      request_id: `${Date.now()}`,
    });
  }

  triggerAction(action: string, params: Record<string, any> = {}): boolean {
    return this.send({
      type: 'action',
      action,
      params,
      request_id: `${Date.now()}`,
    });
  }

  setVolume(level: number): boolean {
    return this.send({
      type: 'set_volume',
      level: Math.max(0, Math.min(100, Math.round(level))),
    });
  }

  saveConfig(config: DeckConfig): boolean {
    return this.send({
      type: 'save_config',
      config: { grid: config.grid, pages: config.pages },
      request_id: `${Date.now()}`,
    });
  }

  refresh(): boolean {
    return this.send({ type: 'refresh' });
  }
}
