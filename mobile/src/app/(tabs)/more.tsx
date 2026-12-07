import { Ionicons } from '@expo/vector-icons';
import { router } from 'expo-router';
import { Alert, Pressable } from 'react-native';

import { StoreSwitcher } from '@/components/StoreSwitcher';
import { SyncIndicator } from '@/components/SyncIndicator';
import { Card, Row, Screen, T, type IconName } from '@/components/ui';
import { outboxCounts } from '@/db/repo';
import { formatDateTime } from '@/lib/util';
import { useCan, useCurrentStore, useSession } from '@/store/session';
import { SyncEngine, useSync } from '@/sync/SyncEngine';
import { colors, spacing } from '@/theme';

const ROLE_LABEL = { OWNER: 'Propriétaire', MANAGER: 'Gérant', CASHIER: 'Vendeur' } as const;

function Item({ icon, label, onPress, color }: { icon: IconName; label: string; onPress: () => void; color?: string }) {
  return (
    <Pressable onPress={onPress} style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.md, paddingVertical: spacing.md }}>
      <Ionicons name={icon} size={22} color={color ?? colors.text} />
      <T style={{ flex: 1 }} color={color}>
        {label}
      </T>
      <Ionicons name="chevron-forward" size={18} color={colors.textMuted} />
    </Pressable>
  );
}

export default function More() {
  const me = useSession((s) => s.me);
  const store = useCurrentStore();
  const lastSyncAt = useSync((s) => s.lastSyncAt);
  const canReports = useCan('reports.read');

  const signOut = async () => {
    const c = await outboxCounts();
    const pending = c.PENDING + c.SYNCING + c.FAILED + c.CONFLICT;
    Alert.alert(
      'Se déconnecter',
      pending
        ? `Attention : ${pending} opération(s) ne sont pas encore synchronisées et seront perdues. Synchronisez d’abord.`
        : 'Les données locales seront effacées de ce téléphone.',
      [
        { text: 'Annuler', style: 'cancel' },
        { text: 'Se déconnecter', style: 'destructive', onPress: () => useSession.getState().signOut() },
      ],
    );
  };

  return (
    <Screen>
      <Row style={{ justifyContent: 'space-between' }}>
        <T variant="h1">Plus</T>
        <SyncIndicator />
      </Row>
      <Card style={{ gap: 6 }}>
        <T variant="h3">{me?.user.display_name}</T>
        <T muted>
          {me?.organization_name} · {store ? ROLE_LABEL[store.role] : ''}
        </T>
        <T variant="small" muted>
          Forfait : {me?.plan.name} ({me?.plan.max_stores} boutique(s))
        </T>
      </Card>
      <Card>
        <StoreSwitcher />
        {store?.role === 'OWNER' && (
          <Item icon="add-circle-outline" label="Ajouter une boutique" onPress={() => router.push('/store-new')} />
        )}
      </Card>
      {canReports && (
        <Card>
          <Item icon="trophy-outline" label="Meilleures ventes (mois, année)" onPress={() => router.push('/top-products')} />
        </Card>
      )}
      <Card>
        <Item icon="sync-outline" label="Synchroniser maintenant" onPress={() => SyncEngine.syncNow()} />
        <Item icon="list-outline" label="État de la synchronisation" onPress={() => router.push('/sync')} />
        <T variant="small" muted>
          Dernière synchronisation : {lastSyncAt ? formatDateTime(lastSyncAt) : '—'}
        </T>
      </Card>
      <Card>
        <Item icon="log-out-outline" label="Se déconnecter" onPress={signOut} color={colors.danger} />
      </Card>
    </Screen>
  );
}
