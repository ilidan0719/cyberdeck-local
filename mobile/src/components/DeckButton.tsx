import React, { useRef } from 'react';
import { Animated, Pressable, StyleSheet, Text, View } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import {
  DeckButton as DeckButtonType,
  DiscordStatus,
  ObsStatus,
  SystemMetrics,
} from '../types';

interface Props {
  button: DeckButtonType;
  size: number;
  obs?: ObsStatus;
  discord?: DiscordStatus;
  system?: SystemMetrics;
  onPress: () => void;
  onPressDown?: () => void;
  onPressUp?: () => void;
  onLongPress: () => void;
}

function getButtonSubtitle(
  btn: DeckButtonType,
  obs?: ObsStatus,
  discord?: DiscordStatus,
  system?: SystemMetrics
): string {
  const p = btn.params || {};
  switch (btn.action) {
    case 'discord_mute':
      return discord?.muted ? 'MUTED' : String(p.keys || 'MUTE').toUpperCase();
    case 'discord_deafen':
      return discord?.deafened ? 'DEAFEN' : String(p.keys || 'DEAF').toUpperCase();
    case 'discord_ptt':
      return discord?.ptt_active ? 'HABLANDO' : 'MANTENER';
    case 'system_cpu':
      return 'LIVE CPU';
    case 'system_ram':
      return system?.available
        ? `${system.ram_used_gb}/${system.ram_total_gb} GB`
        : 'LIVE RAM';
    case 'system_lock':
      return 'LOCK PC';
    case 'system_sleep':
      return 'SLEEP PC';
    case 'system_taskmgr':
      return 'TASKMGR';
    case 'sound_play':
      return String(p.file || 'AUDIO').replace(/\.(mp3|wav|ogg)$/i, '').toUpperCase();
    case 'sound_stop_all':
      return 'STOP FX';
    case 'hotkey':
      return String(p.keys || '').toUpperCase();
    case 'macro':
      return `MACRO (${Array.isArray(p.steps) ? p.steps.length : 0})`;
    case 'text':
      return 'TEXTO';
    case 'media':
      return String(p.command || '').toUpperCase();
    case 'volume_set':
      return `${p.level ?? 50}%`;
    case 'volume_step':
      return `${Number(p.delta ?? 0) >= 0 ? '+' : ''}${p.delta ?? 0}%`;
    case 'volume_mute':
      return 'MUTE PC';
    case 'obs_scene':
      return obs?.current_scene === p.scene ? 'ACTIVA' : 'ESCENA';
    case 'obs_toggle_stream':
      return obs?.streaming ? 'EN VIVO' : 'STREAM';
    case 'obs_toggle_record':
      return obs?.recording ? 'GRABANDO' : 'GRABAR';
    case 'obs_toggle_mute':
      return obs?.muted_inputs?.[p.input] ? 'SILENCIADO' : String(p.input || 'AUDIO');
    default:
      return '';
  }
}

function isButtonActive(
  btn: DeckButtonType,
  obs?: ObsStatus,
  discord?: DiscordStatus
): 'none' | 'active' | 'live' {
  if (btn.action === 'discord_mute' && discord?.muted) return 'live';
  if (btn.action === 'discord_deafen' && discord?.deafened) return 'live';
  if (btn.action === 'discord_ptt' && discord?.ptt_active) return 'active';
  if (!obs) return 'none';
  if (btn.action === 'obs_scene' && obs.current_scene && obs.current_scene === btn.params?.scene) {
    return 'active';
  }
  if (btn.action === 'obs_toggle_stream' && obs.streaming) return 'live';
  if (btn.action === 'obs_toggle_record' && obs.recording) return 'live';
  if (btn.action === 'obs_toggle_mute' && obs.muted_inputs?.[btn.params?.input]) return 'live';
  return 'none';
}

