import { useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { Alert, View } from 'react-native';

import { SaleStatusBadge } from '@/components/SaleStatusBadge';
import { SyncDot } from '@/components/SyncIndicator';
import { Button, Card, Chip, Field, Row, Screen, T } from '@/components/ui';
import { cancelSale, getSale, markSalePaid } from '@/db/repo';
import { useLocal } from '@/lib/hooks';
import { formatDateTime, formatFCFA, PAYMENT_METHODS, paymentLabel, type PaymentMethod } from '@/lib/util';
import { useCan } from '@/store/session';
import { SyncEngine } from '@/sync/SyncEngine';
import { colors, spacing } from '@/theme';

export default function SaleDetail() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { data } = useLocal(['sale', id], () => getSale(id));
  const canPay = useCan('sale.mark_paid');
  const canCancel = useCan('sale.cancel');
  const [method, setMethod] = useState<PaymentMethod>('CASH');
  const [reason, setReason] = useState('');
  const [showCancel, setShowCancel] = useState(false);

  if (!data) return null;
  const { sale, items } = data;
  const active = sale.status === 'VALIDATED';

  const pay = () =>
    Alert.alert('Marquer comme payée', `${formatFCFA(sale.total_amount)} · ${paymentLabel(method)}`, [
      { text: 'Annuler', style: 'cancel' },
      {
        text: 'Confirmer',
        onPress: async () => {
          await markSalePaid(sale, method);
          SyncEngine.notifyLocalChange();
        },
      },
    ]);

  const cancel = () =>
    Alert.alert('Annuler la vente', 'Le stock des articles sera restauré. Cette action est tracée et définitive.', [
      { text: 'Retour', style: 'cancel' },
      {
        text: 'Annuler la vente',
        style: 'destructive',
        onPress: async () => {
          await cancelSale(sale, reason.trim() || null);
          setShowCancel(false);
          SyncEngine.notifyLocalChange();
        },
      },
    ]);

  return (
    <Screen edges={['bottom']}>
      <Card style={{ gap: 6 }}>
        <Row style={{ justifyContent: 'space-between' }}>
          <Row>
            <T variant="h2">{sale.reference}</T>
            <SyncDot status={sale.sync_status} />
          </Row>
          <SaleStatusBadge sale={sale} />
        </Row>
        <T muted>{formatDateTime(sale.occurred_at)}</T>
        <T variant="amount">{formatFCFA(sale.total_amount)}</T>
        {sale.payment_status === 'PAID' && (
          <T variant="small" muted>
            Payée le {sale.paid_at ? formatDateTime(sale.paid_at) : '—'} · {paymentLabel(sale.payment_method)}
          </T>
        )}
        {sale.status === 'CANCELLED' && (
          <T variant="small" color={colors.danger}>
            Annulée le {sale.cancelled_at ? formatDateTime(sale.cancelled_at) : '—'}
            {sale.cancel_reason ? ` · ${sale.cancel_reason}` : ''}
          </T>
        )}
        {sale.warning && (
          <T variant="small" color={colors.warning}>
            ⚠ {sale.warning}
          </T>
        )}
        {sale.sync_status !== 'SYNCED' && (
          <T variant="small" muted>
            Enregistrée sur ce téléphone, synchronisation en attente.
          </T>
        )}
      </Card>

      <Card style={{ gap: spacing.sm }}>
        <T variant="h3">Articles</T>
        {items.map((i) => (
          <Row key={i.id} style={{ justifyContent: 'space-between' }}>
            <View style={{ flex: 1 }}>
              <T numberOfLines={1}>{i.product_name}</T>
              <T variant="small" muted>
                {formatFCFA(i.unit_price)} × {i.quantity}
              </T>
            </View>
            <T variant="h3">{formatFCFA(i.line_total)}</T>
          </Row>
        ))}
      </Card>

      {active && sale.payment_status === 'UNPAID' && canPay && (
        <Card style={{ gap: spacing.sm }}>
          <T variant="h3">Règlement reçu ?</T>
          <Row style={{ flexWrap: 'wrap' }}>
            {PAYMENT_METHODS.map((m) => (
              <Chip key={m.value} label={m.label} active={method === m.value} onPress={() => setMethod(m.value)} />
            ))}
          </Row>
          <Button title="Marquer comme payée" icon="checkmark-circle" onPress={pay} />
        </Card>
      )}

      {active && canCancel && (
        showCancel ? (
          <Card style={{ gap: spacing.sm }}>
            <Field label="Motif d'annulation (facultatif)" value={reason} onChangeText={setReason} />
            <Button title="Confirmer l'annulation" kind="danger" onPress={cancel} />
            <Button title="Retour" kind="ghost" onPress={() => setShowCancel(false)} />
          </Card>
        ) : (
          <Button title="Annuler la vente" kind="ghost" icon="close-circle-outline" onPress={() => setShowCancel(true)} />
        )
      )}
    </Screen>
  );
}
