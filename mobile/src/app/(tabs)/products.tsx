import { Ionicons } from '@expo/vector-icons';
import { router } from 'expo-router';
import { useMemo, useState } from 'react';
import { Alert, FlatList, Pressable, ScrollView, TextInput, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { SyncIndicator } from '@/components/SyncIndicator';
import { SyncTrack } from '@/components/SyncTrack';
import { StockPill } from '@/components/StockPill';
import { Chip, Empty, Row, T, Thumb } from '@/components/ui';
import { findProductByBarcode, listCategories, listProducts } from '@/db/repo';
import { useLocal, useScanner } from '@/lib/hooks';
import { formatFCFA } from '@/lib/util';
import { useCan, useSession } from '@/store/session';
import { colors, fonts, radius, spacing } from '@/theme';

type StockFilter = 'all' | 'low' | 'out' | 'archived';

export default function Products() {
  const storeId = useSession((s) => s.storeId)!;
  const canEdit = useCan('product.write');
  const [search, setSearch] = useState('');
  const [stock, setStock] = useState<StockFilter>('all');
  const [category, setCategory] = useState<string | null>(null);
  const { data: all = [] } = useLocal(['products', search, stock === 'archived'], () => listProducts(storeId, search, stock === 'archived'));
  const { data: categories = [] } = useLocal(['categories'], () => listCategories(storeId));

  const active = useMemo(() => all.filter((p) => !p.is_archived), [all]);
  const visible = useMemo(() => {
    let list = stock === 'archived' ? all.filter((p) => p.is_archived) : active;
    if (stock === 'low') list = list.filter((p) => p.quantity > 0 && p.quantity <= p.alert_threshold);
    if (stock === 'out') list = list.filter((p) => p.quantity <= 0);
    if (category) list = list.filter((p) => p.category_id === category);
    return list;
  }, [all, active, stock, category]);
  const stockValue = active.reduce((s, p) => s + Math.max(0, p.quantity) * p.purchase_price, 0);

  const scan = () => {
    useScanner.getState().request(async (code) => {
      const existing = await findProductByBarcode(storeId, code);
      if (existing) router.push(`/product/${existing.id}`);
      else if (canEdit) router.push(`/product/new?barcode=${encodeURIComponent(code)}`);
      else Alert.alert('Produit inconnu', `Aucun produit avec le code ${code}.`);
    });
    router.push('/scanner');
  };

  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: colors.background }} edges={['top']}>
      <View style={{ paddingHorizontal: spacing.page, paddingTop: spacing.sm, gap: spacing.lg }}>
        <Row style={{ justifyContent: 'space-between' }}>
          <T variant="h1">Produits</T>
          <SyncIndicator />
        </Row>
        <Row style={{ gap: 10 }}>
          <View style={styles.search}>
            <Ionicons name="search" size={20} color={colors.textMuted} />
            <TextInput
              value={search}
              onChangeText={setSearch}
              placeholder="Nom, référence ou code-barres"
              placeholderTextColor={colors.textMuted}
              selectionColor={colors.primaryText}
              accessibilityLabel="Rechercher un produit"
              style={{ flex: 1, color: colors.text, fontFamily: fonts.medium, fontSize: 15 }}
            />
          </View>
          <Pressable accessibilityRole="button" accessibilityLabel="Scanner un code-barres" onPress={scan} style={styles.scan}>
            <Ionicons name="scan" size={24} color={colors.onPrimary} />
          </Pressable>
        </Row>
      </View>

      <ScrollView horizontal showsHorizontalScrollIndicator={false} style={{ flexGrow: 0, marginTop: spacing.lg }} contentContainerStyle={{ paddingHorizontal: spacing.page, gap: spacing.sm }}>
        <Chip label="Tous" count={active.length} active={stock === 'all'} onPress={() => setStock('all')} />
        <Chip label="Stock bas" count={active.filter((p) => p.quantity > 0 && p.quantity <= p.alert_threshold).length} active={stock === 'low'} onPress={() => setStock('low')} />
        <Chip label="Rupture" count={active.filter((p) => p.quantity <= 0).length} active={stock === 'out'} onPress={() => setStock('out')} />
        <Chip label="Archivés" active={stock === 'archived'} onPress={() => setStock('archived')} />
      </ScrollView>
      {categories.length > 0 && (
        <ScrollView horizontal showsHorizontalScrollIndicator={false} style={{ flexGrow: 0, marginTop: spacing.sm }} contentContainerStyle={{ paddingHorizontal: spacing.page, gap: spacing.sm }}>
          {categories.map((c) => (
            <Chip key={c.id} label={c.name} active={category === c.id} onPress={() => setCategory(category === c.id ? null : c.id)} />
          ))}
        </ScrollView>
      )}

      <Row style={{ justifyContent: 'space-between', paddingHorizontal: spacing.page, marginTop: spacing.lg, marginBottom: spacing.sm }}>
        <T variant="small" muted>
          {visible.length} produit{visible.length > 1 ? 's' : ''}
        </T>
        {canEdit && stock !== 'archived' && (
          <T variant="small" muted>
            Valeur du stock : {formatFCFA(stockValue)}
          </T>
        )}
      </Row>

      <FlatList
        data={visible}
        keyExtractor={(p) => p.id}
        contentContainerStyle={{ paddingHorizontal: spacing.page, paddingBottom: canEdit ? 104 : 32 }}
        ListEmptyComponent={
          <Empty
            icon="cube-outline"
            title={search ? `Aucun produit « ${search} »` : stock === 'all' ? 'Aucun produit' : 'Aucun produit dans ce filtre'}
            hint={stock === 'all' ? 'Ajoutez un produit manuellement ou scannez son code-barres.' : undefined}
          />
        }
        renderItem={({ item: p, index }) => (
          <Pressable
            onPress={() => router.push(`/product/${p.id}`)}
            accessibilityRole="button"
            accessibilityLabel={`${p.name}, ${p.quantity} en stock`}
            style={({ pressed }) => [
              styles.row,
              index === 0 && { borderTopLeftRadius: radius.lg, borderTopRightRadius: radius.lg },
              index === visible.length - 1 && { borderBottomLeftRadius: radius.lg, borderBottomRightRadius: radius.lg },
              index > 0 && { borderTopWidth: 1, borderTopColor: colors.border },
              pressed && { backgroundColor: colors.surfaceAlt },
            ]}
          >
            <Thumb />
            <View style={{ flex: 1, gap: 3 }}>
              <T variant="h3" numberOfLines={1}>
                {p.name}
              </T>
              <T variant="small" muted numberOfLines={1}>
                {[p.sku, canEdit ? `Achat ${formatFCFA(p.purchase_price)}` : null, `Vente ${formatFCFA(p.sale_price)}`].filter(Boolean).join(' · ')}
              </T>
              {p.sync_status !== 'SYNCED' && <SyncTrack status={p.sync_status} compact />}
            </View>
            <View style={{ alignItems: 'flex-end', gap: 6 }}>
              <T variant="amount" style={{ fontSize: 18, lineHeight: 22 }}>
                {p.quantity}
              </T>
              <StockPill product={p} />
            </View>
          </Pressable>
        )}
      />

      {canEdit && (
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Ajouter un produit"
          onPress={() => router.push('/product/new')}
          style={({ pressed }) => [styles.fab, pressed && { backgroundColor: colors.primaryPressed }]}
        >
          <Ionicons name="add" size={22} color={colors.onPrimary} />
          <T variant="h3" color={colors.onPrimary}>
            Ajouter
          </T>
        </Pressable>
      )}
    </SafeAreaView>
  );
}

const styles = {
  search: {
    flex: 1, height: 52, flexDirection: 'row' as const, alignItems: 'center' as const, gap: 10, paddingHorizontal: 16,
    borderRadius: 26, backgroundColor: colors.surface, borderWidth: 1, borderColor: colors.borderStrong,
  },
  scan: { width: 52, height: 52, borderRadius: 14, backgroundColor: colors.primary, alignItems: 'center' as const, justifyContent: 'center' as const },
  row: { flexDirection: 'row' as const, alignItems: 'flex-start' as const, gap: 12, paddingVertical: 14, paddingHorizontal: 16, backgroundColor: colors.surface },
  fab: {
    position: 'absolute' as const, right: 16, bottom: 16, height: 56, paddingLeft: 16, paddingRight: 20, borderRadius: 16,
    flexDirection: 'row' as const, alignItems: 'center' as const, gap: 8, backgroundColor: colors.primary,
    elevation: 6, shadowColor: '#000', shadowOpacity: 0.4, shadowRadius: 12, shadowOffset: { width: 0, height: 6 },
  },
};
