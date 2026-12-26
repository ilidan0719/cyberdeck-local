import React, { useEffect, useRef, useState } from 'react';
import { StyleSheet, View } from 'react-native';
import { StatusBar } from 'expo-status-bar';
import * as Haptics from 'expo-haptics';
import { activateKeepAwakeAsync, deactivateKeepAwake } from 'expo-keep-awake';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';
import {
  AppPreferences,
  ConnectionProfile,
  DeckButton,
  DeckConfig,
  LiveStatus,
} from './src/types';
import {
  DEFAULT_PREFS,
  loadCachedConfig,
  loadPreferences,
  loadProfile,
  saveCachedConfig,
  savePreferences,
  saveProfile,
} from './src/services/storage';
import { DeckWsClient } from './src/services/wsClient';
import { DeckScreen } from './src/screens/DeckScreen';
import { ConnectScreen } from './src/screens/ConnectScreen';
import { SettingsScreen } from './src/screens/SettingsScreen';

type ScreenName = 'deck' | 'connect' | 'settings';

export default function App() {
  const [ready, setReady] = useState(false);
  const [screen, setScreen] = useState<ScreenName>('connect');
  const [profile, setProfile] = useState<ConnectionProfile | null>(null);
  const [config, setConfig] = useState<DeckConfig | null>(null);
  const [status, setStatus] = useState<LiveStatus | null>(null);
  const [prefs, setPrefs] = useState<AppPreferences>(DEFAULT_PREFS);
  const [connectionState, setConnectionState] = useState<
    'connecting' | 'connected' | 'disconnected' | 'auth_error'
  >('disconnected');
  const [toast, setToast] = useState<{ text: string; ok: boolean } | null>(null);

  const toastTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const clientRef = useRef<DeckWsClient | null>(null);

  const showToast = (text: string, ok = true) => {
    setToast({ text, ok });
    if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
    toastTimerRef.current = setTimeout(() => setToast(null), 2200);
  };

  useEffect(() => {
    const client = new DeckWsClient({
      onConnectionChange: (nextState) => {
        setConnectionState(nextState);
        if (nextState === 'auth_error') {
          showToast('Código PIN inválido. Vuelve a escanear el QR.', false);
          setScreen('connect');
        }
      },
      onInit: (cfg, st) => {
        setConfig(cfg);
        setStatus(st);
        saveCachedConfig(cfg);
      },
      onConfigUpdated: (cfg) => {
        setConfig(cfg);
        saveCachedConfig(cfg);
      },
      onStatus: (st) => {
        setStatus(st);
      },
      onActionResult: (_btnId, result) => {
        if (result.ok) {
          if (result.detail) showToast(result.detail, true);
        } else {
          showToast(result.error || 'No se pudo ejecutar la acción', false);
        }
      },
    });
    clientRef.current = client;

    (async () => {
      const [savedProfile, savedPrefs, cachedCfg] = await Promise.all([
        loadProfile(),
        loadPreferences(),
        loadCachedConfig(),
      ]);
      setPrefs(savedPrefs);
      if (cachedCfg) setConfig(cachedCfg);
      if (savedProfile) {
        setProfile(savedProfile);
        setScreen('deck');
        client.connect(savedProfile);
      } else {
        setScreen('connect');
      }
      setReady(true);
    })();

    return () => {
      if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
      client.disconnect();
    };
  }, []);

  useEffect(() => {
    if (prefs.keepAwake) {
      activateKeepAwakeAsync('stream-deck').catch(() => {});
    } else {
      deactivateKeepAwake('stream-deck');
    }
  }, [prefs.keepAwake]);

  const handleConnect = async (next: ConnectionProfile) => {
    setProfile(next);
    await saveProfile(next);
    setScreen('deck');
    clientRef.current?.connect(next);
  };

  const handleDisconnect = async () => {
    clientRef.current?.disconnect();
    setProfile(null);
    setStatus(null);
    await saveProfile(null);
    setScreen('connect');
  };

  const handlePressButton = (btn: DeckButton) => {
    if (prefs.hapticsEnabled) {
      Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium).catch(() => {});
    }
    const sent = clientRef.current?.pressButton(btn.id);
    if (!sent) {
      showToast('Sin conexión con la PC', false);
    }
  };

  const handlePressDownButton = (btn: DeckButton) => {
    if (prefs.hapticsEnabled) {
      Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Heavy).catch(() => {});
    }
    const sent = clientRef.current?.pressDown(btn.id);
    if (!sent) {
      showToast('Sin conexión con la PC', false);
    }
  };

  const handlePressUpButton = (btn: DeckButton) => {
    clientRef.current?.pressUp(btn.id);
  };

  const handleChangeVolume = (level: number) => {
    clientRef.current?.setVolume(level);
  };

  const handleToggleMute = () => {
    if (prefs.hapticsEnabled) {
      Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light).catch(() => {});
    }
    clientRef.current?.triggerAction('volume_mute');
  };

  const handleSaveConfig = (next: DeckConfig) => {
    setConfig(next);
    saveCachedConfig(next);
    const sent = clientRef.current?.saveConfig(next);
    if (!sent) {
      showToast('Guardado local; se sincronizará al conectar.', false);
    }
  };

  const handleUpdatePrefs = async (next: AppPreferences) => {
    setPrefs(next);
    await savePreferences(next);
  };

  if (!ready) {
    return (
      <SafeAreaProvider>
        <View style={styles.container} />
      </SafeAreaProvider>
    );
  }

  return (
    <SafeAreaProvider>
      <SafeAreaView style={styles.container} edges={['top', 'bottom', 'left', 'right']}>
        <StatusBar style="light" />
        {screen === 'connect' ? (
          <ConnectScreen
            initialProfile={profile}
            canClose={Boolean(profile)}
            onConnect={handleConnect}
            onClose={() => setScreen('deck')}
          />
        ) : screen === 'settings' ? (
          <SettingsScreen
            profile={profile}
            config={config}
            status={status}
            prefs={prefs}
            onUpdatePrefs={handleUpdatePrefs}
            onUpdateColumns={(cols) => {
              if (!config) return;
              handleSaveConfig({ ...config, grid: { ...config.grid, columns: cols } });
            }}
            onReconnect={() => {
              if (profile) clientRef.current?.connect(profile);
              setScreen('deck');
            }}
            onDisconnect={handleDisconnect}
            onClose={() => setScreen('deck')}
          />
        ) : (
          <DeckScreen
            config={config}
            status={status}
            connectionState={connectionState}
            prefs={prefs}
            toast={toast}
            onPressButton={handlePressButton}
            onPressDownButton={handlePressDownButton}
            onPressUpButton={handlePressUpButton}
            onChangeVolume={handleChangeVolume}
            onToggleMute={handleToggleMute}
            onSaveConfig={handleSaveConfig}
            onOpenConnect={() => setScreen('connect')}
            onOpenSettings={() => setScreen('settings')}
          />
        )}
      </SafeAreaView>
    </SafeAreaProvider>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#06070D',
  },
});
