import { router, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';

import { Button, Card, Chip, Field, Row, Screen, T } from '@/components/ui';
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
      <Card style={{ gap: 4 }}>
        <T variant="h3">{product.name}</T>
        <T muted>Stock actuel : {product.quantity}</T>
      </Card>
      <Row>
        {KINDS.map((k) => (
          <Chip key={k.value} label={k.label} active={kind === k.value} onPress={() => setKind(k.value)} />
        ))}
      </Row>
      <T variant="small" muted>
        {KINDS.find((k) => k.value === kind)?.hint}
      </T>
      <Field
        label={kind === 'ADJUSTMENT' ? 'Quantité comptée' : 'Quantité'}
        value={qty}
        onChangeText={setQty}
        keyboardType="number-pad"
        autoFocus
      />
      <Field label="Motif (facultatif)" value={reason} onChangeText={setReason} />
      {qty !== '' && (
        <T color={delta >= 0 ? colors.success : colors.danger}>
          Nouveau stock : {product.quantity + delta} ({delta >= 0 ? '+' : ''}
          {delta})
        </T>
      )}
      {error && <T color={colors.danger}>{error}</T>}
      <Button title="Enregistrer le mouvement" icon="checkmark" onPress={save} />
    </Screen>
  );
}
