import AsyncStorage from '@react-native-async-storage/async-storage';
import { AppPreferences, ConnectionProfile, DeckConfig } from '../types';

const KEY_PROFILE = '@streamdeck/profile';
const KEY_PREFS = '@streamdeck/prefs';
const KEY_CACHED_CONFIG = '@streamdeck/cached_config';

export const DEFAULT_PREFS: AppPreferences = {
  hapticsEnabled: true,
  keepAwake: true,
  showVolumeBar: true,
};

export async function loadProfile(): Promise<ConnectionProfile | null> {
  try {
    const raw = await AsyncStorage.getItem(KEY_PROFILE);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    if (!parsed?.host || !parsed?.port) return null;
    return {
      name: String(parsed.name || 'Mi PC'),
      host: String(parsed.host),
      port: Number(parsed.port),
      token: String(parsed.token || ''),
    };
  } catch {
    return null;
  }
}

export async function saveProfile(profile: ConnectionProfile | null): Promise<void> {
  if (!profile) {
    await AsyncStorage.removeItem(KEY_PROFILE);
    return;
  }
  await AsyncStorage.setItem(KEY_PROFILE, JSON.stringify(profile));
}

export async function loadPreferences(): Promise<AppPreferences> {
  try {
    const raw = await AsyncStorage.getItem(KEY_PREFS);
    if (!raw) return DEFAULT_PREFS;
    return { ...DEFAULT_PREFS, ...JSON.parse(raw) };
  } catch {
    return DEFAULT_PREFS;
  }
}

export async function savePreferences(prefs: AppPreferences): Promise<void> {
  await AsyncStorage.setItem(KEY_PREFS, JSON.stringify(prefs));
}

export async function loadCachedConfig(): Promise<DeckConfig | null> {
  try {
    const raw = await AsyncStorage.getItem(KEY_CACHED_CONFIG);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export async function saveCachedConfig(cfg: DeckConfig): Promise<void> {
  try {
    await AsyncStorage.setItem(KEY_CACHED_CONFIG, JSON.stringify(cfg));
  } catch {
    // ignore cache write errors
  }
}
