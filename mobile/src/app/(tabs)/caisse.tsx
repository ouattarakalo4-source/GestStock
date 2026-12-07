import { Ionicons } from '@expo/vector-icons';
import { router } from 'expo-router';
import { useMemo, useState } from 'react';
import { FlatList, Modal, Pressable, ScrollView, Text, TextInput, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { SyncIndicator } from '@/components/SyncIndicator';
import { Amount, Banner, Button, Chip, Empty, LinkText, Pill, Row, Stepper, T, Thumb } from '@/components/ui';
import { findProductByBarcode, listCategories, listProducts, type Product } from '@/db/repo';
import { useLocal, useScanner } from '@/lib/hooks';
import { cartCount, cartTotal, useCart } from '@/store/cart';
import { useCan, useSession } from '@/store/session';
import { colors, font, fonts, radius, spacing } from '@/theme';

/** Écran Vente : toucher un produit l'ajoute au panier, le panier reste visible en bas. */
export default function Vente() {
  const storeId = useSession((s) => s.storeId);
  const canCreateProduct = useCan('product.write');
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState<string | null>(null);
  const [unknownCode, setUnknownCode] = useState<string | null>(null);
  const [shortage, setShortage] = useState<{ product: Product; wanted: number } | null>(null);
  const { lines, add } = useCart();
  const { data: products = [] } = useLocal(['pos-products', search], () => listProducts(storeId!, search));
  const { data: categories = [] } = useLocal(['categories'], () => listCategories(storeId!));

  const visible = useMemo(() => (category ? products.filter((p) => p.category_id === category) : products), [products, category]);
  const inCart = (id: string) => lines.find((l) => l.product.id === id)?.quantity ?? 0;
  const total = cartTotal(lines);
  const count = cartCount(lines);

  /** Ajoute une unité ; au-delà du stock connu de ce téléphone, demande d'abord. */
  const tryAdd = (p: Product) => {
    const wanted = inCart(p.id) + 1;
    if (wanted > p.quantity) setShortage({ product: p, wanted });
    else add(p);
  };

  const scan = () => {
    useScanner.getState().request(async (code) => {
      const p = await findProductByBarcode(storeId!, code);
      if (p) {
        setUnknownCode(null);
        tryAdd(p);
      } else setUnknownCode(code);
    });
    router.push('/scanner');
  };

  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: colors.background }} edges={['top']}>
      <View style={{ paddingHorizontal: spacing.page, paddingTop: spacing.sm, gap: spacing.lg }}>
        <Row style={{ justifyContent: 'space-between', gap: spacing.md }}>
          <T variant="h1">Vente</T>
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
              returnKeyType="search"
              style={{ flex: 1, color: colors.text, fontFamily: fonts.medium, fontSize: 15 }}
            />
            {search ? (
              <Pressable accessibilityLabel="Effacer la recherche" onPress={() => setSearch('')} hitSlop={10}>
                <Ionicons name="close" size={20} color={colors.textMuted} />
              </Pressable>
            ) : null}
          </View>
          <Pressable accessibilityRole="button" accessibilityLabel="Scanner un code-barres" onPress={scan} style={styles.scan}>
            <Ionicons name="scan" size={24} color={colors.onPrimary} />
          </Pressable>
        </Row>
      </View>

      {categories.length > 0 && (
        <ScrollView
          horizontal
          showsHorizontalScrollIndicator={false}
          style={{ flexGrow: 0, marginTop: spacing.lg }}
          contentContainerStyle={{ paddingHorizontal: spacing.page, gap: spacing.sm }}
        >
          <Chip label="Tout" count={products.length} active={!category} onPress={() => setCategory(null)} />
          {categories.map((c) => (
            <Chip
              key={c.id}
              label={c.name}
              count={products.filter((p) => p.category_id === c.id).length}
              active={category === c.id}
              onPress={() => setCategory(category === c.id ? null : c.id)}
            />
          ))}
        </ScrollView>
      )}

      {unknownCode && (
        <View style={{ paddingHorizontal: spacing.page, marginTop: spacing.lg }}>
          <Banner
            tone="info"
            title="Code-barres inconnu"
            message={`Le code ${unknownCode} n’est associé à aucun produit de cette boutique.`}
            action={
              canCreateProduct ? (
                <LinkText onPress={() => router.push(`/product/new?barcode=${encodeURIComponent(unknownCode)}`)}>Créer ce produit</LinkText>
              ) : undefined
            }
          />
        </View>
      )}

      <FlatList
        data={visible}
        keyExtractor={(p) => p.id}
        style={{ marginTop: spacing.lg }}
        contentContainerStyle={{ paddingHorizontal: spacing.page, paddingBottom: count ? 104 : 32 }}
        keyboardShouldPersistTaps="handled"
        renderItem={({ item, index }) => {
          const q = inCart(item.id);
          const out = item.quantity <= 0;
          const low = !out && item.quantity <= item.alert_threshold;
          const first = index === 0;
          const last = index === visible.length - 1;
          return (
            <Pressable
              onPress={() => tryAdd(item)}
              accessibilityRole="button"
              accessibilityLabel={`Ajouter ${item.name} au panier`}
              style={({ pressed }) => [
                styles.row,
                first && { borderTopLeftRadius: radius.lg, borderTopRightRadius: radius.lg },
                last && { borderBottomLeftRadius: radius.lg, borderBottomRightRadius: radius.lg },
                !first && { borderTopWidth: 1, borderTopColor: colors.border },
                q > 0 && { backgroundColor: colors.primarySoft },
                pressed && { backgroundColor: colors.surfaceAlt },
              ]}
            >
              <Thumb />
              <View style={{ flex: 1, gap: 2 }}>
                <T variant="h3" numberOfLines={1}>
                  {item.name}
                </T>
                <Row style={{ gap: 8 }}>
                  <Amount value={item.sale_price} size="sm" />
                  <T variant="small" color={out ? colors.dangerText : low ? colors.warning : colors.textMuted}>
                    {out ? 'Plus en stock' : `${item.quantity} en stock`}
                  </T>
                </Row>
              </View>
              {q > 0 ? (
                <Stepper value={q} label={item.name} onMinus={() => add(item, -1)} onPlus={() => tryAdd(item)} />
              ) : out ? (
                <Pill label="Rupture" tone="danger" />
              ) : (
                <View style={styles.add}>
                  <Ionicons name="add" size={22} color={colors.primaryText} />
                </View>
              )}
            </Pressable>
          );
        }}
        ListEmptyComponent={
          search ? (
            <Empty
              icon="search"
              title={`Aucun produit « ${search} »`}
              hint="Vérifiez l’orthographe, ou créez le produit pour le vendre tout de suite."
              action={
                canCreateProduct ? <Button title="Créer ce produit" icon="add" onPress={() => router.push('/product/new')} /> : undefined
              }
            />
          ) : (
            <Empty icon="cube-outline" title="Aucun produit" hint="Ajoutez vos produits dans l’onglet Produits pour commencer à vendre." />
          )
        }
      />

      {count > 0 && (
        <Pressable
          accessibilityRole="button"
          accessibilityLabel={`Voir le panier : ${count} articles`}
          onPress={() => router.push('/panier')}
          style={({ pressed }) => [styles.cartBar, pressed && { backgroundColor: colors.primaryPressed }]}
        >
          <View style={styles.cartIcon}>
            <Ionicons name="cart" size={22} color={colors.onPrimary} />
            <View style={styles.badge}>
              <Text style={{ fontFamily: fonts.bold, fontSize: 12, color: colors.primaryPressed }}>{count}</Text>
            </View>
          </View>
          <View style={{ flex: 1 }}>
            <Text style={{ fontFamily: fonts.semibold, fontSize: 12, color: '#E3F5F3' }}>
              {count} article{count > 1 ? 's' : ''}
            </Text>
            <Text style={[font.amount, { fontSize: 20, lineHeight: 24, color: colors.onPrimary }]}>
              {new Intl.NumberFormat('fr-FR').format(total).replace(/\s/g, ' ')}
              <Text style={{ fontFamily: fonts.semibold, fontSize: 12 }}> FCFA</Text>
            </Text>
          </View>
          <Row style={{ gap: 4 }}>
            <Text style={{ fontFamily: fonts.bold, fontSize: 15, color: colors.onPrimary }}>Voir le panier</Text>
            <Ionicons name="chevron-forward" size={18} color={colors.onPrimary} />
          </Row>
        </Pressable>
      )}

      <Modal visible={!!shortage} transparent animationType="slide" onRequestClose={() => setShortage(null)}>
        <Pressable style={styles.scrim} onPress={() => setShortage(null)} accessibilityLabel="Fermer" />
        {shortage && (
          <View style={styles.sheet}>
            <View style={styles.handle} />
            <Row style={{ gap: 12 }}>
              <Thumb icon="warning" tone="warning" size={44} />
              <View style={{ flex: 1 }}>
                <T variant="h2">Stock insuffisant</T>
                <T variant="small" muted>
                  {shortage.product.name}
                </T>
              </View>
            </Row>
            <T>
              Vous ajoutez {shortage.wanted} unité{shortage.wanted > 1 ? 's' : ''}, il en reste {Math.max(0, shortage.product.quantity)} selon ce téléphone.
            </T>
            <T variant="small" muted>
              Une vente faite sur un autre appareil peut ne pas être encore arrivée.
            </T>
            {shortage.product.quantity > inCart(shortage.product.id) && (
              <Button
                title={`Vendre les ${shortage.product.quantity} disponibles`}
                onPress={() => {
                  add(shortage.product, shortage.product.quantity - inCart(shortage.product.id));
                  setShortage(null);
                }}
              />
            )}
            <Button
              title="Ajouter quand même"
              kind="ghost"
              onPress={() => {
                add(shortage.product);
                setShortage(null);
              }}
            />
            <Button title="Annuler" kind="text" onPress={() => setShortage(null)} />
          </View>
        )}
      </Modal>
    </SafeAreaView>
  );
}

