import { Ionicons } from '@expo/vector-icons';
import { router } from 'expo-router';
import { useState } from 'react';
import { View } from 'react-native';

import { ServerSetting } from '@/components/ServerSetting';
import { SyncTrack } from '@/components/SyncTrack';
import { Banner, Button, Card, Group, Pill, Row, Screen, SectionTitle, T } from '@/components/ui';
import { dismissOp, pendingOps, problemOps, retryOp, type OutboxOp } from '@/db/repo';
import { useLocal } from '@/lib/hooks';
import { describeOp, ERROR_LABEL, OP_ICON } from '@/lib/ops';
import { formatDateTime } from '@/lib/util';
import { SyncEngine, useSync } from '@/sync/SyncEngine';
import { colors, spacing, tints } from '@/theme';

function ago(iso: string | null) {
  if (!iso) return 'jamais';
  const min = Math.round((Date.now() - new Date(iso).getTime()) / 60000);
  if (min < 1) return 'à l’instant';
  if (min < 60) return `il y a ${min} min`;
  return formatDateTime(iso);
}

function OpRow({ op, right }: { op: OutboxOp; right?: React.ReactNode }) {
  const d = describeOp(op);
  return (
    <Row style={{ gap: 12, padding: 14, alignItems: 'flex-start' }}>
      <View style={{ width: 36, height: 36, borderRadius: 10, backgroundColor: colors.surfaceAlt, alignItems: 'center', justifyContent: 'center' }}>
        <Ionicons name={OP_ICON[op.type] ?? 'ellipse-outline'} size={18} color={colors.text} />
      </View>
      <View style={{ flex: 1, gap: 2 }}>
        <T variant="h3" style={{ fontSize: 14 }}>
          {d.title}
        </T>
        <T variant="tiny" muted>
          {formatDateTime(op.created_at)}
          {d.detail ? ` · ${d.detail}` : ''}
        </T>
        {op.last_error && op.status !== 'PENDING' ? (
          <T variant="small" color={colors.dangerText}>
            {ERROR_LABEL[op.last_error] ?? op.last_error}
          </T>
        ) : null}
      </View>
      {right}
    </Row>
  );
}

