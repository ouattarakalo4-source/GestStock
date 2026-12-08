import { Ionicons } from '@expo/vector-icons';
import { router, useLocalSearchParams } from 'expo-router';
import { useEffect, useMemo, useState } from 'react';
import { Pressable, ScrollView, SectionList, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { SaleStatusBadge } from '@/components/SaleStatusBadge';
import { SyncIndicator } from '@/components/SyncIndicator';
import { SyncTrack } from '@/components/SyncTrack';
import { Amount, Card, Chip, Empty, Row, Segmented, T } from '@/components/ui';
import { listSales, type SaleFilter, type SaleRow } from '@/db/repo';
import { useLocal } from '@/lib/hooks';
import { useSession } from '@/store/session';
import { colors, radius, spacing } from '@/theme';

type Period = 'today' | 'week' | 'month' | 'all';
const DAY = 86_400_000;

function rangeOf(p: Period) {
  const t = new Date();
  const today = new Date(t.getFullYear(), t.getMonth(), t.getDate());
  const to = new Date(today.getTime() + DAY).toISOString();
  if (p === 'today') return { from: today.toISOString(), to };
  if (p === 'week') return { from: new Date(today.getTime() - 6 * DAY).toISOString(), to };
  if (p === 'month') return { from: new Date(today.getFullYear(), today.getMonth(), 1).toISOString(), to };
  return undefined;
}

const dayLabel = (iso: string) => {
  const d = new Date(iso);
  const t = new Date();
  const key = (x: Date) => `${x.getFullYear()}-${x.getMonth()}-${x.getDate()}`;
  if (key(d) === key(t)) return 'Aujourd’hui';
  if (key(d) === key(new Date(t.getTime() - DAY))) return 'Hier';
  return d.toLocaleDateString('fr-FR', { weekday: 'long', day: 'numeric', month: 'long' });
};
const time = (iso: string) => {
  const d = new Date(iso);
  return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
};

const FILTERS: { value: SaleFilter; label: string; test: (s: SaleRow) => boolean }[] = [
  { value: 'ALL', label: 'Toutes', test: () => true },
  { value: 'PAID', label: 'Payées', test: (s) => s.status === 'VALIDATED' && s.payment_status === 'PAID' },
  { value: 'UNPAID', label: 'Impayées', test: (s) => s.status === 'VALIDATED' && s.payment_status === 'UNPAID' },
  { value: 'PENDING', label: 'En attente d’envoi', test: (s) => s.sync_status !== 'SYNCED' },
  { value: 'CANCELLED', label: 'Annulées', test: (s) => s.status === 'CANCELLED' },
];

export default function Sales() {
  const storeId = useSession((s) => s.storeId)!;
  const params = useLocalSearchParams<{ filter?: SaleFilter }>();
  const [filter, setFilter] = useState<SaleFilter>(params.filter ?? 'ALL');
  // Les impayés se regardent toutes dates confondues ; le reste, aujourd'hui par défaut.
  const [period, setPeriod] = useState<Period>(params.filter === 'UNPAID' ? 'all' : 'today');
  // Lien depuis l'Accueil (« Impayés ») : applique le filtre demandé.
  useEffect(() => {
    if (params.filter && FILTERS.some((f) => f.value === params.filter)) {
      setFilter(params.filter);
      if (params.filter === 'UNPAID') setPeriod('all');
    }
  }, [params.filter]);

  const range = useMemo(() => rangeOf(period), [period]);
  const { data: all = [] } = useLocal(['sales', period, range?.from ?? ''], () => listSales(storeId, 'ALL', 500, range));
  const test = FILTERS.find((f) => f.value === filter)!.test;
  const shown = all.filter(test);
  const valid = all.filter((s) => s.status === 'VALIDATED');
  const paid = valid.filter((s) => s.payment_status === 'PAID').reduce((n, s) => n + s.total_amount, 0);
  const unpaid = valid.filter((s) => s.payment_status === 'UNPAID').reduce((n, s) => n + s.total_amount, 0);

  const sections = useMemo(() => {
    const out: { title: string; data: SaleRow[] }[] = [];
    for (const s of shown) {
      const title = dayLabel(s.occurred_at);
      const last = out[out.length - 1];
      if (last && last.title === title) last.data.push(s);
      else out.push({ title, data: [s] });
    }
    return out;
  }, [shown]);

  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: colors.background }} edges={['top']}>
      <SectionList
        sections={sections}
        keyExtractor={(s) => s.id}
        stickySectionHeadersEnabled={false}
        contentContainerStyle={{ paddingHorizontal: spacing.page, paddingBottom: 32 }}
        ListHeaderComponent={
          <View style={{ gap: spacing.lg, paddingTop: spacing.sm, marginBottom: spacing.sm }}>
            <Row style={{ justifyContent: 'space-between' }}>
              <T variant="h1">Ventes</T>
              <SyncIndicator />
            </Row>
            <Segmented<Period>
              value={period}
              onChange={setPeriod}
              options={[
                { value: 'today', label: 'Aujourd’hui' },
                { value: 'week', label: '7 jours' },
                { value: 'month', label: 'Mois' },
                { value: 'all', label: 'Tout' },
              ]}
            />
            <ScrollView horizontal showsHorizontalScrollIndicator={false} style={{ marginHorizontal: -spacing.page }} contentContainerStyle={{ paddingHorizontal: spacing.page, gap: spacing.sm }}>
              {FILTERS.map((f) => (
                <Chip key={f.value} label={f.label} count={all.filter(f.test).length} active={filter === f.value} onPress={() => setFilter(f.value)} />
              ))}
            </ScrollView>
            <View style={{ flexDirection: 'row', gap: spacing.sm }}>
              {[
                ['Encaissé', paid, colors.text],
                ['Impayé', unpaid, colors.warning],
              ].map(([label, value, color]) => (
                <Card key={label as string} style={{ flex: 1, padding: 12, gap: 4 }}>
                  <T variant="tiny" muted>
                    {label as string}
                  </T>
                  <Amount value={value as number} size="sm" color={color as string} />
                </Card>
              ))}
              <Card style={{ flex: 0.6, padding: 12, gap: 4 }}>
                <T variant="tiny" muted>
                  Ventes
                </T>
                <T variant="amount" style={{ fontSize: 16, lineHeight: 20 }}>
                  {valid.length}
                </T>
              </Card>
            </View>
          </View>
        }
        renderSectionHeader={({ section }) => (
          <T variant="label" muted style={{ marginTop: spacing.lg, marginBottom: 8, textTransform: 'none' }}>
            {section.title}
          </T>
        )}
        renderItem={({ item: s, index, section }) => (
          <Pressable
            onPress={() => router.push(`/sale/${s.id}`)}
            accessibilityRole="button"
            accessibilityLabel={`Vente ${s.reference}`}
            style={({ pressed }) => [
              {
                flexDirection: 'row',
                alignItems: 'center',
                gap: 12,
                padding: 14,
                backgroundColor: pressed ? colors.surfaceAlt : colors.surface,
              },
              index === 0 && { borderTopLeftRadius: radius.lg, borderTopRightRadius: radius.lg },
              index === section.data.length - 1 && { borderBottomLeftRadius: radius.lg, borderBottomRightRadius: radius.lg },
              index > 0 && { borderTopWidth: 1, borderTopColor: colors.border },
            ]}
          >
            <View style={{ width: 40, height: 40, borderRadius: 12, backgroundColor: colors.surfaceAlt, alignItems: 'center', justifyContent: 'center' }}>
              <Ionicons name="receipt-outline" size={20} color={colors.text} />
            </View>
            <View style={{ flex: 1, gap: 4 }}>
              <T variant="h3">Vente n° {s.reference}</T>
              {s.sync_status !== 'SYNCED' ? (
                <SyncTrack status={s.sync_status} compact />
              ) : (
                <T variant="small" muted>
                  {s.articles} article{s.articles > 1 ? 's' : ''} · {time(s.occurred_at)}
                </T>
              )}
              {s.warning ? (
                <T variant="tiny" color={colors.warning}>
                  {s.warning}
                </T>
              ) : null}
            </View>
            <View style={{ alignItems: 'flex-end', gap: 6 }}>
              <Amount value={s.total_amount} size="sm" strike={s.status === 'CANCELLED'} color={s.status === 'CANCELLED' ? colors.textMuted : colors.text} />
              <SaleStatusBadge sale={s} />
            </View>
          </Pressable>
        )}
        ListEmptyComponent={
          <Empty
            icon="receipt-outline"
            title={filter === 'UNPAID' ? 'Aucune vente impayée' : 'Aucune vente'}
            hint={filter === 'UNPAID' ? 'Les ventes marquées impayées apparaissent ici jusqu’à leur encaissement.' : 'Changez de période ou de filtre.'}
          />
        }
      />
    </SafeAreaView>
  );
}
