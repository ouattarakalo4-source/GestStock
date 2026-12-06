import { router, Stack, useLocalSearchParams } from 'expo-router';
import { useEffect, useState } from 'react';
import { Alert, View } from 'react-native';

import { SyncDot } from '@/components/SyncIndicator';
import { Badge, Button, Card, Chip, Field, IconButton, Row, Screen, T } from '@/components/ui';
import {
  checkProductUnique,
  createCategory,
  findProductByBarcode,
  getProduct,
  listCategories,
  listMovements,
  saveProduct,
  setProductArchived,
} from '@/db/repo';
import { useLocal, useScanner } from '@/lib/hooks';
import { formatDateTime, formatFCFA, parseAmount } from '@/lib/util';
import { useCan, useSession } from '@/store/session';
import { SyncEngine } from '@/sync/SyncEngine';
import { colors, spacing } from '@/theme';

const MOVEMENT_LABEL: Record<string, string> = {
  INITIAL: 'Stock initial',
  IN: 'Entrée',
  OUT: 'Sortie',
  ADJUSTMENT: 'Ajustement',
  SALE: 'Vente',
  SALE_CANCEL: 'Annulation de vente',
};

function suggestSku(name: string) {
  const base = name.normalize('NFD').replace(/[^\w]/g, '').toUpperCase().slice(0, 4) || 'PRD';
  return `${base}-${Math.floor(1000 + Math.random() * 9000)}`;
}

