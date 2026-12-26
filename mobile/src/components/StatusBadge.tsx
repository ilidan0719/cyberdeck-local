import React from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { ObsStatus, SystemMetrics } from '../types';

interface Props {
  connectionState: 'connecting' | 'connected' | 'disconnected' | 'auth_error';
  obs?: ObsStatus;
  system?: SystemMetrics;
}

export const StatusBadge: React.FC<Props> = ({ connectionState, obs, system }) => {
  const connColor =
    connectionState === 'connected'
      ? '#39FF14'
      : connectionState === 'connecting'
        ? '#FFB800'
        : '#FF2B6A';

  const connLabel =
    connectionState === 'connected'
      ? 'ONLINE'
      : connectionState === 'connecting'
        ? 'SYNC...'
        : connectionState === 'auth_error'
          ? 'PIN ERR'
          : 'OFFLINE';

  return (
    <View style={styles.row}>
      <View style={[styles.pill, { borderColor: connColor }]}>
        <View style={[styles.dot, { backgroundColor: connColor }]} />
        <Text style={[styles.text, { color: connColor }]}>{connLabel}</Text>
      </View>

      {system?.available ? (
        <View style={[styles.pill, styles.cyanPill]}>
          <Text style={styles.cyanText}>
            CPU {Math.round(system.cpu_percent)}% · RAM {Math.round(system.ram_percent)}%
          </Text>
        </View>
      ) : null}

      {obs?.connected ? (
        <View style={[styles.pill, styles.violetPill]}>
          <View style={[styles.dot, { backgroundColor: '#A855F7' }]} />
          <Text style={styles.violetText} numberOfLines={1}>
            OBS: {obs.current_scene || 'OK'}
          </Text>
        </View>
      ) : null}

      {obs?.recording ? (
        <View style={[styles.pill, styles.alertPill]}>
          <View style={[styles.dot, { backgroundColor: '#FF2B6A' }]} />
          <Text style={styles.alertText}>REC</Text>
        </View>
      ) : null}

      {obs?.streaming ? (
        <View style={[styles.pill, styles.alertPill]}>
          <View style={[styles.dot, { backgroundColor: '#FF2B6A' }]} />
          <Text style={styles.alertText}>LIVE</Text>
        </View>
      ) : null}
    </View>
  );
};

const styles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 6,
    alignItems: 'center',
  },
  pill: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 5,
    backgroundColor: '#0D1220',
    borderWidth: 1,
    borderColor: '#1F2B45',
    borderRadius: 999,
    paddingHorizontal: 9,
    paddingVertical: 4,
    maxWidth: 185,
  },
  dot: { width: 6.5, height: 6.5, borderRadius: 4 },
  text: { fontSize: 10.5, fontWeight: '800', letterSpacing: 0.4 },
  cyanPill: { borderColor: 'rgba(0,240,255,0.45)' },
  cyanText: { color: '#00F0FF', fontSize: 10.5, fontWeight: '800', fontVariant: ['tabular-nums'] },
  violetPill: { borderColor: 'rgba(168,85,247,0.55)' },
  violetText: { color: '#D8B4FE', fontSize: 10.5, fontWeight: '700' },
  alertPill: { backgroundColor: 'rgba(255,43,106,0.2)', borderColor: '#FF2B6A' },
  alertText: { color: '#FF9AB8', fontSize: 10.5, fontWeight: '900' },
});
