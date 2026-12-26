import React, { useMemo, useState } from 'react';
import {
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  useWindowDimensions,
  View,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import {
  AppPreferences,
  DeckButton as DeckButtonType,
  DeckConfig,
  LiveStatus,
} from '../types';
import { DeckButton } from '../components/DeckButton';
import { StatusBadge } from '../components/StatusBadge';
import { VolumeBar } from '../components/VolumeBar';
import { ButtonEditorModal } from '../components/ButtonEditorModal';

interface Props {
  config: DeckConfig | null;
  status: LiveStatus | null;
  connectionState: 'connecting' | 'connected' | 'disconnected' | 'auth_error';
  prefs: AppPreferences;
  toast: { text: string; ok: boolean } | null;
  onPressButton: (btn: DeckButtonType) => void;
  onPressDownButton: (btn: DeckButtonType) => void;
  onPressUpButton: (btn: DeckButtonType) => void;
  onChangeVolume: (level: number) => void;
  onToggleMute: () => void;
  onSaveConfig: (next: DeckConfig) => void;
  onOpenConnect: () => void;
  onOpenSettings: () => void;
}

export const DeckScreen: React.FC<Props> = ({
  config,
  status,
  connectionState,
  prefs,
  toast,
  onPressButton,
  onPressDownButton,
  onPressUpButton,
  onChangeVolume,
  onToggleMute,
  onSaveConfig,
  onOpenConnect,
  onOpenSettings,
}) => {
  const { width, height } = useWindowDimensions();
  const isLandscape = width > height;
  const [activePageId, setActivePageId] = useState<string>('');
  const [editorVisible, setEditorVisible] = useState(false);
  const [editingBtn, setEditingBtn] = useState<DeckButtonType | null>(null);

  const pages = config?.pages || [];
  const activePage = pages.find((p) => p.id === activePageId) || pages[0] || null;

  // En horizontal: 4×2 exacto (o el valor configurado). En vertical: 2 columnas cómodas.
  const cols = useMemo(() => {
    const cfgCols = config?.grid?.columns || 4;
    if (isLandscape) return Math.max(2, Math.min(6, cfgCols));
    return width >= 600 ? Math.min(4, cfgCols) : 2;
  }, [config?.grid?.columns, isLandscape, width]);

  const horizontalPadding = 14;
  const gap = 11;
  const buttonSize = useMemo(() => {
    const availWidth = width - horizontalPadding * 2 - gap * (cols - 1);
    const widthBased = Math.floor(availWidth / cols);
    if (isLandscape) {
      // Reservar espacio para barra superior, tabs y volumen para que 4×2 quepa sin scroll
      const rows = config?.grid?.rows || 2;
      const reserved = prefs.showVolumeBar ? 156 : 104;
      const availHeight = Math.max(160, height - reserved - gap * (rows - 1));
      const heightBased = Math.floor(availHeight / rows);
      return Math.max(68, Math.min(widthBased, heightBased));
    }
    return Math.max(88, widthBased);
  }, [width, height, cols, isLandscape, config?.grid?.rows, prefs.showVolumeBar]);

  const handleSaveButton = (nextBtn: DeckButtonType, isNew: boolean) => {
    if (!config || !activePage) return;
    const nextPages = config.pages.map((p) => {
      if (p.id !== activePage.id) return p;
      return {
        ...p,
        buttons: isNew
          ? [...p.buttons, nextBtn]
          : p.buttons.map((b) => (b.id === nextBtn.id ? nextBtn : b)),
      };
    });
    onSaveConfig({ ...config, pages: nextPages });
  };

  const handleDeleteButton = (buttonId: string) => {
    if (!config || !activePage) return;
    const nextPages = config.pages.map((p) =>
      p.id !== activePage.id
        ? p
        : { ...p, buttons: p.buttons.filter((b) => b.id !== buttonId) }
    );
    onSaveConfig({ ...config, pages: nextPages });
  };

  return (
    <View style={styles.root}>
      {/* Cabecera Cyberpunk */}
      <View style={styles.topBar}>
        <View style={{ flex: 1 }}>
          <StatusBadge
            connectionState={connectionState}
            obs={status?.obs}
            system={status?.system}
          />
        </View>
        <View style={styles.topActions}>
          <Pressable
            onPress={() => {
              setEditingBtn(null);
              setEditorVisible(true);
            }}
            style={styles.iconBtn}
            accessibilityLabel="Agregar botón"
          >
            <Ionicons name="add" size={20} color="#00F0FF" />
          </Pressable>
          <Pressable onPress={onOpenConnect} style={styles.iconBtn} accessibilityLabel="Vincular PC">
            <Ionicons name="qr-code-outline" size={18} color="#FF2BD6" />
          </Pressable>
          <Pressable onPress={onOpenSettings} style={styles.iconBtn} accessibilityLabel="Ajustes">
            <Ionicons name="settings-outline" size={18} color="#A855F7" />
          </Pressable>
        </View>
      </View>

      {/* Selector de páginas */}
      <View style={styles.tabsWrap}>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.tabsRow}>
          {pages.map((p) => {
            const active = activePage?.id === p.id;
            return (
              <Pressable
                key={p.id}
                onPress={() => setActivePageId(p.id)}
                style={[styles.tab, active && styles.tabActive]}
              >
                <Ionicons
                  name={(p.icon in Ionicons.glyphMap ? p.icon : 'grid') as keyof typeof Ionicons.glyphMap}
                  size={14}
                  color={active ? '#00F0FF' : '#7A8FB3'}
                />
                <Text style={[styles.tabText, active && styles.tabTextActive]}>
                  {p.name.toUpperCase()}
                </Text>
              </Pressable>
            );
          })}
        </ScrollView>
      </View>

      {/* Cuadrícula 4×2 */}
      <ScrollView contentContainerStyle={styles.gridContainer} showsVerticalScrollIndicator={false}>
        {!activePage || activePage.buttons.length === 0 ? (
          <View style={styles.emptyBox}>
            <Ionicons name="apps-outline" size={44} color="#1F2B45" />
            <Text style={styles.emptyTitle}>Sin botones en esta página</Text>
            <Text style={styles.emptySub}>
              Toca el botón + arriba para agregar atajos, Discord, sistema o sonidos.
            </Text>
          </View>
        ) : (
          <View style={[styles.grid, { gap, justifyContent: isLandscape ? 'center' : 'flex-start' }]}>
            {activePage.buttons.map((btn) => (
              <DeckButton
                key={btn.id}
                button={btn}
                size={buttonSize}
                obs={status?.obs}
                discord={status?.discord}
                system={status?.system}
                onPress={() => onPressButton(btn)}
                onPressDown={() => onPressDownButton(btn)}
                onPressUp={() => onPressUpButton(btn)}
                onLongPress={() => {
                  setEditingBtn(btn);
                  setEditorVisible(true);
                }}
              />
            ))}
          </View>
        )}
      </ScrollView>

      {/* Barra de volumen */}
      {prefs.showVolumeBar && (
        <View style={styles.bottomBar}>
          <VolumeBar
            volume={status?.media?.volume ?? 50}
            muted={Boolean(status?.media?.muted)}
            onChangeVolume={onChangeVolume}
            onToggleMute={onToggleMute}
          />
        </View>
      )}

      {/* Aviso de feedback */}
      {toast ? (
        <View style={[styles.toast, toast.ok ? styles.toastOk : styles.toastErr]}>
          <Ionicons
            name={toast.ok ? 'checkmark-circle' : 'alert-circle'}
            size={16}
            color={toast.ok ? '#39FF14' : '#FF2B6A'}
          />
          <Text style={styles.toastText} numberOfLines={1}>
            {toast.text}
          </Text>
        </View>
      ) : null}

      <ButtonEditorModal
        visible={editorVisible}
        button={editingBtn}
        sounds={status?.sounds}
        onClose={() => setEditorVisible(false)}
        onSave={handleSaveButton}
        onDelete={handleDeleteButton}
      />
    </View>
  );
};

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: '#06070D' },
  topBar: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 14,
    paddingTop: 8,
    paddingBottom: 6,
    gap: 10,
  },
  topActions: { flexDirection: 'row', gap: 7 },
  iconBtn: {
    width: 34,
    height: 34,
    borderRadius: 10,
    backgroundColor: '#0D1220',
    borderWidth: 1,
    borderColor: '#1F2B45',
    alignItems: 'center',
    justifyContent: 'center',
  },
  tabsWrap: { paddingBottom: 6 },
  tabsRow: { paddingHorizontal: 14, gap: 7 },
  tab: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 5,
    paddingHorizontal: 12,
    paddingVertical: 7,
    borderRadius: 10,
    backgroundColor: '#0D1220',
    borderWidth: 1,
    borderColor: '#1F2B45',
  },
  tabActive: {
    backgroundColor: 'rgba(0,240,255,0.14)',
    borderColor: '#00F0FF',
  },
  tabText: { color: '#7A8FB3', fontWeight: '800', fontSize: 11.5, letterSpacing: 0.6 },
  tabTextActive: { color: '#00F0FF' },
  gridContainer: {
    paddingHorizontal: 14,
    paddingTop: 6,
    paddingBottom: 14,
    flexGrow: 1,
    justifyContent: 'center',
  },
  grid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
  },
  emptyBox: { flex: 1, alignItems: 'center', justifyContent: 'center', paddingVertical: 40, gap: 8 },
  emptyTitle: { color: '#EAF6FF', fontSize: 16, fontWeight: '800' },
  emptySub: { color: '#7A8FB3', fontSize: 13, textAlign: 'center', maxWidth: 260 },
  bottomBar: { paddingHorizontal: 14, paddingBottom: 8, paddingTop: 2 },
  toast: {
    position: 'absolute',
    bottom: 68,
    alignSelf: 'center',
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    backgroundColor: '#0B0F1C',
    borderWidth: 1,
    borderRadius: 999,
    paddingHorizontal: 14,
    paddingVertical: 7,
    maxWidth: '88%',
  },
  toastOk: { borderColor: '#39FF14' },
  toastErr: { borderColor: '#FF2B6A' },
  toastText: { color: '#EAF6FF', fontSize: 12, fontWeight: '700' },
});