export default function ProductScreen() {
  const { id, barcode: scanned } = useLocalSearchParams<{ id: string; barcode?: string }>();
  const isNew = id === 'new';
  const storeId = useSession((s) => s.storeId)!;
  const canEdit = useCan('product.write');
  const canStock = useCan('stock.write');

  const { data: product, isFetched } = useLocal(['product', id], () => getProduct(id), !isNew);
  const { data: categories = [] } = useLocal(['categories'], () => listCategories(storeId));
  const { data: movements = [] } = useLocal(['movements', id], () => listMovements(id), !isNew);

  const [form, setForm] = useState({
    name: '', sku: '', barcode: scanned ?? '', category_id: null as string | null, description: '',
    purchase_price: '', sale_price: '', alert_threshold: '5', initial_quantity: '0',
  });
  const [newCategory, setNewCategory] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [editing, setEditing] = useState(isNew);
  const set = (k: keyof typeof form) => (v: string) => setForm((f) => ({ ...f, [k]: v }));

  useEffect(() => {
    if (product && !editing) {
      setForm({
        name: product.name, sku: product.sku, barcode: product.barcode ?? '', category_id: product.category_id,
        description: product.description ?? '', purchase_price: String(product.purchase_price),
        sale_price: String(product.sale_price), alert_threshold: String(product.alert_threshold), initial_quantity: '0',
      });
    }
  }, [product, editing]);

  const scanBarcode = () => {
    useScanner.getState().request(async (code) => {
      const other = await findProductByBarcode(storeId, code);
      if (other && other.id !== product?.id) {
        Alert.alert('Code déjà utilisé', `Ce code-barres correspond à « ${other.name} ».`, [
          { text: 'Ouvrir ce produit', onPress: () => router.replace(`/product/${other.id}`) },
          { text: 'Annuler', style: 'cancel' },
        ]);
      } else setForm((f) => ({ ...f, barcode: code }));
    });
    router.push('/scanner');
  };

  const save = async () => {
    setError(null);
    if (!form.name.trim()) return setError('Le nom est obligatoire');
    const input = {
      name: form.name,
      sku: form.sku.trim() || suggestSku(form.name),
      barcode: form.barcode.trim() || null,
      category_id: form.category_id,
      description: form.description,
      purchase_price: parseAmount(form.purchase_price),
      sale_price: parseAmount(form.sale_price),
      alert_threshold: parseAmount(form.alert_threshold),
      initial_quantity: parseAmount(form.initial_quantity),
    };
    if (input.sale_price <= 0) return setError('Le prix de vente doit être supérieur à 0');
    const dup = await checkProductUnique(storeId, input, product?.id);
    if (dup) return setError(dup);
    setSaving(true);
    try {
      const savedId = await saveProduct(storeId, input, isNew ? null : product);
      SyncEngine.notifyLocalChange();
      if (isNew) router.replace(`/product/${savedId}`);
      else setEditing(false);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setSaving(false);
    }
  };

  const addCategory = async () => {
    if (!newCategory.trim()) return;
    const cid = await createCategory(storeId, newCategory);
    setForm((f) => ({ ...f, category_id: cid }));
    setNewCategory('');
    SyncEngine.notifyLocalChange();
  };

  if (!isNew && isFetched && !product) {
    return (
      <Screen edges={[]}>
        <T>Produit introuvable.</T>
      </Screen>
    );
  }

  // ------------------------------------------------------------- Consultation
  if (!editing && product) {
    const out = product.quantity <= 0;
    return (
      <Screen edges={['bottom']}>
        <Stack.Screen
          options={{
            title: product.name,
            headerRight: canEdit ? () => <IconButton icon="create-outline" label="Modifier" onPress={() => setEditing(true)} /> : undefined,
          }}
        />
        <Card style={{ gap: spacing.sm }}>
          <Row style={{ justifyContent: 'space-between' }}>
            <T variant="small" muted>
              Stock disponible (ce téléphone)
            </T>
            <SyncDot status={product.sync_status} />
          </Row>
          <T variant="h1" color={out ? colors.danger : product.quantity <= product.alert_threshold ? colors.warning : colors.text}>
            {product.quantity}
          </T>
          {product.quantity !== product.server_quantity && (
            <T variant="small" muted>
              Dernier stock confirmé par le serveur : {product.server_quantity}
            </T>
          )}
          {canStock && (
            <Button title="Entrée / sortie de stock" icon="swap-vertical" kind="secondary" onPress={() => router.push(`/stock/${product.id}`)} />
          )}
        </Card>
        <Card style={{ gap: 6 }}>
          <Row style={{ justifyContent: 'space-between' }}>
            <T muted>Prix de vente</T>
            <T variant="h3">{formatFCFA(product.sale_price)}</T>
          </Row>
          <Row style={{ justifyContent: 'space-between' }}>
            <T muted>Prix d'achat</T>
            <T>{formatFCFA(product.purchase_price)}</T>
          </Row>
          <Row style={{ justifyContent: 'space-between' }}>
            <T muted>Référence</T>
            <T>{product.sku}</T>
          </Row>
          <Row style={{ justifyContent: 'space-between' }}>
            <T muted>Code-barres</T>
            <T>{product.barcode ?? '—'}</T>
          </Row>
          <Row style={{ justifyContent: 'space-between' }}>
            <T muted>Catégorie</T>
            <T>{product.category_name ?? '—'}</T>
          </Row>
          <Row style={{ justifyContent: 'space-between' }}>
            <T muted>Seuil d'alerte</T>
            <T>{product.alert_threshold}</T>
          </Row>
          {product.is_archived ? <Badge label="Archivé" color={colors.grey} /> : null}
        </Card>
        <T variant="h3">Historique des mouvements</T>
        {movements.map((m) => (
          <Card key={m.id} style={{ paddingVertical: spacing.md }}>
            <Row style={{ justifyContent: 'space-between' }}>
              <View>
                <T>{MOVEMENT_LABEL[m.type] ?? m.type}</T>
                <T variant="small" muted>
                  {formatDateTime(m.occurred_at)}
                  {m.reason ? ` · ${m.reason}` : ''}
                </T>
              </View>
              <Row>
                <SyncDot status={m.sync_status} />
                <T variant="h3" color={m.quantity > 0 ? colors.success : colors.danger}>
                  {m.quantity > 0 ? `+${m.quantity}` : m.quantity}
                </T>
              </Row>
            </Row>
          </Card>
        ))}
        {canEdit && (
          <Button
            title={product.is_archived ? 'Désarchiver' : 'Archiver le produit'}
            kind="ghost"
            onPress={async () => {
              await setProductArchived(product, !product.is_archived);
              SyncEngine.notifyLocalChange();
            }}
          />
        )}
      </Screen>
    );
  }

  // ------------------------------------------------------------- Formulaire
  return (
    <Screen edges={['bottom']}>
      <Stack.Screen options={{ title: isNew ? 'Nouveau produit' : 'Modifier le produit' }} />
      <Field label="Nom du produit *" value={form.name} onChangeText={set('name')} placeholder="ex. Riz parfumé 5 kg" />
      <Field
        label="Code-barres (facultatif)"
        value={form.barcode}
        onChangeText={set('barcode')}
        keyboardType="number-pad"
        right={<IconButton icon="barcode-outline" label="Scanner" onPress={scanBarcode} color={colors.primary} />}
      />
      <Field label="Référence interne (SKU)" value={form.sku} onChangeText={set('sku')} autoCapitalize="characters" placeholder="Générée automatiquement si vide" />
      <Row>
        <View style={{ flex: 1 }}>
          <Field label="Prix d'achat (FCFA)" value={form.purchase_price} onChangeText={set('purchase_price')} keyboardType="number-pad" />
        </View>
        <View style={{ flex: 1 }}>
          <Field label="Prix de vente (FCFA) *" value={form.sale_price} onChangeText={set('sale_price')} keyboardType="number-pad" />
        </View>
      </Row>
      <Row>
        {isNew && (
          <View style={{ flex: 1 }}>
            <Field label="Quantité initiale" value={form.initial_quantity} onChangeText={set('initial_quantity')} keyboardType="number-pad" />
          </View>
        )}
        <View style={{ flex: 1 }}>
          <Field label="Seuil d'alerte" value={form.alert_threshold} onChangeText={set('alert_threshold')} keyboardType="number-pad" />
        </View>
      </Row>
      <T variant="small" muted>
        Catégorie
      </T>
      <Row style={{ flexWrap: 'wrap' }}>
        <Chip label="Aucune" active={!form.category_id} onPress={() => setForm((f) => ({ ...f, category_id: null }))} />
        {categories.map((c) => (
          <Chip key={c.id} label={c.name} active={form.category_id === c.id} onPress={() => setForm((f) => ({ ...f, category_id: c.id }))} />
        ))}
      </Row>
      <Field
        label="Nouvelle catégorie"
        value={newCategory}
        onChangeText={setNewCategory}
        right={<IconButton icon="add" label="Créer la catégorie" onPress={addCategory} color={colors.primary} />}
      />
      <Field label="Description (facultatif)" value={form.description} onChangeText={set('description')} multiline />
      {!isNew && (
        <T variant="small" muted>
          Le stock se modifie par des mouvements (entrée, sortie, ajustement), jamais directement.
        </T>
      )}
      {error && <T color={colors.danger}>{error}</T>}
      <Button title="Enregistrer" icon="checkmark" onPress={save} loading={saving} />
      {!isNew && <Button title="Annuler" kind="ghost" onPress={() => setEditing(false)} />}
    </Screen>
  );
}
