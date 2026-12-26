import React from 'react';
import { Pressable, ScrollView, StyleSheet, Switch, Text, View } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { AppPreferences, ConnectionProfile, DeckConfig, LiveStatus } from '../types';

interface Props {
  profile: ConnectionProfile | null;
  config: DeckConfig | null;
  status: LiveStatus | null;
  prefs: AppPreferences;
  onUpdatePrefs: (next: AppPreferences) => void;
  onUpdateColumns: (cols: number) => void;
  onReconnect: () => void;
  onDisconnect: () => void;
  onClose: () => void;
}

export const SettingsScreen: React.FC<Props> = ({
  profile,
  config,
  status,
  prefs,
  onUpdatePrefs,
  onUpdateColumns,
  onReconnect,
  onDisconnect,
  onClose,
}) => {
  const cols = config?.grid?.columns || 4;
  const sys = status?.system;

  return (
    <View style={styles.root}>
      <View style={styles.header}>
        <Text style={styles.title}>AJUSTES // CYBERDECK</Text>
        <Pressable onPress={onClose} style={styles.closeBtn}>
          <Ionicons name="close" size={22} color="#00F0FF" />
        </Pressable>
      </View>

      <ScrollView contentContainerStyle={styles.content}>
        <View style={styles.card}>
          <Text style={styles.cardTitle}>ESTADO PC &amp; TELEMETRÍA</Text>
          <Text style={styles.kv}>
            Servidor: {profile ? `${profile.host}:${profile.port}` : 'No configurado'}
          </Text>
          {sys?.available ? (
            <Text style={styles.kv}>
              CPU: {Math.round(sys.cpu_percent)}% · RAM: {Math.round(sys.ram_percent)}% ({sys.ram_used_gb}/{sys.ram_total_gb} GB)
            </Text>
          ) : null}
          <Text style={styles.kv}>
            OBS Studio: {status?.obs?.connected ? `Conectado (${status.obs.current_scene})` : 'Desconectado'}
          </Text>
          <Text style={styles.kv}>
            Audios Soundboard: {status?.sounds?.length ?? 0} archivo(s)
          </Text>
          <View style={styles.rowBtns}>
            <Pressable style={styles.btnPrimary} onPress={onReconnect}>
              <Text style={styles.btnPrimaryText}>RECONECTAR</Text>
            </Pressable>
            <Pressable style={styles.btnDanger} onPress={onDisconnect}>
              <Text style={styles.btnDangerText}>DESVINCULAR</Text>
            </Pressable>
          </View>
        </View>

        <View style={styles.card}>
          <Text style={styles.cardTitle}>PREFERENCIAS</Text>
          <View style={styles.switchRow}>
            <Text style={styles.switchLabel}>Vibración háptica al pulsar</Text>
            <Switch
              value={prefs.hapticsEnabled}
              onValueChange={(v) => onUpdatePrefs({ ...prefs, hapticsEnabled: v })}
              trackColor={{ false: '#1F2B45', true: '#00F0FF' }}
            />
          </View>
          <View style={styles.switchRow}>
            <Text style={styles.switchLabel}>Mantener pantalla encendida</Text>
            <Switch
              value={prefs.keepAwake}
              onValueChange={(v) => onUpdatePrefs({ ...prefs, keepAwake: v })}
              trackColor={{ false: '#1F2B45', true: '#00F0FF' }}
            />
          </View>
          <View style={styles.switchRow}>
            <Text style={styles.switchLabel}>Mostrar barra de volumen</Text>
            <Switch
              value={prefs.showVolumeBar}
              onValueChange={(v) => onUpdatePrefs({ ...prefs, showVolumeBar: v })}
              trackColor={{ false: '#1F2B45', true: '#00F0FF' }}
            />
          </View>
        </View>

        <View style={styles.card}>
          <Text style={styles.cardTitle}>COLUMNAS (MODO HORIZONTAL)</Text>
          <View style={styles.colRow}>
            {[3, 4, 5, 6].map((n) => (
              <Pressable
                key={n}
                onPress={() => onUpdateColumns(n)}
                style={[styles.colChip, cols === n && styles.colChipActive]}
              >
                <Text style={[styles.colChipText, cols === n && styles.colChipTextActive]}>
                  {n}
                </Text>
              </Pressable>
            ))}
          </View>
        </View>
      </ScrollView>
    </View>
  );
};

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: '#06070D' },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 18,
    paddingVertical: 14,
    borderBottomWidth: 1,
    borderBottomColor: 'rgba(0,240,255,0.25)',
  },
  title: { color: '#00F0FF', fontSize: 16, fontWeight: '900', letterSpacing: 1.2 },
  closeBtn: {
    width: 36,
    height: 36,
    borderRadius: 10,
    backgroundColor: '#0D1220',
    borderWidth: 1,
    borderColor: '#1F2B45',
    alignItems: 'center',
    justifyContent: 'center',
  },
  content: { padding: 16, gap: 14 },
  card: {
    backgroundColor: '#0B0E18',
    borderWidth: 1,
    borderColor: '#1F2B45',
    borderRadius: 16,
    padding: 16,
  },
  cardTitle: { color: '#FF2BD6', fontSize: 11, fontWeight: '800', letterSpacing: 1, marginBottom: 10 },
  kv: { color: '#EAF6FF', fontSize: 13.5, marginBottom: 6 },
  rowBtns: { flexDirection: 'row', gap: 10, marginTop: 10 },
  btnPrimary: {
    flex: 1,
    backgroundColor: 'rgba(0,240,255,0.16)',
    borderWidth: 1,
    borderColor: '#00F0FF',
    paddingVertical: 11,
    borderRadius: 10,
    alignItems: 'center',
  },
  btnPrimaryText: { color: '#00F0FF', fontWeight: '800', fontSize: 12, letterSpacing: 0.6 },
  btnDanger: {
    flex: 1,
    backgroundColor: 'rgba(255,43,106,0.16)',
    borderWidth: 1,
    borderColor: '#FF2B6A',
    paddingVertical: 11,
    borderRadius: 10,
    alignItems: 'center',
  },
  btnDangerText: { color: '#FF9AB8', fontWeight: '800', fontSize: 12, letterSpacing: 0.6 },
  switchRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingVertical: 8,
  },
  switchLabel: { color: '#EAF6FF', fontSize: 14, flex: 1, paddingRight: 10 },
  colRow: { flexDirection: 'row', gap: 10 },
  colChip: {
    flex: 1,
    paddingVertical: 10,
    borderRadius: 10,
    backgroundColor: '#111626',
    borderWidth: 1,
    borderColor: '#1F2B45',
    alignItems: 'center',
  },
  colChipActive: { backgroundColor: 'rgba(0,240,255,0.18)', borderColor: '#00F0FF' },
  colChipText: { color: '#7A8FB3', fontWeight: '800' },
  colChipTextActive: { color: '#00F0FF' },
});
