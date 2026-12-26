import React, { useEffect, useState } from 'react';
import {
  Modal,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { DeckButton, SoundItem } from '../types';

const COLORS = [
  '#00F0FF',
  '#FF2BD6',
  '#A855F7',
  '#39FF14',
  '#FFB800',
  '#FF2B6A',
  '#0EA5E9',
  '#7C3AED',
  '#D946EF',
  '#64748B',
];

const ICONS = [
  'mic-off-outline',
  'mic-outline',
  'volume-mute-outline',
  'volume-high-outline',
  'chatbubbles-outline',
  'speedometer-outline',
  'hardware-chip-outline',
  'lock-closed-outline',
  'moon-outline',
  'megaphone-outline',
  'flash-outline',
  'rocket-outline',
  'pulse-outline',
  'stop-circle-outline',
  'play-outline',
  'tv-outline',
  'game-controller-outline',
  'radio-outline',
];

const ACTIONS: { id: string; label: string }[] = [
  { id: 'discord_mute', label: 'DC Mute' },
  { id: 'discord_deafen', label: 'DC Deafen' },
  { id: 'discord_ptt', label: 'DC PTT' },
  { id: 'system_cpu', label: 'CPU Live' },
  { id: 'system_ram', label: 'RAM Live' },
  { id: 'system_taskmgr', label: 'Taskmgr' },
  { id: 'system_lock', label: 'Bloquear' },
  { id: 'system_sleep', label: 'Suspender' },
  { id: 'sound_play', label: 'Sonido FX' },
  { id: 'sound_stop_all', label: 'Stop FX' },
  { id: 'hotkey', label: 'Atajo' },
  { id: 'text', label: 'Texto' },
  { id: 'media', label: 'Media' },
  { id: 'volume_set', label: 'Vol %' },
  { id: 'volume_step', label: 'Vol +/-' },
  { id: 'volume_mute', label: 'Mute PC' },
  { id: 'obs_scene', label: 'OBS Escena' },
  { id: 'obs_toggle_stream', label: 'OBS Live' },
  { id: 'obs_toggle_record', label: 'OBS Rec' },
  { id: 'obs_toggle_mute', label: 'OBS Audio' },
];

interface Props {
  visible: boolean;
  button: DeckButton | null;
  sounds?: SoundItem[];
  onClose: () => void;
  onSave: (button: DeckButton, isNew: boolean) => void;
  onDelete: (buttonId: string) => void;
}

export const ButtonEditorModal: React.FC<Props> = ({
  visible,
  button,
  sounds = [],
  onClose,
  onSave,
  onDelete,
}) => {
  const [label, setLabel] = useState('');
  const [color, setColor] = useState('#00F0FF');
  const [icon, setIcon] = useState('flash-outline');
  const [action, setAction] = useState('hotkey');
  const [paramValue, setParamValue] = useState('ctrl+shift+m');

  useEffect(() => {
    if (!visible) return;
    if (button) {
      setLabel(button.label);
      setColor(button.color || '#00F0FF');
      setIcon(button.icon || 'flash-outline');
      setAction(button.action || 'hotkey');
      const p = button.params || {};
      setParamValue(
        String(
          p.keys ?? p.file ?? p.text ?? p.command ?? p.level ?? p.delta ?? p.scene ?? p.input ?? ''
        )
      );
    } else {
      setLabel('');
      setColor('#00F0FF');
      setIcon('flash-outline');
      setAction('discord_mute');
      setParamValue('ctrl+shift+m');
    }
  }, [visible, button]);

  const handleSave = () => {
    const trimmedLabel = label.trim();
    if (!trimmedLabel) return;
    let params: Record<string, any> = {};
    if (['hotkey', 'discord_mute', 'discord_deafen', 'discord_ptt'].includes(action)) {
      const def =
        action === 'discord_mute'
          ? 'ctrl+shift+m'
          : action === 'discord_deafen'
            ? 'ctrl+shift+d'
            : action === 'discord_ptt'
              ? 'ctrl+shift+p'
              : 'ctrl+c';
      params = { keys: paramValue.trim() || def };
    } else if (action === 'sound_play') {
      params = { file: paramValue.trim() || 'airhorn.wav', volume: 85 };
    } else if (action === 'text') {
      params = { text: paramValue };
    } else if (action === 'media') {
      params = { command: paramValue.trim() || 'playpause' };
    } else if (action === 'volume_set') {
      params = { level: Number(paramValue) || 50 };
    } else if (action === 'volume_step') {
      params = { delta: Number(paramValue) || 10 };
    } else if (action === 'obs_scene') {
      params = { scene: paramValue.trim() };
    } else if (action === 'obs_toggle_mute') {
      params = { input: paramValue.trim() || 'Mic/Aux' };
    } else if (button?.action === action) {
      params = button.params || {};
    }

    onSave(
      {
        id: button?.id || `btn-${Date.now()}`,
        label: trimmedLabel,
        color,
        icon,
        action,
        params,
      },
      !button
    );
    onClose();
  };

  const paramPlaceholder = () => {
    if (['hotkey', 'discord_mute', 'discord_deafen', 'discord_ptt'].includes(action)) {
      return 'Ej: ctrl+shift+m, ctrl+k, alt+left';
    }
    if (action === 'sound_play') return 'Ej: airhorn.wav, laser.wav';
    if (action === 'text') return 'Texto a escribir en la PC';
    if (action === 'media') return 'playpause, next, prev, stop';
    if (action === 'volume_set') return '0 a 100';
    if (action === 'volume_step') return 'Ej: 10 o -10';
    if (action === 'obs_scene') return 'Nombre exacto de la escena OBS';
    if (action === 'obs_toggle_mute') return 'Nombre exacto de fuente (Mic/Aux)';
    return '';
  };

  const needsParam = [
    'hotkey',
    'discord_mute',
    'discord_deafen',
    'discord_ptt',
    'sound_play',
    'text',
    'media',
    'volume_set',
    'volume_step',
    'obs_scene',
    'obs_toggle_mute',
  ].includes(action);

  return (
    <Modal visible={visible} transparent animationType="slide" onRequestClose={onClose}>
      <View style={styles.backdrop}>
        <View style={styles.sheet}>
          <View style={styles.header}>
            <Text style={styles.title}>{button ? 'EDITAR BOTÓN' : 'NUEVO BOTÓN'}</Text>
            <Pressable onPress={onClose}>
              <Ionicons name="close" size={24} color="#00F0FF" />
            </Pressable>
          </View>

          <ScrollView showsVerticalScrollIndicator={false}>
            <Text style={styles.label}>ETIQUETA</Text>
            <TextInput
              style={styles.input}
              value={label}
              onChangeText={setLabel}
              placeholder="Ej: Mute Mic"
              placeholderTextColor="#4B5E80"
            />

            <Text style={styles.label}>ACCIÓN</Text>
            <View style={styles.chipWrap}>
              {ACTIONS.map((a) => (
                <Pressable
                  key={a.id}
                  onPress={() => setAction(a.id)}
                  style={[styles.chip, action === a.id && styles.chipActive]}
                >
                  <Text style={[styles.chipText, action === a.id && styles.chipTextActive]}>
                    {a.label}
                  </Text>
                </Pressable>
              ))}
            </View>

            {needsParam && (
              <>
                <Text style={styles.label}>PARÁMETRO</Text>
                <TextInput
                  style={styles.input}
                  value={paramValue}
                  onChangeText={setParamValue}
                  placeholder={paramPlaceholder()}
                  placeholderTextColor="#4B5E80"
                  autoCapitalize="none"
                />
                {action === 'sound_play' && sounds.length > 0 ? (
                  <View style={[styles.chipWrap, { marginTop: 8 }]}>
                    {sounds.map((s) => (
                      <Pressable
                        key={s.file}
                        onPress={() => setParamValue(s.file)}
                        style={[styles.chip, paramValue === s.file && styles.chipPink]}
                      >
                        <Text
                          style={[
                            styles.chipText,
                            paramValue === s.file && { color: '#FF2BD6' },
                          ]}
                        >
                          {s.file}
                        </Text>
                      </Pressable>
                    ))}
                  </View>
                ) : null}
              </>
            )}

            <Text style={styles.label}>COLOR NEÓN</Text>
            <View style={styles.colorRow}>
              {COLORS.map((c) => (
                <Pressable
                  key={c}
                  onPress={() => setColor(c)}
                  style={[
                    styles.swatch,
                    { backgroundColor: c },
                    color === c && styles.swatchSelected,
                  ]}
                />
              ))}
            </View>

            <Text style={styles.label}>ÍCONO</Text>
            <View style={styles.iconGrid}>
              {ICONS.map((ic) => (
                <Pressable
                  key={ic}
                  onPress={() => setIcon(ic)}
                  style={[styles.iconBox, icon === ic && styles.iconBoxSelected]}
                >
                  <Ionicons
                    name={ic as keyof typeof Ionicons.glyphMap}
                    size={21}
                    color={icon === ic ? '#00F0FF' : '#64748B'}
                  />
                </Pressable>
              ))}
            </View>
          </ScrollView>

          <View style={styles.footer}>
            {button ? (
              <Pressable
                style={[styles.btn, styles.btnDanger]}
                onPress={() => {
                  onDelete(button.id);
                  onClose();
                }}
              >
                <Text style={styles.btnDangerText}>ELIMINAR</Text>
              </Pressable>
            ) : null}
            <Pressable style={[styles.btn, styles.btnGhost]} onPress={onClose}>
              <Text style={styles.btnGhostText}>CANCELAR</Text>
            </Pressable>
            <Pressable style={[styles.btn, styles.btnPrimary]} onPress={handleSave}>
              <Text style={styles.btnPrimaryText}>GUARDAR</Text>
            </Pressable>
          </View>
        </View>
      </View>
    </Modal>
  );
};

const styles = StyleSheet.create({
  backdrop: { flex: 1, backgroundColor: 'rgba(0,0,0,0.78)', justifyContent: 'flex-end' },
  sheet: {
    backgroundColor: '#0B0E18',
    borderTopLeftRadius: 22,
    borderTopRightRadius: 22,
    borderWidth: 1,
    borderColor: '#00F0FF',
    padding: 18,
    maxHeight: '88%',
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 8,
  },
  title: { color: '#00F0FF', fontSize: 16, fontWeight: '900', letterSpacing: 1.2 },
  label: { color: '#7A8FB3', fontSize: 10.5, fontWeight: '800', marginTop: 12, marginBottom: 6, letterSpacing: 0.9 },
  input: {
    backgroundColor: '#05070C',
    borderWidth: 1,
    borderColor: '#1F2B45',
    borderRadius: 10,
    color: '#EAF6FF',
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 14,
  },
  chipWrap: { flexDirection: 'row', flexWrap: 'wrap', gap: 6 },
  chip: {
    paddingHorizontal: 9,
    paddingVertical: 5,
    borderRadius: 999,
    backgroundColor: '#111626',
    borderWidth: 1,
    borderColor: '#1F2B45',
  },
  chipActive: { backgroundColor: 'rgba(0,240,255,0.16)', borderColor: '#00F0FF' },
  chipPink: { backgroundColor: 'rgba(255,43,214,0.16)', borderColor: '#FF2BD6' },
  chipText: { color: '#7A8FB3', fontSize: 11, fontWeight: '700' },
  chipTextActive: { color: '#00F0FF' },
  colorRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  swatch: { width: 28, height: 28, borderRadius: 7, borderWidth: 2, borderColor: 'transparent' },
  swatchSelected: { borderColor: '#FFFFFF' },
  iconGrid: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginBottom: 12 },
  iconBox: {
    width: 40,
    height: 40,
    borderRadius: 10,
    backgroundColor: '#111626',
    alignItems: 'center',
    justifyContent: 'center',
    borderWidth: 1,
    borderColor: '#1F2B45',
  },
  iconBoxSelected: { backgroundColor: 'rgba(0,240,255,0.16)', borderColor: '#00F0FF' },
  footer: { flexDirection: 'row', gap: 8, marginTop: 12 },
  btn: { flex: 1, paddingVertical: 12, borderRadius: 11, alignItems: 'center', justifyContent: 'center' },
  btnPrimary: { backgroundColor: 'rgba(0,240,255,0.2)', borderWidth: 1, borderColor: '#00F0FF' },
  btnPrimaryText: { color: '#00F0FF', fontWeight: '900', fontSize: 12.5, letterSpacing: 0.8 },
  btnGhost: { backgroundColor: '#111626', borderWidth: 1, borderColor: '#1F2B45' },
  btnGhostText: { color: '#CBD5E1', fontWeight: '700', fontSize: 12.5 },
  btnDanger: { backgroundColor: 'rgba(255,43,106,0.16)', borderWidth: 1, borderColor: '#FF2B6A' },
  btnDangerText: { color: '#FF9AB8', fontWeight: '800', fontSize: 12.5 },
});
