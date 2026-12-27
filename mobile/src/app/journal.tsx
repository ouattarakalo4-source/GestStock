import { Ionicons } from '@expo/vector-icons';
import { useInfiniteQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { ActivityIndicator, FlatList, ScrollView, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { fetchAuditPage, NetworkError, type AuditCategory, type AuditEntry } from '@/api/client';
import { Banner, Button, Chip, Empty, T, type IconName } from '@/components/ui';
import { useCan, useCurrentStore } from '@/store/session';
import { colors, radius, spacing } from '@/theme';

const FILTERS: { value: AuditCategory | null; label: string }[] = [
  { value: null, label: 'Tout' },
  { value: 'ventes', label: 'Ventes' },
  { value: 'stock', label: 'Stock' },
  { value: 'equipe', label: 'Équipe' },
  { value: 'compte', label: 'Compte' },
];

function iconFor(action: string): { icon: IconName; color: string } {
  if (action === 'sale.cancel') return { icon: 'close-circle-outline', color: colors.dangerText };
  if (action.startsWith('sale.')) return { icon: 'receipt-outline', color: colors.primaryText };
  if (action.startsWith('product.') || action.startsWith('stock.')) return { icon: 'cube-outline', color: colors.info };
  if (action.startsWith('member.')) return { icon: 'people-outline', color: colors.warning };
  return { icon: 'person-circle-outline', color: colors.textMuted };
}

const dayLabel = (d: Date) => d.toLocaleDateString('fr-FR', { weekday: 'long', day: 'numeric', month: 'long' });
const time = (d: Date) => d.toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' });

type RowItem = { kind: 'day'; key: string; label: string } | { kind: 'entry'; key: string; e: AuditEntry };

/** Journal des actions de la boutique (propriétaire) : qui a fait quoi, quand. En ligne. */
export default function Journal() {
  const insets = useSafeAreaInsets();
  const store = useCurrentStore();
  const allowed = useCan('audit.read');
  const [category, setCategory] = useState<AuditCategory | null>(null);
  const q = useInfiniteQuery({
    queryKey: ['audit', store?.id, category],
    queryFn: ({ pageParam }) => fetchAuditPage(store!.id, category, pageParam),
    initialPageParam: null as string | null,
    getNextPageParam: (last) => last.next_before,
    enabled: !!store && allowed,
    retry: false,
  });

  if (!allowed) {
    return <Empty icon="lock-closed-outline" title="Réservé au propriétaire" hint="Seul le propriétaire consulte le journal des actions." />;
  }

  const rows: RowItem[] = [];
  let lastDay = '';
  for (const e of q.data?.pages.flatMap((p) => p.items) ?? []) {
    const d = new Date(e.created_at);
    const key = d.toDateString();
    if (key !== lastDay) {
      rows.push({ kind: 'day', key: `d-${key}`, label: dayLabel(d) });
      lastDay = key;
    }
    rows.push({ kind: 'entry', key: e.id, e });
  }

  return (
    <View style={{ flex: 1, backgroundColor: colors.background }}>
      <ScrollView horizontal showsHorizontalScrollIndicator={false} style={{ flexGrow: 0 }} contentContainerStyle={{ gap: 8, padding: spacing.lg, paddingBottom: 8 }}>
        {FILTERS.map((f) => (
          <Chip key={f.label} label={f.label} active={category === f.value} onPress={() => setCategory(f.value)} />
        ))}
      </ScrollView>
      {q.isLoading ? (
        <ActivityIndicator color={colors.primaryText} style={{ marginTop: spacing.xl }} />
      ) : q.error ? (
        <View style={{ padding: spacing.lg }}>
          <Banner
            tone="danger"
            title="Journal indisponible"
            message={q.error instanceof NetworkError ? 'Connexion Internet requise pour consulter le journal.' : (q.error as Error).message}
            action={<Button title="Réessayer" kind="secondary" size="md" onPress={() => void q.refetch()} />}
          />
        </View>
      ) : (
        <FlatList
          data={rows}
          keyExtractor={(r) => r.key}
          contentContainerStyle={{ paddingHorizontal: spacing.lg, paddingBottom: insets.bottom + 48 }}
          onEndReached={() => q.hasNextPage && !q.isFetchingNextPage && void q.fetchNextPage()}
          onEndReachedThreshold={0.4}
          ListEmptyComponent={<Empty icon="list-outline" title="Aucune action" hint="Les ventes, annulations, mouvements de stock et changements d’équipe s’afficheront ici." />}
          ListFooterComponent={q.isFetchingNextPage ? <ActivityIndicator color={colors.primaryText} style={{ margin: spacing.lg }} /> : undefined}
          renderItem={({ item }) => {
            if (item.kind === 'day') {
              return (
                <T variant="label" muted style={{ marginTop: spacing.lg, marginBottom: 6, textTransform: 'capitalize' }}>
                  {item.label}
                </T>
              );
            }
            const { icon, color } = iconFor(item.e.action);
            return (
              <View style={{ flexDirection: 'row', gap: 12, padding: 12, marginBottom: 6, borderRadius: radius.md, backgroundColor: colors.surface }}>
                <Ionicons name={icon} size={22} color={color} style={{ marginTop: 2 }} />
                <View style={{ flex: 1, gap: 2 }}>
                  <T variant="h3">{item.e.label}</T>
                  {item.e.detail ? (
                    <T variant="small" numberOfLines={2}>
                      {item.e.detail}
                    </T>
                  ) : null}
                  <T variant="tiny" muted>
                    {item.e.actor} · {time(new Date(item.e.created_at))}
                  </T>
                </View>
              </View>
            );
          }}
        />
      )}
    </View>
  );
}