export const DeckButton: React.FC<Props> = ({
  button,
  size,
  obs,
  discord,
  system,
  onPress,
  onPressDown,
  onPressUp,
  onLongPress,
}) => {
  const scale = useRef(new Animated.Value(1)).current;
  const activeMode = isButtonActive(button, obs, discord);
  const subtitle = getButtonSubtitle(button, obs, discord, system);
  const neon = button.color || '#00F0FF';
  const isPtt = button.action === 'discord_ptt';
  const isCpu = button.action === 'system_cpu';
  const isRam = button.action === 'system_ram';
  const iconName = (button.icon || 'apps-outline') as keyof typeof Ionicons.glyphMap;
  const safeIconName = iconName in Ionicons.glyphMap ? iconName : 'apps-outline';

  const animateTo = (val: number) => {
    Animated.spring(scale, {
      toValue: val,
      useNativeDriver: true,
      speed: 45,
      bounciness: 6,
    }).start();
  };

  return (
    <Animated.View style={{ width: size, height: size, transform: [{ scale }] }}>
      <Pressable
        onPress={isPtt ? undefined : onPress}
        onLongPress={onLongPress}
        onPressIn={() => {
          animateTo(0.92);
          if (isPtt && onPressDown) onPressDown();
        }}
        onPressOut={() => {
          animateTo(1);
          if (isPtt && onPressUp) onPressUp();
        }}
        style={[
          styles.key,
          {
            borderColor:
              activeMode === 'live'
                ? '#FF2B6A'
                : activeMode === 'active'
                  ? '#FFFFFF'
                  : neon,
            borderWidth: activeMode === 'none' ? 1.8 : 2.8,
            shadowColor: activeMode === 'live' ? '#FF2B6A' : neon,
            shadowOpacity: activeMode === 'none' ? 0.35 : 0.85,
            backgroundColor: activeMode === 'none' ? '#0B0F1C' : '#151B30',
          },
        ]}
      >
        <View style={[styles.topGlow, { backgroundColor: neon }]} pointerEvents="none" />

        {activeMode !== 'none' && (
          <View
            style={[
              styles.stateDot,
              { backgroundColor: activeMode === 'live' ? '#FF2B6A' : '#39FF14' },
            ]}
          />
        )}

        {isCpu || isRam ? (
          <Text
            style={[
              styles.metricText,
              { color: neon, fontSize: Math.max(18, Math.round(size * 0.24)) },
            ]}
          >
            {Math.round(isCpu ? system?.cpu_percent ?? 0 : system?.ram_percent ?? 0)}%
          </Text>
        ) : (
          <Ionicons
            name={safeIconName}
            size={Math.max(22, Math.round(size * 0.31))}
            color={neon}
          />
        )}

        <Text
          style={[styles.label, { fontSize: Math.max(10, Math.round(size * 0.115)) }]}
          numberOfLines={2}
        >
          {button.label}
        </Text>

        {subtitle ? (
          <View style={[styles.subChip, { borderColor: neon }]}>
            <Text style={[styles.subText, { color: neon }]} numberOfLines={1}>
              {subtitle}
            </Text>
          </View>
        ) : null}
      </Pressable>
    </Animated.View>
  );
};

const styles = StyleSheet.create({
  key: {
    flex: 1,
    borderRadius: 16,
    alignItems: 'center',
    justifyContent: 'center',
    padding: 8,
    overflow: 'hidden',
    shadowOffset: { width: 0, height: 0 },
    shadowRadius: 10,
    elevation: 7,
  },
  topGlow: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    height: '32%',
    opacity: 0.12,
  },
  stateDot: {
    position: 'absolute',
    top: 8,
    right: 8,
    width: 9,
    height: 9,
    borderRadius: 5,
    borderWidth: 1.5,
    borderColor: '#FFFFFF',
  },
  metricText: {
    fontWeight: '900',
    fontVariant: ['tabular-nums'],
    letterSpacing: 0.5,
  },
  label: {
    marginTop: 5,
    color: '#F1F5F9',
    fontWeight: '800',
    textAlign: 'center',
    textTransform: 'uppercase',
    letterSpacing: 0.3,
  },
  subChip: {
    marginTop: 4,
    paddingHorizontal: 6,
    paddingVertical: 1.5,
    borderRadius: 999,
    backgroundColor: 'rgba(6,7,13,0.8)',
    borderWidth: 0.8,
    maxWidth: '94%',
  },
  subText: {
    fontSize: 8.5,
    fontWeight: '800',
    letterSpacing: 0.4,
  },
});
