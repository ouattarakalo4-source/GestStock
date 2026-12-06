import { router } from 'expo-router';
import { useState } from 'react';
import { Alert, FlatList, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { SyncDot } from '@/components/SyncIndicator';
import { Badge, Button, Card, Empty, Field, IconButton, Row, T } from '@/components/ui';
import { findProductByBarcode, listProducts } from '@/db/repo';
import { useLocal, useScanner } from '@/lib/hooks';
import { formatFCFA } from '@/lib/util';
import { useCan, useSession } from '@/store/session';
import { colors, spacing } from '@/theme';

export default function Products() {
  const storeId = useSession((s) => s.storeId)!;
  const canEdit = useCan('product.write');
  const [search, setSearch] = useState('');
  const { data: products = [] } = useLocal(['products', search], () => listProducts(storeId, search));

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
      <View style={{ padding: spacing.lg, gap: spacing.md, flex: 1 }}>
        <Row style={{ justifyContent: 'space-between' }}>
          <T variant="h1">Produits</T>
          <T muted>{products.length}</T>
        </Row>
        <Field
          label="Rechercher"
          value={search}
          onChangeText={setSearch}
          placeholder="Nom, référence ou code-barres"
          right={<IconButton icon="barcode-outline" label="Scanner" onPress={scan} color={colors.primary} />}
        />
        {canEdit && <Button title="Ajouter un produit" icon="add" onPress={() => router.push('/product/new')} />}
        <FlatList
          data={products}
          keyExtractor={(p) => p.id}
          contentContainerStyle={{ gap: spacing.sm, paddingBottom: 40 }}
          ListEmptyComponent={<Empty icon="cube-outline" title="Aucun produit" hint="Ajoutez un produit manuellement ou scannez son code-barres." />}
          renderItem={({ item: p }) => {
            const out = p.quantity <= 0;
            const low = !out && p.quantity <= p.alert_threshold;
            return (
              <Card onPress={() => router.push(`/product/${p.id}`)} style={{ gap: 4 }}>
                <Row>
                  <T variant="h3" numberOfLines={1} style={{ flex: 1 }}>
                    {p.name}
                  </T>
                  <SyncDot status={p.sync_status} />
                </Row>
                <Row style={{ justifyContent: 'space-between' }}>
                  <T variant="small" muted>
                    {p.sku}
                    {p.category_name ? ` · ${p.category_name}` : ''}
                  </T>
                  <T variant="h3">{formatFCFA(p.sale_price)}</T>
                </Row>
                <Badge
                  label={out ? 'Rupture' : `${p.quantity} en stock`}
                  color={out ? colors.danger : low ? colors.warning : colors.success}
                />
              </Card>
            );
          }}
        />
      </View>
    </SafeAreaView>
  );
}
