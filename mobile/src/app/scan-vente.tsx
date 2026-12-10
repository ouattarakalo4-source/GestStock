import { Ionicons } from '@expo/vector-icons';
import { CameraView, useCameraPermissions, type BarcodeType } from 'expo-camera';
import { router } from 'expo-router';
import { useRef, useState } from 'react';
import { Pressable, StyleSheet, Text, Vibration, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { Button, IconButton, LinkText, Row, T } from '@/components/ui';
import { findProductByBarcode, type Product } from '@/db/repo';
import { track } from '@/lib/usage';
import { cartCount, cartTotal, useCart } from '@/store/cart';
import { useCan, useSession } from '@/store/session';
import { colors, font, fonts, radius, spacing } from '@/theme';

const BARCODE_TYPES: BarcodeType[] = ['ean13', 'ean8', 'upc_a', 'upc_e', 'code128'];
/**
 * La caméra relit le code tant qu'il reste dans le cadre. Le même code n'est compté à nouveau
 * qu'après avoir disparu du cadre pendant ce délai : deux articles identiques = deux passages.
 */
const SAME_CODE_GAP_MS = 1000;
/** Délai minimal entre deux lectures, quel que soit le code. */
const ANY_CODE_MS = 600;

type Feedback =
  | { kind: 'added'; product: Product; quantity: number }
  | { kind: 'unknown'; code: string }
  | null;

const fcfa = (n: number) => `${new Intl.NumberFormat('fr-FR').format(n).replace(/\s/g, ' ')} FCFA`;

/**
 * Scan en continu depuis l'écran Vente : la caméra reste ouverte, chaque code lu
 * ajoute une unité au panier. Fonctionne sans Internet (recherche dans la base locale).
 */
export default function ScanVente() {
  const [permission, requestPermission] = useCameraPermissions();
  const storeId = useSession((s) => s.storeId);
  const canCreateProduct = useCan('product.write');
  const { lines, add } = useCart();
  const [feedback, setFeedback] = useState<Feedback>(null);
  const [shortage, setShortage] = useState<{ product: Product; wanted: number } | null>(null);
  const [torch, setTorch] = useState(false);
  const last = useRef<{ code: string; at: number; seenAt: number }>({ code: '', at: 0, seenAt: 0 });
  const busy = useRef(false);

  const count = cartCount(lines);
  const total = cartTotal(lines);

  const inCart = (id: string) => useCart.getState().lines.find((l) => l.product.id === id)?.quantity ?? 0;

  const added = (p: Product) => {
    add(p);
    Vibration.vibrate(40);
    setFeedback({ kind: 'added', product: p, quantity: inCart(p.id) });
  };

  const onCode = async (raw: string) => {
    const code = raw.trim();
    const now = Date.now();
    if (!code) return;
    if (code === last.current.code) {
      const stillInFrame = now - last.current.seenAt < SAME_CODE_GAP_MS;
      last.current.seenAt = now;
      if (stillInFrame) return;
    }
    if (busy.current || shortage || now - last.current.at < ANY_CODE_MS) return;
    busy.current = true;
    last.current = { code, at: now, seenAt: now };
    try {
      const p = await findProductByBarcode(storeId!, code);
      if (!p) {
        Vibration.vibrate([0, 80, 60, 80]);
        setFeedback({ kind: 'unknown', code });
        void track('action:scan_code_inconnu');
        return;
      }
      const wanted = inCart(p.id) + 1;
      if (wanted > p.quantity) {
        Vibration.vibrate([0, 80, 60, 80]);
        setShortage({ product: p, wanted });
      } else {
        added(p);
        void track('action:scan_ajout_panier');
      }
    } finally {
      busy.current = false;
    }
  };

  if (!permission) return <View style={{ flex: 1, backgroundColor: '#000' }} />;

  if (!permission.granted) {
    return (
      <SafeAreaView style={{ flex: 1, backgroundColor: colors.background, padding: spacing.lg, gap: spacing.md, justifyContent: 'center' }}>
        <T variant="h2">Accès à la caméra</T>
        <T muted>GestStock a besoin de la caméra pour lire les codes-barres. Aucune photo n’est enregistrée.</T>
        <Button title="Autoriser la caméra" onPress={requestPermission} />
        <Button title="Annuler" kind="ghost" onPress={() => router.back()} />
      </SafeAreaView>
    );
  }

  return (
    <View style={{ flex: 1, backgroundColor: '#000' }}>
      <CameraView
        style={StyleSheet.absoluteFill}
        facing="back"
        enableTorch={torch}
        barcodeScannerSettings={{ barcodeTypes: BARCODE_TYPES }}
        onBarcodeScanned={({ data }) => void onCode(data ?? '')}
      />
      <SafeAreaView style={{ flex: 1, padding: spacing.lg, gap: spacing.md }}>
        <Row style={{ justifyContent: 'space-between' }}>
          <View style={styles.pill}>
            <Ionicons name="repeat" size={16} color={colors.text} />
            <Text style={{ fontFamily: fonts.semibold, fontSize: 14, color: colors.text }}>Scan en continu</Text>
          </View>
          <Row style={{ gap: 8 }}>
            <View style={styles.round}>
              <IconButton icon={torch ? 'flashlight' : 'flashlight-outline'} label={torch ? 'Éteindre la lampe' : 'Allumer la lampe'} onPress={() => setTorch(!torch)} />
            </View>
            <View style={styles.round}>
              <IconButton icon="close" label="Fermer le scanner" onPress={() => router.back()} />
            </View>
          </Row>
        </Row>

        <View style={{ flex: 1, justifyContent: 'center' }}>
          <View style={{ alignSelf: 'center', width: '85%', height: 160, borderWidth: 3, borderColor: shortage ? colors.warning : colors.primaryText, borderRadius: radius.md }} />
          <Text style={styles.hint}>Scannez les articles l’un après l’autre</Text>
        </View>

        {shortage ? (
          <View style={styles.card} accessibilityRole="alert">
            <Row style={{ gap: 10 }}>
              <Ionicons name="warning" size={22} color={colors.warning} />
              <View style={{ flex: 1 }}>
                <T variant="h3">Stock insuffisant</T>
                <T variant="small" muted numberOfLines={1}>
                  {shortage.product.name}
                </T>
              </View>
            </Row>
            <T variant="small">
              Vous ajoutez {shortage.wanted} unité{shortage.wanted > 1 ? 's' : ''}, il en reste {Math.max(0, shortage.product.quantity)} selon ce téléphone.
            </T>
            <Row style={{ gap: 10 }}>
              <View style={{ flex: 1 }}>
                <Button title="Ne pas ajouter" kind="secondary" size="md" onPress={() => setShortage(null)} />
              </View>
              <View style={{ flex: 1 }}>
                <Button
                  title="Ajouter quand même"
                  size="md"
                  onPress={() => {
                    added(shortage.product);
                    setShortage(null);
                  }}
                />
              </View>
            </Row>
          </View>
        ) : feedback?.kind === 'added' ? (
          <View style={styles.card} accessibilityLiveRegion="polite">
            <Row style={{ gap: 10 }}>
              <Ionicons name="checkmark-circle" size={22} color={colors.success} />
              <View style={{ flex: 1 }}>
                <T variant="h3" numberOfLines={1}>
                  +1 {feedback.product.name}
                </T>
                <T variant="small" muted>
                  {feedback.quantity} au panier · {fcfa(feedback.product.sale_price)} l’unité
                </T>
              </View>
              <LinkText
                onPress={() => {
                  add(feedback.product, -1);
                  setFeedback(null);
                }}
              >
                Annuler
              </LinkText>
            </Row>
          </View>
        ) : feedback?.kind === 'unknown' ? (
          <View style={styles.card} accessibilityLiveRegion="polite">
            <Row style={{ gap: 10 }}>
              <Ionicons name="help-circle" size={22} color={colors.info} />
              <View style={{ flex: 1 }}>
                <T variant="h3">Code-barres inconnu</T>
                <T variant="small" muted>
                  {feedback.code} n’est associé à aucun produit.
                </T>
              </View>
              {canCreateProduct && (
                <LinkText onPress={() => router.replace(`/product/new?barcode=${encodeURIComponent(feedback.code)}`)}>Créer</LinkText>
              )}
            </Row>
          </View>
        ) : null}

        <Pressable
          accessibilityRole="button"
          accessibilityLabel={count ? `Terminer : ${count} articles, ${fcfa(total)}` : 'Terminer'}
          onPress={() => router.back()}
          style={({ pressed }) => [styles.done, pressed && { backgroundColor: colors.primaryPressed }]}
        >
          <View style={{ flex: 1 }}>
            <Text style={{ fontFamily: fonts.semibold, fontSize: 12, color: '#E3F5F3' }}>
              {count} article{count > 1 ? 's' : ''} au panier
            </Text>
            <Text style={[font.amount, { fontSize: 20, lineHeight: 24, color: colors.onPrimary }]}>{fcfa(total)}</Text>
          </View>
          <Row style={{ gap: 4 }}>
            <Text style={{ fontFamily: fonts.bold, fontSize: 15, color: colors.onPrimary }}>Terminer</Text>
            <Ionicons name="checkmark" size={18} color={colors.onPrimary} />
          </Row>
        </Pressable>
      </SafeAreaView>
    </View>
  );
}

const styles = {
  pill: {
    flexDirection: 'row' as const,
    alignItems: 'center' as const,
    gap: 6,
    height: 40,
    paddingHorizontal: 14,
    borderRadius: radius.pill,
    backgroundColor: '#000A',
  },
  round: { backgroundColor: '#000A', borderRadius: radius.pill },
  hint: {
    alignSelf: 'center' as const,
    marginTop: spacing.md,
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: radius.sm,
    backgroundColor: '#000A',
    color: colors.text,
    fontFamily: fonts.medium,
    fontSize: 14,
  },
  card: { gap: 10, padding: 14, borderRadius: radius.lg, backgroundColor: colors.surface, borderWidth: 1, borderColor: colors.border },
  done: {
    height: 64,
    flexDirection: 'row' as const,
    alignItems: 'center' as const,
    gap: 12,
    paddingHorizontal: 16,
    borderRadius: 18,
    backgroundColor: colors.primary,
  },
};
