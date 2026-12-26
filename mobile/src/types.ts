export type ActionType =
  | 'hotkey'
  | 'key'
  | 'text'
  | 'macro'
  | 'discord_mute'
  | 'discord_deafen'
  | 'discord_ptt'
  | 'system_lock'
  | 'system_sleep'
  | 'system_taskmgr'
  | 'system_cpu'
  | 'system_ram'
  | 'sound_play'
  | 'sound_stop_all'
  | 'media'
  | 'volume_set'
  | 'volume_step'
  | 'volume_mute'
  | 'obs_scene'
  | 'obs_toggle_stream'
  | 'obs_toggle_record'
  | 'obs_pause_record'
  | 'obs_toggle_mute'
  | 'obs_toggle_virtualcam'
  | 'obs_save_replay';

export interface DeckButton {
  id: string;
  label: string;
  icon: string;
  color: string;
  action: ActionType | string;
  params: Record<string, any>;
}

export interface DeckPage {
  id: string;
  name: string;
  icon: string;
  buttons: DeckButton[];
}

export interface GridSettings {
  columns: number;
  rows: number;
}

export interface DeckConfig {
  grid: GridSettings;
  pages: DeckPage[];
  obs?: {
    host: string;
    port: number;
    has_password?: boolean;
    auto_connect?: boolean;
  };
}

export interface ObsStatus {
  connected: boolean;
  host: string;
  port: number;
  current_scene: string;
  scenes: string[];
  streaming: boolean;
  recording: boolean;
  record_paused: boolean;
  virtual_cam: boolean;
  muted_inputs: Record<string, boolean>;
  error?: string;
}

export interface DiscordStatus {
  muted: boolean;
  deafened: boolean;
  ptt_active: boolean;
}

export interface SystemMetrics {
  cpu_percent: number;
  ram_percent: number;
  ram_used_gb: number;
  ram_total_gb: number;
  disk_percent: number;
  uptime_minutes: number;
  battery_percent: number | null;
  battery_plugged: boolean | null;
  available: boolean;
}

export interface SoundItem {
  file: string;
  name: string;
  size_kb: number;
}

export interface MediaStatus {
  volume: number;
  muted: boolean;
  simulated?: boolean;
}

export interface LiveStatus {
  pc_name: string;
  platform: string;
  keyboard_simulated: boolean;
  media: MediaStatus;
  discord?: DiscordStatus;
  system?: SystemMetrics;
  sounds?: SoundItem[];
  obs: ObsStatus;
  clients: number;
}

export interface ConnectionProfile {
  name: string;
  host: string;
  port: number;
  token: string;
}

export interface AppPreferences {
  hapticsEnabled: boolean;
  keepAwake: boolean;
  showVolumeBar: boolean;
}

export interface ActionResult {
  ok: boolean;
  detail?: string;
  error?: string;
  simulated?: boolean;
}