export default function SyncScreen() {
  const { phase, online, pending, conflicts, failed, lastSyncAt, lastError } = useSync();
  const { data: problems = [], refetch } = useLocal(['problem-ops', pending, conflicts, failed], () => problemOps());
  const { data: queue = [], refetch: refetchQueue } = useLocal(['pending-ops', pending], () => pendingOps(30));
  const [busy, setBusy] = useState(false);
  const conflictOps = problems.filter((o) => o.status === 'CONFLICT');
  const failedOps = problems.filter((o) => o.status === 'FAILED');

  const act = async (fn: () => Promise<void>) => {
    await fn();
    await Promise.all([refetch(), refetchQueue()]);
    SyncEngine.notifyLocalChange();
  };

  return (
    <Screen edges={['bottom']}>
      <Card style={{ gap: 16, padding: 20 }}>
        <Row style={{ gap: 12 }}>
          <View style={{ width: 44, height: 44, borderRadius: 14, alignItems: 'center', justifyContent: 'center', backgroundColor: online ? tints.success : tints.neutral }}>
            <Ionicons name={online ? 'cloud-done-outline' : 'cloud-offline-outline'} size={22} color={online ? colors.success : colors.textMuted} />
          </View>
          <View style={{ flex: 1 }}>
            <T variant="h3" style={{ fontSize: 16 }}>
              {online ? 'En ligne' : 'Hors ligne'}
            </T>
            <T variant="small" muted>
              {online ? `Dernier envoi réussi ${ago(lastSyncAt)}` : 'Vous pouvez continuer à vendre normalement.'}
            </T>
          </View>
        </Row>
        <View style={{ height: 1, backgroundColor: colors.border }} />
        <SyncTrack status={pending > 0 ? 'PENDING' : 'SYNCED'} />
        <Row style={{ justifyContent: 'space-around' }}>
          <View style={{ alignItems: 'center' }}>
            <T variant="amount" color={colors.warning}>
              {pending}
            </T>
            <T variant="tiny" muted>
              à envoyer
            </T>
          </View>
          <View style={{ alignItems: 'center' }}>
            <T variant="amount" color={conflicts + failed ? colors.dangerText : colors.success}>
              {conflicts + failed}
            </T>
            <T variant="tiny" muted>
              à vérifier
            </T>
          </View>
        </Row>
        {lastError && online ? <T variant="small" color={colors.warning}>{lastError}</T> : null}
        <Button
          title={online ? 'Synchroniser maintenant' : 'Réessayer la connexion'}
          icon="sync"
          loading={busy || phase === 'syncing'}
          onPress={async () => {
            setBusy(true);
            await SyncEngine.syncNow();
            setBusy(false);
            refetch();
            refetchQueue();
          }}
        />
      </Card>

      {!online && (
        <Banner
          tone="info"
          title="Rien n’est perdu"
          message={`${pending} opération${pending > 1 ? 's restent' : ' reste'} sur ce téléphone et partiront seules, dans l’ordre, au retour du réseau. Ne désinstallez pas l’application d’ici là.`}
        />
      )}

      {conflictOps.length > 0 && (
        <View style={{ gap: 8 }}>
          <SectionTitle right={<Pill label={String(conflictOps.length)} tone="danger" dot={false} />}>Conflits à résoudre</SectionTitle>
          <Group>
            {conflictOps.map((op) => (
              <OpRow key={op.op_id} op={op} right={<Button title="Résoudre" size="md" kind="secondary" onPress={() => router.push(`/conflict/${op.op_id}`)} />} />
            ))}
          </Group>
        </View>
      )}

      {failedOps.length > 0 && (
        <View style={{ gap: 8 }}>
          <SectionTitle right={<Pill label={String(failedOps.length)} tone="danger" dot={false} />}>Échecs d’envoi</SectionTitle>
          <Group>
            {failedOps.map((op) => (
              <View key={op.op_id}>
                <OpRow op={op} />
                <Row style={{ paddingHorizontal: 14, paddingBottom: 14 }}>
                  <Button title="Réessayer" size="md" kind="secondary" style={{ flex: 1 }} onPress={() => act(() => retryOp(op))} />
                  {!op.retryable && <Button title="Retirer de la file" size="md" kind="ghost" style={{ flex: 1 }} onPress={() => act(() => dismissOp(op))} />}
                </Row>
              </View>
            ))}
          </Group>
          <T variant="tiny" muted>
            « Retirer de la file » n’efface pas la donnée sur ce téléphone : elle ne sera simplement plus envoyée.
          </T>
        </View>
      )}

      <View style={{ gap: 8 }}>
        <SectionTitle right={<Pill label={String(pending)} tone="warning" dot={false} />}>En attente d’envoi</SectionTitle>
        {queue.length === 0 ? (
          <T muted>Tout est envoyé.</T>
        ) : (
          <Group>
            {queue.map((op) => (
              <OpRow key={op.op_id} op={op} right={<Ionicons name={op.status === 'SYNCING' ? 'cloud-upload-outline' : 'time-outline'} size={18} color={colors.textMuted} />} />
            ))}
          </Group>
        )}
      </View>

      <Card style={{ gap: 14 }}>
        <SectionTitle>Où sont vos données ?</SectionTitle>
        <View style={{ gap: 4 }}>
          <SyncTrack status="PENDING" compact />
          <T variant="small" muted>
            Dans la file d’envoi de ce téléphone. Elle part automatiquement dès que le réseau revient.
          </T>
        </View>
        <View style={{ gap: 4 }}>
          <SyncTrack status="SYNCED" compact />
          <T variant="small" muted>
            Reçue et validée par le serveur. Visible sur tous les appareils.
          </T>
        </View>
        <View style={{ gap: 4 }}>
          <SyncTrack status="CONFLICT" compact />
          <T variant="small" muted>
            Modifiée à deux endroits : c’est vous qui choisissez la version à garder. Rien n’est écrasé sans votre accord.
          </T>
        </View>
      </Card>
      <View style={{ height: spacing.sm }} />
      {/* Version de test : changer l'adresse du serveur sans se déconnecter (IP du PC changée). */}
      <ServerSetting onChange={() => SyncEngine.trigger('server-changed')} />
    </Screen>
  );
}
