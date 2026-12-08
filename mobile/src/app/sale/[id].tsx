import { Stack, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { View } from 'react-native';

import { SaleStatusBadge } from '@/components/SaleStatusBadge';
import { Sheet } from '@/components/Sheet';
import { SyncTrack } from '@/components/SyncTrack';
import { Amount, Banner, Button, Card, Chip, Empty, Field, Group, Pill, Row, Screen, SectionTitle, T, Thumb } from '@/components/ui';
import { cancelSale, getSale, listProducts, markSalePaid } from '@/db/repo';
import { useLocal } from '@/lib/hooks';
import { formatDateTime, formatFCFA, PAYMENT_METHODS, paymentLabel, type PaymentMethod } from '@/lib/util';
import { useCan, useSession } from '@/store/session';
import { SyncEngine } from '@/sync/SyncEngine';
import { colors, spacing } from '@/theme';

export default function SaleDetail() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const storeId = useSession((s) => s.storeId)!;
  const { data } = useLocal(['sale', id], () => getSale(id));
  const { data: products = [] } = useLocal(['products', '', true], () => listProducts(storeId, '', true));
  const canPay = useCan('sale.mark_paid');
  const canCancel = useCan('sale.cancel');
  const [method, setMethod] = useState<PaymentMethod>('CASH');
  const [reason, setReason] = useState('');
  const [sheet, setSheet] = useState<'pay' | 'cancel' | null>(null);
  const [busy, setBusy] = useState(false);

  if (!data) return <Screen edges={[]}><Empty icon="receipt-outline" title="Vente introuvable" /></Screen>;
  const { sale, items } = data;
  const active = sale.status === 'VALIDATED';
  const cancelled = !active;
  const articles = items.reduce((n, i) => n + i.quantity, 0);
  const stockOf = (pid: string) => products.find((p) => p.id === pid)?.quantity;

  const run = async (fn: () => Promise<void>) => {
    setBusy(true);
    try {
      await fn();
      SyncEngine.notifyLocalChange();
      setSheet(null);
    } finally {
      setBusy(false);
    }
  };

  return (
    <Screen edges={['bottom']}>
      <Stack.Screen options={{ title: `Vente n° ${sale.reference}` }} />

      <Card style={{ gap: 12, padding: 20 }}>
        <Row style={{ justifyContent: 'space-between' }}>
          <T variant="small" muted>
            {formatDateTime(sale.occurred_at)}
          </T>
          <SaleStatusBadge sale={sale} />
        </Row>
        <Amount value={sale.total_amount} size="xl" strike={cancelled} color={cancelled ? colors.textMuted : colors.text} />
        {sale.payment_status === 'PAID' && active && (
          <Row style={{ gap: 6 }}>
            <T variant="small" muted>
              Payée {sale.paid_at ? `le ${formatDateTime(sale.paid_at)}` : ''}
            </T>
            {sale.payment_method ? <Pill label={paymentLabel(sale.payment_method)} dot={false} /> : null}
          </Row>
        )}
        {cancelled && (
          <View style={{ gap: 4 }}>
            <Row style={{ justifyContent: 'space-between' }}>
              <T muted>Annulée le</T>
              <T variant="h3">{sale.cancelled_at ? formatDateTime(sale.cancelled_at) : '—'}</T>
            </Row>
            <Row style={{ justifyContent: 'space-between' }}>
              <T muted>Motif</T>
              <T variant="h3">{sale.cancel_reason ?? 'Non précisé'}</T>
            </Row>
          </View>
        )}
        <View style={{ height: 1, backgroundColor: colors.border }} />
        <SyncTrack status={sale.sync_status} />
        <T variant="small" muted>
          {sale.sync_status === 'SYNCED'
            ? 'Reçue et validée par le serveur.'
            : 'Enregistrée sur ce téléphone. Le serveur la confirmera au prochain envoi.'}
        </T>
      </Card>

      {sale.warning ? <Banner tone="warning" title="Avertissement du serveur" message={sale.warning} /> : null}
      {cancelled && <Banner tone="success" title="Stock restauré" message="Les articles de cette vente ont été remis en stock." />}

      <View style={{ gap: 8 }}>
        <SectionTitle>Articles ({articles})</SectionTitle>
        <Group>
          {items.map((i) => (
            <Row key={i.id} style={{ gap: 12, padding: 14 }}>
              <T variant="amount" style={{ fontSize: 15, lineHeight: 20, width: 32 }} color={colors.textMuted}>
                {i.quantity}×
              </T>
              <View style={{ flex: 1 }}>
                <T variant="h3" numberOfLines={1}>
                  {i.product_name}
                </T>
                <T variant="tiny" muted>
                  {cancelled ? 'Remis en stock' : `${formatFCFA(i.unit_price)} l’unité`}
                </T>
              </View>
              <Amount value={i.line_total} size="sm" strike={cancelled} color={cancelled ? colors.textMuted : colors.text} />
            </Row>
          ))}
        </Group>
      </View>

      {active && (
        <View style={{ gap: 10 }}>
          {sale.payment_status === 'UNPAID' && canPay && <Button title="Marquer comme payée" icon="checkmark" onPress={() => setSheet('pay')} />}
          <Button title="Envoyer le ticket" icon="receipt-outline" kind="secondary" disabled onPress={() => undefined} />
          <Row style={{ justifyContent: 'center' }}>
            <Pill label="Bientôt" dot={false} />
            <T variant="tiny" muted>
              Ticket et impression arrivent après le lancement.
            </T>
          </Row>
          {canCancel && (
            <View style={{ gap: 6, marginTop: spacing.sm }}>
              <Button title="Annuler la vente" icon="close" kind="danger" onPress={() => setSheet('cancel')} />
              <T variant="tiny" muted style={{ textAlign: 'center' }}>
                Réservé au propriétaire et au gérant. Le stock des articles est restauré.
              </T>
            </View>
          )}
        </View>
      )}

      <Sheet visible={sheet === 'pay'} onClose={() => setSheet(null)}>
        <T variant="h2">Marquer comme payée</T>
        <Amount value={sale.total_amount} size="xl" />
        <T variant="small" muted>
          Mode de paiement, pour votre suivi uniquement. GestStock n’encaisse aucun paiement.
        </T>
        <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
          {PAYMENT_METHODS.map((m) => (
            <Chip key={m.value} label={m.label} active={method === m.value} onPress={() => setMethod(m.value)} />
          ))}
        </View>
        <Button title="Confirmer le paiement" icon="checkmark" loading={busy} onPress={() => run(() => markSalePaid(sale, method))} />
        <Button title="Retour" kind="ghost" onPress={() => setSheet(null)} />
      </Sheet>

      <Sheet visible={sheet === 'cancel'} onClose={() => setSheet(null)}>
        <Row style={{ gap: 12, alignItems: 'flex-start' }}>
          <Thumb icon="warning" tone="danger" size={44} />
          <View style={{ flex: 1, gap: 4 }}>
            <T variant="h2">Annuler la vente n° {sale.reference} ?</T>
            <Row>
              <Amount value={sale.total_amount} size="sm" />
              <SaleStatusBadge sale={sale} />
            </Row>
          </View>
        </Row>
        <T variant="h3">Ces articles reviennent en stock</T>
        <Group>
          {items.map((i) => {
            const now = stockOf(i.product_id);
            return (
              <Row key={i.id} style={{ gap: 12, padding: 12 }}>
                <Thumb size={36} />
                <View style={{ flex: 1 }}>
                  <T variant="h3" numberOfLines={1} style={{ fontSize: 14 }}>
                    {i.product_name}
                  </T>
                  {now !== undefined && (
                    <T variant="tiny" muted>
                      Stock : {now} → {now + i.quantity}
                    </T>
                  )}
                </View>
                <T variant="amount" style={{ fontSize: 16, lineHeight: 20 }} color={colors.success}>
                  +{i.quantity}
                </T>
              </Row>
            );
          })}
        </Group>
        <Field label="Motif (facultatif)" value={reason} onChangeText={setReason} placeholder="Ex. erreur de saisie, article rendu" maxLength={255} />
        <Banner
          tone="info"
          title="La vente reste dans l’historique"
          message="Elle est marquée Annulée et ne compte plus dans le chiffre d’affaires ni dans les impayés. L’annulation est définitive."
        />
        <Button title="Annuler la vente" icon="close" kind="danger" loading={busy} onPress={() => run(() => cancelSale(sale, reason.trim() || null))} />
        <Button title="Garder la vente" kind="ghost" onPress={() => setSheet(null)} />
      </Sheet>
    </Screen>
  );
}