const styles = {
  search: {
    flex: 1,
    height: 52,
    flexDirection: 'row' as const,
    alignItems: 'center' as const,
    gap: 10,
    paddingHorizontal: 16,
    borderRadius: 26,
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.borderStrong,
  },
  scan: { width: 52, height: 52, borderRadius: 14, backgroundColor: colors.primary, alignItems: 'center' as const, justifyContent: 'center' as const },
  row: {
    flexDirection: 'row' as const,
    alignItems: 'center' as const,
    gap: 12,
    paddingVertical: 12,
    paddingHorizontal: 16,
    backgroundColor: colors.surface,
  },
  add: { width: 44, height: 44, borderRadius: 22, backgroundColor: colors.primarySoft, alignItems: 'center' as const, justifyContent: 'center' as const },
  cartBar: {
    position: 'absolute' as const,
    left: 12,
    right: 12,
    bottom: 12,
    height: 64,
    flexDirection: 'row' as const,
    alignItems: 'center' as const,
    gap: 12,
    paddingLeft: 12,
    paddingRight: 16,
    borderRadius: 18,
    backgroundColor: colors.primary,
    elevation: 6,
    shadowColor: '#000',
    shadowOpacity: 0.4,
    shadowRadius: 12,
    shadowOffset: { width: 0, height: 8 },
  },
  cartIcon: { width: 40, height: 40, borderRadius: 12, backgroundColor: colors.primaryPressed, alignItems: 'center' as const, justifyContent: 'center' as const },
  badge: {
    position: 'absolute' as const,
    top: -6,
    right: -6,
    minWidth: 20,
    height: 20,
    paddingHorizontal: 4,
    borderRadius: 10,
    backgroundColor: '#FFFFFF',
    alignItems: 'center' as const,
    justifyContent: 'center' as const,
  },
  scrim: { position: 'absolute' as const, top: 0, right: 0, bottom: 0, left: 0, backgroundColor: 'rgba(4,8,18,0.62)' },
  sheet: {
    position: 'absolute' as const,
    left: 0,
    right: 0,
    bottom: 0,
    gap: 14,
    padding: 20,
    paddingTop: 10,
    paddingBottom: 32,
    borderTopLeftRadius: 28,
    borderTopRightRadius: 28,
    backgroundColor: colors.surface,
  },
  handle: { alignSelf: 'center' as const, width: 32, height: 4, borderRadius: 2, backgroundColor: colors.textDisabled, marginBottom: 4 },
};
