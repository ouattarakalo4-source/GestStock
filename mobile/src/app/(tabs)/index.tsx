import { router } from 'expo-router';
import { View } from 'react-native';

import { StoreSwitcher } from '@/components/StoreSwitcher';
import { SyncIndicator } from '@/components/SyncIndicator';
import { Badge, Button, Card, Row, Screen, Stat, T } from '@/components/ui';
import { dashboardStats } from '@/db/repo';
import { useLocal } from '@/lib/hooks';
import { formatFCFA } from '@/lib/util';
import { useCan, useSession } from '@/store/session';
import { colors, radius, spacing } from '@/theme';

export default function Dashboard() {
  const storeId = useSession((s) => s.storeId)!;
  const name = useSession((s) => s.me?.user.display_name);
  const canSell = useCan('sale.create');
  const canReports = useCan('reports.read');
  const { data } = useLocal(['dashboard'], () => dashboardStats(storeId));
  const max = Math.max(1, ...(data?.last7.map((d) => d.amount) ?? [1]));

  return (
    <Screen>
      <Row style={{ justifyContent: 'space-between' }}>
        <StoreSwitcher />
        <SyncIndicator />
      </Row>
      <T variant="h1">Bonjour {name?.split(' ')[0]} 👋</T>

      {canSell && <Button title="Nouvelle vente" icon="cart" onPress={() => router.push('/caisse')} />}

      <Card style={{ gap: 4 }}>
        <T variant="small" muted>
          Ventes du jour · {data?.todayCount ?? 0} vente(s)
        </T>
        <T variant="amount">{formatFCFA(data?.todayAmount ?? 0)}</T>
        <Row>
          <Badge label={`Payé ${formatFCFA(data?.paidAmount ?? 0)}`} color={colors.success} />
        </Row>
      </Card>

      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.md }}>
        <Stat icon="cube-outline" label="Produits" value={String(data?.productsCount ?? 0)} />
        <Stat icon="wallet-outline" label="Impayés" value={formatFCFA(data?.unpaidAmount ?? 0)} color={colors.warning} />
        <Stat icon="alert-circle-outline" label="Ruptures" value={String(data?.outOfStock ?? 0)} color={colors.danger} />
        <Stat icon="trending-down-outline" label="Stock faible" value={String(data?.lowStock ?? 0)} color={colors.warning} />
      </View>

      <Card style={{ gap: 4 }}>
        <T variant="small" muted>
          Valeur du stock (prix d'achat)
        </T>
        <T variant="h2">{formatFCFA(data?.stockValue ?? 0)}</T>
      </Card>

      <Card style={{ gap: spacing.md }}>
        <T variant="h3">Ventes des 7 derniers jours</T>
        <View style={{ flexDirection: 'row', alignItems: 'flex-end', height: 120, gap: 8 }}>
          {data?.last7.map((d, i) => (
            <View key={i} style={{ flex: 1, alignItems: 'center', gap: 4 }}>
              <View
                accessibilityLabel={`${d.day} : ${formatFCFA(d.amount)}`}
                style={{
                  width: '100%',
                  height: Math.max(4, (d.amount / max) * 96),
                  backgroundColor: i === 6 ? colors.primary : colors.accent,
                  borderRadius: radius.sm,
                }}
              />
              <T variant="small" muted>
                {d.day}
              </T>
            </View>
          ))}
        </View>
      </Card>

      {!!data?.top.length && (
        <Card style={{ gap: spacing.sm }}>
          <Row style={{ justifyContent: 'space-between' }}>
            <T variant="h3">Produits les plus vendus (30 j)</T>
            {canReports && (
              <T variant="small" color={colors.primary} onPress={() => router.push('/top-products')}>
                Voir tout
              </T>
            )}
          </Row>
          {data.top.map((p, i) => (
            <Row key={i} style={{ justifyContent: 'space-between' }}>
              <T numberOfLines={1} style={{ flex: 1 }}>
                {i + 1}. {p.name}
              </T>
              <T muted>{p.quantity} vendus</T>
            </Row>
          ))}
        </Card>
      )}

      {!!data?.alerts.length && (
        <Card style={{ gap: spacing.sm }}>
          <T variant="h3">À réapprovisionner</T>
          {data.alerts.map((p) => (
            <Row key={p.id} style={{ justifyContent: 'space-between' }}>
              <T numberOfLines={1} style={{ flex: 1 }}>
                {p.name}
              </T>
              <Badge
                label={p.quantity <= 0 ? 'Rupture' : `${p.quantity} restant(s)`}
                color={p.quantity <= 0 ? colors.danger : colors.warning}
              />
            </Row>
          ))}
        </Card>
      )}
    </Screen>
  );
}
