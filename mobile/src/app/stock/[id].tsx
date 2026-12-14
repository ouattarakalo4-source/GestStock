import { router, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { View } from 'react-native';

import { Banner, Button, Card, Field, Row, Screen, Segmented, T, Thumb } from '@/components/ui';
import { addStockMovement, getProduct } from '@/db/repo';
import { useLocal } from '@/lib/hooks';
import { useSession } from '@/store/session';
import { SyncEngine } from '@/sync/SyncEngine';
import { colors } from '@/theme';

type Kind = 'IN' | 'OUT' | 'ADJUSTMENT';
const KINDS: { value: Kind; label: string; hint: string }[] = [
  { value: 'IN', label: 'Entrée', hint: 'Réapprovisionnement, livraison reçue' },
  { value: 'OUT', label: 'Sortie', hint: 'Perte, casse, usage interne (hors vente)' },
  { value: 'ADJUSTMENT', label: 'Inventaire', hint: 'Indiquez la quantité réellement comptée' },
];

export default function StockMovementScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const storeId = useSession((s) => s.storeId)!;
  const { data: product } = useLocal(['product', id], () => getProduct(id));
  const [kind, setKind] = useState<Kind>('IN');
  const [qty, setQty] = useState('');
  const [reason, setReason] = useState('');
  const [error, setError] = useState<string | null>(null);

  if (!product) return null;
  const n = parseInt(qty || '0', 10) || 0;
  // Inventaire : on saisit la quantité comptée, l'écart devient un mouvement correctif
  const delta = kind === 'ADJUSTMENT' ? n - product.quantity : kind === 'OUT' ? -n : n;

  const save = async () => {
    setError(null);
    if (kind !== 'ADJUSTMENT' && n <= 0) return setError('Saisissez une quantité supérieure à 0');
    if (delta === 0) return setError('Aucun écart avec le stock actuel');
    try {
      await addStockMovement(storeId, product.id, kind, delta, reason.trim() || null);
      SyncEngine.notifyLocalChange();
      router.back();
    } catch (e) {
      setError((e as Error).message);
    }
  };

  return (
    <Screen edges={['bottom']}>
      <Row style={{ gap: 12 }}>
        <Thumb size={48} />
        <View style={{ flex: 1 }}>
          <T variant="h2">{product.name}</T>
          <T variant="small" muted>
            Stock actuel : {product.quantity}
          </T>
        </View>
      </Row>
      <Segmented<Kind> value={kind} onChange={setKind} options={KINDS.map((k) => ({ value: k.value, label: k.label }))} />
      <T variant="small" muted>
        {KINDS.find((k) => k.value === kind)?.hint}
      </T>
      <Field
        label={kind === 'ADJUSTMENT' ? 'Quantité comptée' : 'Quantité'}
        value={qty}
        onChangeText={setQty}
        keyboardType="number-pad"
        maxLength={6} // le serveur refuse plus d'un million d'unités par mouvement
        autoFocus
      />
      <Field label="Motif (facultatif)" value={reason} onChangeText={setReason} placeholder="Ex. livraison du fournisseur" />
      {qty !== '' && (
        <Card style={{ gap: 6 }}>
          <T variant="small" muted>
            Nouveau stock
          </T>
          <Row style={{ alignItems: 'baseline', gap: 10 }}>
            <T variant="amount" color={colors.textMuted}>
              {product.quantity}
            </T>
            <T muted>→</T>
            <T variant="amountXL" style={{ fontSize: 32, lineHeight: 38 }}>
              {product.quantity + delta}
            </T>
            <T variant="h3" color={delta >= 0 ? colors.success : colors.dangerText}>
              ({delta >= 0 ? '+' : '−'}
              {Math.abs(delta)})
            </T>
          </Row>
          <T variant="small" muted>
            Enregistré sur ce téléphone, puis envoyé au serveur.
          </T>
        </Card>
      )}
      {error && <Banner tone="danger" title="Mouvement impossible" message={error} />}
      <Button title="Enregistrer le mouvement" icon="checkmark" onPress={save} />
    </Screen>
  );
}
