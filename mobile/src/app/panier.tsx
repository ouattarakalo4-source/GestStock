import { Ionicons } from '@expo/vector-icons';
import { router } from 'expo-router';
import { useState } from 'react';
import { Alert, ScrollView, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { QuantitySheet } from '@/components/QuantitySheet';
import { Amount, Button, Card, Chip, Empty, Group, IconButton, Row, SectionTitle, Stepper, T, Thumb } from '@/components/ui';
import { createSale, type Product } from '@/db/repo';
import { PAYMENT_METHODS } from '@/lib/util';
import { cartCount, cartTotal, useCart } from '@/store/cart';
import { useSession } from '@/store/session';
import { SyncEngine } from '@/sync/SyncEngine';
import { colors, spacing } from '@/theme';

/**
 * Panier : quantités modifiables, total, mode de paiement noté à titre informatif,
 * puis deux actions distinctes « Marquer comme payé » / « Marquer comme impayé ».
 * Aucune information sur l'acheteur n'est demandée ni conservée.
 */
export default function Panier() {
  const { storeId, me, deviceId } = useSession();
  const { lines, add, remove, method, setMethod, clear } = useCart();
  const [saving, setSaving] = useState<'paid' | 'unpaid' | null>(null);
  const [editing, setEditing] = useState<Product | null>(null);
  const total = cartTotal(lines);
  const count = cartCount(lines);

  const validate = (paid: boolean) => {
    const short = lines.filter((l) => l.quantity > l.product.quantity);
    const doIt = async () => {
      setSaving(paid ? 'paid' : 'unpaid');
      try {
        const saleId = await createSale(storeId!, me!.user.id, deviceId, lines, paid, paid ? method : null);
        SyncEngine.notifyLocalChange();
        clear();
        router.replace(`/vente-enregistree?id=${saleId}`);
      } catch (e) {
        Alert.alert('Vente impossible', (e as Error).message);
      } finally {
        setSaving(null);
      }
    };
    if (short.length) {
      Alert.alert(
        'Stock insuffisant',
        `${short.map((l) => l.product.name).join(', ')} : quantité supérieure au stock connu de ce téléphone. Enregistrer quand même ?`,
        [{ text: 'Annuler', style: 'cancel' }, { text: 'Enregistrer', onPress: doIt }],
      );
    } else void doIt();
  };

  if (lines.length === 0) {
    return (
      <SafeAreaView style={{ flex: 1, backgroundColor: colors.background }} edges={['bottom']}>
        <Empty
          icon="cart-outline"
          title="Le panier est vide"
          hint="Touchez un produit sur l’écran Vente pour l’ajouter."
          action={<Button title="Retour à la vente" kind="ghost" onPress={() => router.back()} />}
        />
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: colors.background }} edges={['bottom']}>
      <ScrollView contentContainerStyle={{ padding: spacing.page, paddingTop: spacing.sm, gap: spacing.xl, paddingBottom: 32 }}>
        <T muted>
          {count} article{count > 1 ? 's' : ''}
        </T>
        <Group>
          {lines.map((l) => (
            <View key={l.product.id} style={{ padding: 16, gap: 12 }}>
              <Row style={{ gap: 12 }}>
                <Thumb size={44} />
                <View style={{ flex: 1 }}>
                  <T variant="h3" numberOfLines={1}>
                    {l.product.name}
                  </T>
                  <T variant="small" muted>
                    {new Intl.NumberFormat('fr-FR').format(l.product.sale_price).replace(/\s/g, ' ')} FCFA l’unité
                  </T>
                </View>
                <IconButton icon="trash-outline" label={`Retirer ${l.product.name}`} color={colors.textMuted} onPress={() => remove(l.product.id)} />
              </Row>
              <Row style={{ justifyContent: 'space-between' }}>
                <Stepper
                  value={l.quantity}
                  label={l.product.name}
                  onMinus={() => add(l.product, -1)}
                  onPlus={() => add(l.product, 1)}
                  onPressValue={() => setEditing(l.product)}
                />
                <Amount value={l.product.sale_price * l.quantity} />
              </Row>
            </View>
          ))}
        </Group>

        <Card style={{ gap: 10 }}>
          <Row style={{ justifyContent: 'space-between' }}>
            <T muted>Sous-total ({count} article{count > 1 ? 's' : ''})</T>
            <Amount value={total} size="sm" />
          </Row>
          <View style={{ height: 1, backgroundColor: colors.border }} />
          <Row style={{ justifyContent: 'space-between' }}>
            <T variant="h3" style={{ fontSize: 16 }}>
              Total
            </T>
            <Amount value={total} size="xl" />
          </Row>
        </Card>

        <View style={{ gap: 8 }}>
          <SectionTitle>Mode de paiement</SectionTitle>
          <T variant="small" muted>
            Pour votre suivi uniquement. GestStock n’encaisse aucun paiement.
          </T>
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm, marginTop: 6 }}>
            {PAYMENT_METHODS.map((m) => (
              <Chip key={m.value} label={m.label} active={method === m.value} onPress={() => setMethod(m.value)} />
            ))}
          </View>
        </View>

        <Row style={{ alignItems: 'flex-start' }}>
          <Ionicons name="information-circle-outline" size={18} color={colors.textMuted} />
          <T variant="small" muted style={{ flex: 1 }}>
            Aucune information sur l’acheteur n’est demandée ni conservée.
          </T>
        </Row>
      </ScrollView>

      <View style={{ gap: 10, padding: spacing.page, paddingTop: 16, backgroundColor: colors.surface, borderTopLeftRadius: 24, borderTopRightRadius: 24 }}>
        <Button title="Marquer comme payé" icon="checkmark" loading={saving === 'paid'} disabled={saving === 'unpaid'} onPress={() => validate(true)} />
        <Button title="Marquer comme impayé" icon="time-outline" kind="ghost" loading={saving === 'unpaid'} disabled={saving === 'paid'} onPress={() => validate(false)} />
      </View>
      <QuantitySheet product={editing} onClose={() => setEditing(null)} />
    </SafeAreaView>
  );
}
