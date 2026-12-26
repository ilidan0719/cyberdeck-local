import React, { useState } from 'react';
import {
  KeyboardAvoidingView,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import { CameraView, useCameraPermissions } from 'expo-camera';
import { Ionicons } from '@expo/vector-icons';
import { ConnectionProfile } from '../types';

interface Props {
  initialProfile: ConnectionProfile | null;
  canClose: boolean;
  onConnect: (profile: ConnectionProfile) => void;
  onClose: () => void;
}

export const ConnectScreen: React.FC<Props> = ({
  initialProfile,
  canClose,
  onConnect,
  onClose,
}) => {
  const [permission, requestPermission] = useCameraPermissions();
  const [scanning, setScanning] = useState(false);
  const [host, setHost] = useState(initialProfile?.host || '');
  const [port, setPort] = useState(String(initialProfile?.port || 8765));
  const [token, setToken] = useState(initialProfile?.token || '');
  const [error, setError] = useState('');

  const handleBarcodeScanned = ({ data }: { data: string }) => {
    try {
      const parsed = JSON.parse(data);
      if (parsed?.host && parsed?.port) {
        setScanning(false);
        setError('');
        onConnect({
          name: String(parsed.name || 'Mi PC'),
          host: String(parsed.host),
          port: Number(parsed.port),
          token: String(parsed.token || ''),
        });
        return;
      }
      setError('El QR escaneado no pertenece a CyberDeck Local.');
      setScanning(false);
    } catch {
      setError('Formato de QR inválido. Escanea el QR del panel web en tu PC.');
      setScanning(false);
    }
  };

  const handleStartScan = async () => {
    setError('');
    if (!permission?.granted) {
      const res = await requestPermission();
      if (!res.granted) {
        setError('Necesitamos permiso de cámara para escanear el código QR.');
        return;
      }
    }
    setScanning(true);
  };

  const handleManualConnect = () => {
    const cleanHost = host.trim();
    const numPort = Number(port.trim() || 8765);
    if (!cleanHost) {
      setError('Ingresa la IP local de tu PC (ej. 192.168.1.40).');
      return;
    }
    setError('');
    onConnect({
      name: cleanHost,
      host: cleanHost,
      port: numPort,
      token: token.trim(),
    });
  };

  if (scanning) {
    return (
      <View style={styles.scannerRoot}>
        <CameraView
          style={StyleSheet.absoluteFillObject}
          barcodeScannerSettings={{ barcodeTypes: ['qr'] }}
          onBarcodeScanned={handleBarcodeScanned}
        />
        <View style={styles.scannerOverlay}>
          <View style={styles.frame} />
          <Text style={styles.scanHint}>Apunta al QR del panel de tu PC</Text>
          <Pressable style={styles.cancelScan} onPress={() => setScanning(false)}>
            <Text style={styles.cancelScanText}>CANCELAR</Text>
          </Pressable>
        </View>
      </View>
    );
  }

  return (
    <KeyboardAvoidingView
      style={styles.root}
      behavior={Platform.OS === 'ios' ? 'padding' : undefined}
    >
      <ScrollView contentContainerStyle={styles.container}>
        <View style={styles.header}>
          <View style={styles.logoBox}>
            <Ionicons name="grid" size={28} color="#00F0FF" />
          </View>
          <Text style={styles.title}>CYBERDECK // LOCAL</Text>
          <Text style={styles.subtitle}>
            Control táctil Windows · Discord · Sistema · Soundboard · OBS
          </Text>
        </View>

        <Pressable style={styles.qrBtn} onPress={handleStartScan}>
          <Ionicons name="qr-code-outline" size={22} color="#00F0FF" />
          <Text style={styles.qrBtnText}>ESCANEAR CÓDIGO QR</Text>
        </Pressable>

        <View style={styles.dividerRow}>
          <View style={styles.line} />
          <Text style={styles.dividerText}>CONEXIÓN MANUAL</Text>
          <View style={styles.line} />
        </View>

        <View style={styles.card}>
          <Text style={styles.label}>IP LOCAL DE TU PC</Text>
          <TextInput
            style={styles.input}
            value={host}
            onChangeText={setHost}
            placeholder="192.168.1.40"
            placeholderTextColor="#4B5E80"
            autoCapitalize="none"
            keyboardType="numbers-and-punctuation"
          />

          <View style={styles.row}>
            <View style={{ flex: 1 }}>
              <Text style={styles.label}>PUERTO</Text>
              <TextInput
                style={styles.input}
                value={port}
                onChangeText={setPort}
                placeholder="8765"
                placeholderTextColor="#4B5E80"
                keyboardType="number-pad"
              />
            </View>
            <View style={{ flex: 1.4 }}>
              <Text style={styles.label}>CÓDIGO PIN</Text>
              <TextInput
                style={styles.input}
                value={token}
                onChangeText={setToken}
                placeholder="6 dígitos"
                placeholderTextColor="#4B5E80"
                keyboardType="number-pad"
              />
            </View>
          </View>

          {error ? <Text style={styles.errorText}>{error}</Text> : null}

          <Pressable style={styles.connectBtn} onPress={handleManualConnect}>
            <Text style={styles.connectBtnText}>CONECTAR</Text>
          </Pressable>
        </View>

        {canClose ? (
          <Pressable style={styles.backBtn} onPress={onClose}>
            <Text style={styles.backBtnText}>VOLVER AL DECK</Text>
          </Pressable>
        ) : null}
      </ScrollView>
    </KeyboardAvoidingView>
  );
};

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: '#06070D' },
  container: { flexGrow: 1, justifyContent: 'center', padding: 22 },
  header: { alignItems: 'center', marginBottom: 24 },
  logoBox: {
    width: 64,
    height: 64,
    borderRadius: 18,
    backgroundColor: '#0B0F1C',
    borderWidth: 2,
    borderColor: '#00F0FF',
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: 12,
  },
  title: { color: '#00F0FF', fontSize: 22, fontWeight: '900', letterSpacing: 1.6 },
  subtitle: { color: '#7A8FB3', fontSize: 12, textAlign: 'center', marginTop: 6 },
  qrBtn: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 10,
    backgroundColor: 'rgba(0,240,255,0.14)',
    borderWidth: 1.8,
    borderColor: '#00F0FF',
    paddingVertical: 15,
    borderRadius: 14,
  },
  qrBtnText: { color: '#00F0FF', fontSize: 14, fontWeight: '900', letterSpacing: 1 },
  dividerRow: { flexDirection: 'row', alignItems: 'center', gap: 10, marginVertical: 18 },
  line: { flex: 1, height: 1, backgroundColor: '#1F2B45' },
  dividerText: { color: '#7A8FB3', fontSize: 10.5, fontWeight: '800', letterSpacing: 1 },
  card: {
    backgroundColor: '#0B0E18',
    borderWidth: 1,
    borderColor: '#1F2B45',
    borderRadius: 16,
    padding: 16,
  },
  label: { color: '#7A8FB3', fontSize: 10.5, fontWeight: '800', marginBottom: 5, marginTop: 8, letterSpacing: 0.8 },
  input: {
    backgroundColor: '#05070C',
    borderWidth: 1,
    borderColor: '#1F2B45',
    borderRadius: 10,
    color: '#EAF6FF',
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 15,
  },
  row: { flexDirection: 'row', gap: 10 },
  errorText: { color: '#FF9AB8', fontSize: 12, marginTop: 10 },
  connectBtn: {
    backgroundColor: 'rgba(255,43,214,0.2)',
    borderWidth: 1.5,
    borderColor: '#FF2BD6',
    paddingVertical: 13,
    borderRadius: 12,
    alignItems: 'center',
    marginTop: 16,
  },
  connectBtnText: { color: '#FF2BD6', fontWeight: '900', fontSize: 14, letterSpacing: 1 },
  backBtn: { alignItems: 'center', marginTop: 18, padding: 8 },
  backBtnText: { color: '#00F0FF', fontWeight: '800', fontSize: 12, letterSpacing: 0.8 },
  scannerRoot: { flex: 1, backgroundColor: '#000' },
  scannerOverlay: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: 'rgba(0,0,0,0.45)',
    gap: 20,
  },
  frame: { width: 240, height: 240, borderRadius: 20, borderWidth: 3, borderColor: '#00F0FF' },
  scanHint: { color: '#00F0FF', fontSize: 15, fontWeight: '800' },
  cancelScan: {
    backgroundColor: 'rgba(11,14,24,0.9)',
    borderWidth: 1,
    borderColor: '#FF2B6A',
    paddingHorizontal: 22,
    paddingVertical: 11,
    borderRadius: 999,
  },
  cancelScanText: { color: '#FF9AB8', fontWeight: '800', letterSpacing: 0.8 },
});
