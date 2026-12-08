import { router, useLocalSearchParams } from 'expo-router';
import { useEffect, useState } from 'react';
import { FlatList, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { SyncDot } from '@/components/SyncIndicator';
import { SaleStatusBadge } from '@/components/SaleStatusBadge';
import { Card, Chip, Empty, Row, T } from '@/components/ui';
import { listSales, type SaleFilter } from '@/db/repo';
import { useLocal } from '@/lib/hooks';
import { formatDateTime, formatFCFA } from '@/lib/util';
import { useSession } from '@/store/session';
import { colors, spacing } from '@/theme';

const FILTERS: { value: SaleFilter; label: string }[] = [
  { value: 'ALL', label: 'Toutes' },
  { value: 'UNPAID', label: 'Impayées' },
  { value: 'PAID', label: 'Payées' },
  { value: 'CANCELLED', label: 'Annulées' },
];

export default function Sales() {
  const storeId = useSession((s) => s.storeId)!;
  const params = useLocalSearchParams<{ filter?: SaleFilter }>();
  const [filter, setFilter] = useState<SaleFilter>(params.filter ?? 'ALL');
  // Lien depuis l'Accueil (« Impayés ») : applique le filtre demandé.
  useEffect(() => {
    if (params.filter && FILTERS.some((f) => f.value === params.filter)) setFilter(params.filter);
  }, [params.filter]);
  const { data: sales = [] } = useLocal(['sales', filter], () => listSales(storeId, filter));

  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: colors.background }} edges={['top']}>
      <View style={{ padding: spacing.lg, gap: spacing.md, flex: 1 }}>
        <T variant="h1">Ventes</T>
        <Row style={{ flexWrap: 'wrap' }}>
          {FILTERS.map((f) => (
            <Chip key={f.value} label={f.label} active={filter === f.value} onPress={() => setFilter(f.value)} />
          ))}
        </Row>
        <FlatList
          data={sales}
          keyExtractor={(s) => s.id}
          contentContainerStyle={{ gap: spacing.sm, paddingBottom: 40 }}
          ListEmptyComponent={<Empty icon="receipt-outline" title="Aucune vente" />}
          renderItem={({ item: s }) => (
            <Card onPress={() => router.push(`/sale/${s.id}`)} style={{ gap: 6 }}>
              <Row style={{ justifyContent: 'space-between' }}>
                <Row>
                  <T variant="h3">{s.reference}</T>
                  <SyncDot status={s.sync_status} />
                </Row>
                <T variant="h3">{formatFCFA(s.total_amount)}</T>
              </Row>
              <Row style={{ justifyContent: 'space-between' }}>
                <T variant="small" muted>
                  {formatDateTime(s.occurred_at)}
                </T>
                <SaleStatusBadge sale={s} />
              </Row>
              {s.warning && (
                <T variant="small" color={colors.warning}>
                  ⚠ {s.warning}
                </T>
              )}
            </Card>
          )}
        />
      </View>
    </SafeAreaView>
  );
}
