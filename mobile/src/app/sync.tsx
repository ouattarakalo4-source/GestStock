import { useState } from 'react';
import { View } from 'react-native';

import { Badge, Button, Card, Empty, Row, Screen, T } from '@/components/ui';
import { dismissOp, problemOps, resolveKeepMine, resolveKeepServer, retryOp, type OutboxOp } from '@/db/repo';
import { useLocal } from '@/lib/hooks';
import { formatDateTime } from '@/lib/util';
import { SyncEngine, useSync } from '@/sync/SyncEngine';
import { colors, spacing } from '@/theme';

const OP_LABEL: Record<string, string> = {
  'product.upsert': 'Produit',
  'category.upsert': 'Catégorie',
  'stock.movement': 'Mouvement de stock',
  'sale.create': 'Vente',
  'sale.mark_paid': 'Règlement',
  'sale.cancel': 'Annulation de vente',
};

const ERROR_LABEL: Record<string, string> = {
  DUPLICATE_SKU: 'Cette référence (SKU) existe déjà sur le serveur.',
  DUPLICATE_BARCODE: 'Ce code-barres est déjà utilisé par un autre produit.',
};

function describe(op: OutboxOp): string {
  const p = JSON.parse(op.payload);
  return p.name ?? p.reference ?? '';
}

export default function SyncScreen() {
  const { phase, online, pending, conflicts, lastSyncAt, lastError } = useSync();
  const { data: ops = [], refetch } = useLocal(['problem-ops', pending, conflicts], () => problemOps());
  const [busy, setBusy] = useState(false);

  const act = async (fn: () => Promise<void>) => {
    await fn();
    await refetch();
    SyncEngine.notifyLocalChange();
  };

  return (
    <Screen edges={['bottom']}>
      <Card style={{ gap: 6 }}>
        <Row style={{ justifyContent: 'space-between' }}>
          <T variant="h3">Réseau</T>
          <Badge label={online ? 'Connecté' : 'Hors ligne'} color={online ? colors.success : colors.warning} />
        </Row>
        <T muted>Opérations en attente : {pending}</T>
        <T muted>Conflits à traiter : {conflicts}</T>
        <T variant="small" muted>
          Dernière synchronisation : {lastSyncAt ? formatDateTime(lastSyncAt) : '—'}
        </T>
        {lastError && (
          <T variant="small" color={colors.warning}>
            {lastError}
          </T>
        )}
        <Button
          title="Synchroniser maintenant"
          icon="sync"
          loading={busy || phase === 'syncing'}
          onPress={async () => {
            setBusy(true);
            await SyncEngine.syncNow();
            setBusy(false);
            refetch();
          }}
        />
      </Card>

      <T variant="h3">Opérations à vérifier</T>
      {ops.length === 0 && <Empty icon="checkmark-done-outline" title="Rien à signaler" hint="Toutes vos opérations sont envoyées ou en file d’attente." />}
      {ops.map((op) => {
        const conflict = op.status === 'CONFLICT';
        return (
          <Card key={op.op_id} style={{ gap: spacing.sm }}>
            <Row style={{ justifyContent: 'space-between' }}>
              <T variant="h3">
                {OP_LABEL[op.type] ?? op.type} {describe(op)}
              </T>
              <Badge
                label={conflict ? 'Conflit' : op.retryable ? 'Nouvel essai prévu' : 'Refusée'}
                color={conflict || !op.retryable ? colors.danger : colors.warning}
              />
            </Row>
            <T variant="small" muted>
              {formatDateTime(op.created_at)} · {op.attempts} tentative(s)
            </T>
            <T variant="small" color={colors.textMuted}>
              {ERROR_LABEL[op.last_error ?? ''] ?? op.last_error}
            </T>
            {conflict ? (
              <View style={{ gap: spacing.sm }}>
                <T variant="small" muted>
                  Ce produit a été modifié sur un autre appareil. Quelle version garder ?
                </T>
                <Button title="Garder la version du serveur" kind="secondary" onPress={() => act(() => resolveKeepServer(op))} />
                <Button title="Garder ma version" kind="ghost" onPress={() => act(() => resolveKeepMine(op))} />
              </View>
            ) : (
              <Row>
                <Button title="Réessayer" kind="secondary" style={{ flex: 1 }} onPress={() => act(() => retryOp(op))} />
                {!op.retryable && (
                  <Button title="Retirer" kind="ghost" style={{ flex: 1 }} onPress={() => act(() => dismissOp(op))} />
                )}
              </Row>
            )}
          </Card>
        );
      })}
    </Screen>
  );
}
