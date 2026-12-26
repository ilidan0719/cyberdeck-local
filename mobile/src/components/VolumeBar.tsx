import React from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import Slider from '@react-native-community/slider';
import { Ionicons } from '@expo/vector-icons';

interface Props {
  volume: number;
  muted: boolean;
  onChangeVolume: (level: number) => void;
  onToggleMute: () => void;
}

export const VolumeBar: React.FC<Props> = ({ volume, muted, onChangeVolume, onToggleMute }) => {
  const iconName = muted || volume === 0 ? 'volume-mute' : volume < 50 ? 'volume-medium' : 'volume-high';

  return (
    <View style={[styles.container, muted && styles.containerMuted]}>
      <Pressable onPress={onToggleMute} style={[styles.muteBtn, muted && styles.muteBtnActive]}>
        <Ionicons name={iconName} size={20} color={muted ? '#FF2B6A' : '#00F0FF'} />
      </Pressable>
      <Slider
        style={styles.slider}
        minimumValue={0}
        maximumValue={100}
        step={1}
        value={muted ? 0 : volume}
        minimumTrackTintColor={muted ? '#FF2B6A' : '#00F0FF'}
        maximumTrackTintColor="#1E2942"
        thumbTintColor={muted ? '#FF2B6A' : '#FF2BD6'}
        onSlidingComplete={onChangeVolume}
      />
      <Text style={[styles.pct, muted && { color: '#FF2B6A' }]}>
        {muted ? 'MUTE' : `${Math.round(volume)}%`}
      </Text>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#0B0F1C',
    borderWidth: 1,
    borderColor: 'rgba(0,240,255,0.35)',
    borderRadius: 14,
    paddingHorizontal: 10,
    paddingVertical: 5,
    gap: 8,
  },
  containerMuted: {
    borderColor: 'rgba(255,43,106,0.55)',
  },
  muteBtn: {
    width: 34,
    height: 34,
    borderRadius: 9,
    backgroundColor: '#131A2E',
    borderWidth: 1,
    borderColor: 'rgba(0,240,255,0.35)',
    alignItems: 'center',
    justifyContent: 'center',
  },
  muteBtnActive: {
    backgroundColor: 'rgba(255,43,106,0.18)',
    borderColor: '#FF2B6A',
  },
  slider: { flex: 1, height: 34 },
  pct: {
    minWidth: 42,
    textAlign: 'right',
    color: '#00F0FF',
    fontWeight: '800',
    fontSize: 12,
    fontVariant: ['tabular-nums'],
  },
});
