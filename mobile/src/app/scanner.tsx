import { CameraView, useCameraPermissions, type BarcodeType } from 'expo-camera';
import { router } from 'expo-router';
import { useRef } from 'react';
import { StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { Button, IconButton, T } from '@/components/ui';
import { useScanner } from '@/lib/hooks';
import { colors, radius, spacing } from '@/theme';

// Formats retenus par le cahier des charges
const BARCODE_TYPES: BarcodeType[] = ['ean13', 'ean8', 'upc_a', 'upc_e', 'code128'];

/**
 * Scanner intégré. Fonctionne sans Internet : seule la valeur du code est
 * lue, puis recherchée dans la base locale par l'écran appelant.
 */
export default function Scanner() {
  const [permission, requestPermission] = useCameraPermissions();
  const done = useRef(false);

  const close = () => {
    useScanner.setState({ onScan: null });
    router.back();
  };

  if (!permission) return <View style={{ flex: 1, backgroundColor: '#000' }} />;

  if (!permission.granted) {
    return (
      <SafeAreaView style={{ flex: 1, backgroundColor: colors.background, padding: spacing.lg, gap: spacing.md, justifyContent: 'center' }}>
        <T variant="h2">Accès à la caméra</T>
        <T muted>GestStock a besoin de la caméra pour lire les codes-barres. Aucune photo n’est enregistrée.</T>
        <Button title="Autoriser la caméra" onPress={requestPermission} />
        <Button title="Annuler" kind="ghost" onPress={close} />
      </SafeAreaView>
    );
  }

  return (
    <View style={{ flex: 1, backgroundColor: '#000' }}>
      <CameraView
        style={StyleSheet.absoluteFill}
        facing="back"
        barcodeScannerSettings={{ barcodeTypes: BARCODE_TYPES }}
        onBarcodeScanned={({ data }) => {
          if (done.current || !data) return;
          done.current = true;
          const cb = useScanner.getState().onScan;
          useScanner.setState({ onScan: null });
          router.back();
          cb?.(data.trim());
        }}
      />
      <SafeAreaView style={{ flex: 1, justifyContent: 'space-between', padding: spacing.lg }}>
        <View style={{ flexDirection: 'row', justifyContent: 'flex-end' }}>
          <View style={{ backgroundColor: '#0008', borderRadius: radius.pill }}>
            <IconButton icon="close" label="Fermer le scanner" onPress={close} />
          </View>
        </View>
        <View style={{ alignSelf: 'center', width: '85%', height: 160, borderWidth: 3, borderColor: colors.primaryText, borderRadius: radius.md }} />
        <T style={{ textAlign: 'center', backgroundColor: '#0008', padding: spacing.sm, borderRadius: radius.sm }}>
          Placez le code-barres dans le cadre
        </T>
      </SafeAreaView>
    </View>
  );
}
