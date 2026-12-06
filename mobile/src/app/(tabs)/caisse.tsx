import { Ionicons } from '@expo/vector-icons';
import { router } from 'expo-router';
import { useMemo, useState } from 'react';
import { Alert, FlatList, Modal, Pressable, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { SyncIndicator } from '@/components/SyncIndicator';
import { Button, Chip, Field, IconButton, Row, T } from '@/components/ui';
import { createSale, findProductByBarcode, listProducts, type CartLine, type Product } from '@/db/repo';
import { useLocal, useScanner } from '@/lib/hooks';
import { formatFCFA, PAYMENT_METHODS, type PaymentMethod } from '@/lib/util';
import { useSession } from '@/store/session';
import { SyncEngine } from '@/sync/SyncEngine';
import { colors, radius, spacing } from '@/theme';

/** Caisse : l'écran le plus simple possible. Toucher un produit = +1 au panier. */
export default function Caisse() {
  const { storeId, me, deviceId } = useSession();
  const [search, setSearch] = useState('');
  const [cart, setCart] = useState<CartLine[]>([]);
  const [checkout, setCheckout] = useState(false);
  const [method, setMethod] = useState<PaymentMethod>('CASH');
  const [saving, setSaving] = useState(false);
  const { data: products = [] } = useLocal(['pos-products', search], () => listProducts(storeId!, search));

  const total = useMemo(() => cart.reduce((s, l) => s + l.product.sale_price * l.quantity, 0), [cart]);
  const count = cart.reduce((s, l) => s + l.quantity, 0);

  const add = (p: Product, delta = 1) =>
    setCart((c) => {
      const line = c.find((l) => l.product.id === p.id);
      if (!line) return delta > 0 ? [...c, { product: p, quantity: delta }] : c;
      const q = line.quantity + delta;
      return q <= 0 ? c.filter((l) => l.product.id !== p.id) : c.map((l) => (l.product.id === p.id ? { ...l, quantity: q } : l));
    });

  const scan = () => {
    useScanner.getState().request(async (code) => {
      const p = await findProductByBarcode(storeId!, code);
      if (p) add(p);
      else Alert.alert('Produit inconnu', `Aucun produit avec le code ${code} dans cette boutique.`);
    });
    router.push('/scanner');
  };

  const validate = async (paid: boolean) => {
    const short = cart.filter((l) => l.quantity > l.product.quantity);
    const doIt = async () => {
      setSaving(true);
      try {
        await createSale(storeId!, me!.user.id, deviceId, cart, paid, paid ? method : null);
        setCart([]);
        setCheckout(false);
        SyncEngine.notifyLocalChange();
      } catch (e) {
        Alert.alert('Vente impossible', (e as Error).message);
      } finally {
        setSaving(false);
      }
    };
    if (short.length) {
      Alert.alert(
        'Stock local insuffisant',
        `${short.map((l) => l.product.name).join(', ')} : quantité supérieure au stock enregistré. Valider quand même ?`,
        [{ text: 'Annuler', style: 'cancel' }, { text: 'Valider', onPress: doIt }],
      );
    } else await doIt();
  };

  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: colors.background }} edges={['top']}>
      <View style={{ padding: spacing.lg, gap: spacing.md, flex: 1 }}>
        <Row style={{ justifyContent: 'space-between' }}>
          <T variant="h1">Caisse</T>
          <SyncIndicator />
        </Row>
        <Field
          label="Rechercher un produit"
          value={search}
          onChangeText={setSearch}
          placeholder="Nom, référence ou code-barres"
          right={<IconButton icon="barcode-outline" label="Scanner un code-barres" onPress={scan} color={colors.primary} />}
        />
        <FlatList
          data={products}
          keyExtractor={(p) => p.id}
          contentContainerStyle={{ gap: spacing.sm, paddingBottom: 120 }}
          keyboardShouldPersistTaps="handled"
          renderItem={({ item }) => {
            const inCart = cart.find((l) => l.product.id === item.id)?.quantity ?? 0;
            return (
              <Pressable
                onPress={() => add(item)}
                accessibilityLabel={`Ajouter ${item.name}`}
                style={({ pressed }) => ({
                  backgroundColor: inCart ? colors.accent : colors.surface,
                  borderColor: colors.border,
                  borderWidth: 1,
                  borderRadius: radius.md,
                  padding: spacing.md,
                  flexDirection: 'row',
                  alignItems: 'center',
                  gap: spacing.md,
                  opacity: pressed ? 0.8 : 1,
                })}
              >
                <View style={{ flex: 1 }}>
                  <T variant="h3" numberOfLines={1}>
                    {item.name}
                  </T>
                  <T variant="small" color={item.quantity <= 0 ? colors.danger : colors.textMuted}>
                    {item.quantity <= 0 ? 'Rupture' : `${item.quantity} en stock`}
                  </T>
                </View>
                <T variant="h3">{formatFCFA(item.sale_price)}</T>
                {inCart > 0 && (
                  <View style={{ backgroundColor: colors.primary, borderRadius: radius.pill, minWidth: 28, padding: 4, alignItems: 'center' }}>
                    <T variant="small" color={colors.onPrimary}>
                      {inCart}
                    </T>
                  </View>
                )}
              </Pressable>
            );
          }}
          ListEmptyComponent={<T muted>Aucun produit. Ajoutez vos produits dans l’onglet Produits.</T>}
        />
      </View>

      {cart.length > 0 && (
        <View style={{ position: 'absolute', left: spacing.lg, right: spacing.lg, bottom: spacing.lg }}>
          <Button title={`Panier · ${count} article(s) · ${formatFCFA(total)}`} icon="cart" onPress={() => setCheckout(true)} />
        </View>
      )}

      <Modal visible={checkout} animationType="slide" transparent onRequestClose={() => setCheckout(false)}>
        <View style={{ flex: 1, backgroundColor: '#000A', justifyContent: 'flex-end' }}>
          <View style={{ backgroundColor: colors.surface, borderTopLeftRadius: radius.lg, borderTopRightRadius: radius.lg, padding: spacing.lg, gap: spacing.md, maxHeight: '90%' }}>
            <Row style={{ justifyContent: 'space-between' }}>
              <T variant="h2">Panier</T>
              <IconButton icon="close" label="Fermer" onPress={() => setCheckout(false)} />
            </Row>
            <FlatList
              data={cart}
              keyExtractor={(l) => l.product.id}
              style={{ maxHeight: 280 }}
              contentContainerStyle={{ gap: spacing.sm }}
              renderItem={({ item: l }) => (
                <Row>
                  <View style={{ flex: 1 }}>
                    <T numberOfLines={1}>{l.product.name}</T>
                    <T variant="small" muted>
                      {formatFCFA(l.product.sale_price)} × {l.quantity}
                    </T>
                  </View>
                  <IconButton icon="remove-circle-outline" label="Retirer un" onPress={() => add(l.product, -1)} />
                  <T variant="h3">{l.quantity}</T>
                  <IconButton icon="add-circle-outline" label="Ajouter un" onPress={() => add(l.product, 1)} />
                </Row>
              )}
            />
            <Row style={{ justifyContent: 'space-between' }}>
              <T variant="h3">Total</T>
              <T variant="amount" color={colors.primary}>
                {formatFCFA(total)}
              </T>
            </Row>
            <T variant="small" muted>
              Mode de règlement (à titre informatif)
            </T>
            <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
              {PAYMENT_METHODS.map((m) => (
                <Chip key={m.value} label={m.label} active={method === m.value} onPress={() => setMethod(m.value)} />
              ))}
            </View>
            <Button title="Valider · Payée" icon="checkmark-circle" loading={saving} onPress={() => validate(true)} />
            <Button title="Valider · Non payée" kind="secondary" disabled={saving} onPress={() => validate(false)} />
            <Row style={{ justifyContent: 'center' }}>
              <Ionicons name="information-circle-outline" size={14} color={colors.textMuted} />
              <T variant="small" muted>
                GestStock n’encaisse aucun paiement.
              </T>
            </Row>
          </View>
        </View>
      </Modal>
    </SafeAreaView>
  );
}
