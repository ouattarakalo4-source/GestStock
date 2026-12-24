import { router, Stack, useLocalSearchParams } from 'expo-router';
import { useEffect, useState } from 'react';
import { Alert, Pressable, View } from 'react-native';

import { Ionicons } from '@expo/vector-icons';

import { Sheet } from '@/components/Sheet';
import { StockPill } from '@/components/StockPill';
import { SyncTrack } from '@/components/SyncTrack';
import { Amount, Banner, Button, Card, Chip, Empty, Field, Group, IconButton, Pill, Row, Screen, SectionTitle, T, Thumb } from '@/components/ui';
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
  const [confirmArchive, setConfirmArchive] = useState(false);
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
        <Empty icon="cube-outline" title="Produit introuvable" hint="Il a peut-être été supprimé sur un autre appareil." />
      </Screen>
    );
  }

  // ------------------------------------------------------------- Consultation
  if (!editing && product) {
    const out = product.quantity <= 0;
    const low = !out && product.quantity <= product.alert_threshold;
    const pending = product.quantity !== product.server_quantity;
    return (
      <Screen edges={['bottom']}>
        <Stack.Screen
          options={{
            title: 'Détail du produit',
            headerRight: canEdit ? () => <IconButton icon="create-outline" label="Modifier" onPress={() => setEditing(true)} /> : undefined,
          }}
        />
        <Row style={{ gap: 14, alignItems: 'flex-start' }}>
          <Thumb size={72} />
          <View style={{ flex: 1, gap: 4 }}>
            <T variant="h1" style={{ fontSize: 22, lineHeight: 28 }}>
              {product.name}
            </T>
            <T variant="small" muted>
              {[product.category_name, product.sku].filter(Boolean).join(' · ')}
            </T>
            {product.barcode ? (
              <Row style={{ gap: 6 }}>
                <Ionicons name="barcode-outline" size={16} color={colors.textMuted} />
                <T variant="small" muted>
                  {product.barcode}
                </T>
              </Row>
            ) : null}
          </View>
        </Row>

        <Card style={{ gap: 12, padding: 20 }}>
          <Row style={{ justifyContent: 'space-between' }}>
            <T variant="small" muted>
              Quantité en stock
            </T>
            <StockPill product={product} />
          </Row>
          <Row style={{ alignItems: 'baseline', gap: 12 }}>
            <T variant="amountXL" color={out ? colors.dangerText : low ? colors.warning : colors.text}>
              {product.quantity}
            </T>
            <T muted>seuil d’alerte : {product.alert_threshold}</T>
          </Row>
          {pending && (
            <Banner
              tone="warning"
              title="Mouvement en attente d’envoi"
              message={`Compté dans la quantité affichée. Dernier stock confirmé par le serveur : ${product.server_quantity}.`}
            />
          )}
          {product.sync_status !== 'SYNCED' && <SyncTrack status={product.sync_status} compact />}
        </Card>

        <Card style={{ gap: 8 }}>
          <Row style={{ justifyContent: 'space-between' }}>
            <T muted>Prix de vente</T>
            <Amount value={product.sale_price} size="sm" />
          </Row>
          {canEdit && (
            <>
              <Row style={{ justifyContent: 'space-between' }}>
                <T muted>Prix d’achat</T>
                <Amount value={product.purchase_price} size="sm" />
              </Row>
              <Row style={{ justifyContent: 'space-between' }}>
                <T muted>Marge unitaire</T>
                <Amount value={product.sale_price - product.purchase_price} size="sm" color={product.sale_price >= product.purchase_price ? colors.success : colors.dangerText} />
              </Row>
            </>
          )}
        </Card>

        {product.description ? (
          <Card>
            <T muted>{product.description}</T>
          </Card>
        ) : null}

        {(canStock || canEdit) && !product.is_archived && (
          <Row style={{ gap: spacing.md }}>
            {canStock && <Button title="Ajuster le stock" icon="swap-vertical" style={{ flex: 1 }} onPress={() => router.push(`/stock/${product.id}`)} />}
            {canEdit && <Button title="Modifier" icon="create-outline" kind="secondary" style={{ flex: 1 }} onPress={() => setEditing(true)} />}
          </Row>
        )}

        <View style={{ gap: 8 }}>
          <SectionTitle>Mouvements récents</SectionTitle>
          {movements.length === 0 ? (
            <T muted>Aucun mouvement pour l’instant.</T>
          ) : (
            <Group>
              {movements.map((m) => (
                <Row key={m.id} style={{ gap: 12, padding: 14 }}>
                  <View style={{ width: 36, height: 36, borderRadius: 10, backgroundColor: colors.surfaceAlt, alignItems: 'center', justifyContent: 'center' }}>
                    <Ionicons name={m.type === 'SALE' ? 'cart-outline' : m.quantity > 0 ? 'arrow-down-outline' : 'arrow-up-outline'} size={18} color={colors.text} />
                  </View>
                  <View style={{ flex: 1, gap: 2 }}>
                    <T variant="h3" style={{ fontSize: 14 }}>
                      {MOVEMENT_LABEL[m.type] ?? m.type}
                    </T>
                    <T variant="tiny" muted>
                      {formatDateTime(m.occurred_at)}
                      {m.reason ? ` · ${m.reason}` : ''}
                    </T>
                  </View>
                  <View style={{ alignItems: 'flex-end', gap: 2 }}>
                    <T variant="amount" style={{ fontSize: 16, lineHeight: 20 }} color={m.quantity > 0 ? colors.success : colors.text}>
                      {m.quantity > 0 ? `+${m.quantity}` : `−${Math.abs(m.quantity)}`}
                    </T>
                    {m.sync_status === 'SYNCED' ? (
                      <T variant="tiny" color={colors.success}>
                        Confirmé
                      </T>
                    ) : (
                      <SyncTrack status={m.sync_status} compact />
                    )}
                  </View>
                </Row>
              ))}
            </Group>
          )}
        </View>

        {canEdit &&
          (product.is_archived ? (
            <Button
              title="Désarchiver le produit"
              icon="refresh"
              kind="ghost"
              onPress={async () => {
                await setProductArchived(product, false);
                SyncEngine.notifyLocalChange();
              }}
            />
          ) : (
            <Button title="Archiver le produit" icon="archive-outline" kind="danger" onPress={() => setConfirmArchive(true)} />
          ))}

        <Sheet visible={confirmArchive} onClose={() => setConfirmArchive(false)}>
          <Row style={{ gap: 12 }}>
            <Thumb icon="archive-outline" tone="danger" size={44} />
            <T variant="h2" style={{ flex: 1 }}>
              Archiver « {product.name} » ?
            </T>
          </Row>
          <T muted>
            Le produit disparaît de la caisse et de la liste. Les ventes passées le conservent dans leur historique. Vous pourrez le
            retrouver dans le filtre « Archivés » et le désarchiver.
          </T>
          <Button
            title="Archiver"
            kind="danger"
            onPress={async () => {
              await setProductArchived(product, true);
              SyncEngine.notifyLocalChange();
              setConfirmArchive(false);
              router.back();
            }}
          />
          <Button title="Annuler" kind="ghost" onPress={() => setConfirmArchive(false)} />
        </Sheet>
      </Screen>
    );
  }

  // ------------------------------------------------------------- Formulaire
  const margin = parseAmount(form.sale_price) - parseAmount(form.purchase_price);
  const section = (title: string, children: React.ReactNode) => (
    <View style={{ gap: 10 }}>
      <SectionTitle>{title}</SectionTitle>
      <Card style={{ gap: spacing.lg }}>{children}</Card>
    </View>
  );
  return (
    <Screen edges={['bottom']}>
      <Stack.Screen options={{ title: isNew ? 'Nouveau produit' : 'Modifier le produit' }} />
      {isNew && !form.barcode && (
        <Button title="Scanner le code-barres" icon="scan" kind="secondary" onPress={scanBarcode} />
      )}
      {section(
        'Identification',
        <>
          <Field testID="produit-nom" label="Nom du produit *" value={form.name} onChangeText={set('name')} placeholder="Ex. Riz parfumé 5 kg" />
          <Field label="Référence (SKU)" value={form.sku} onChangeText={set('sku')} autoCapitalize="characters" placeholder="Générée si vide" />
          <Field
            label="Code-barres (facultatif)"
            value={form.barcode}
            onChangeText={set('barcode')}
            keyboardType="number-pad"
            maxLength={14}
            right={
              <Pressable accessibilityRole="button" accessibilityLabel="Scanner le code-barres" onPress={scanBarcode} style={{ width: 40, height: 40, borderRadius: 10, backgroundColor: colors.primarySoft, alignItems: 'center', justifyContent: 'center' }}>
                <Ionicons name="scan" size={20} color={colors.primaryText} />
              </Pressable>
            }
          />
          <View style={{ gap: 8 }}>
            <T variant="label" muted>
              Catégorie
            </T>
            <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
              <Chip label="Aucune" active={!form.category_id} onPress={() => setForm((f) => ({ ...f, category_id: null }))} />
              {categories.map((c) => (
                <Chip key={c.id} label={c.name} active={form.category_id === c.id} onPress={() => setForm((f) => ({ ...f, category_id: c.id }))} />
              ))}
            </View>
          </View>
          <Field
            label="Nouvelle catégorie"
            value={newCategory}
            onChangeText={setNewCategory}
            placeholder="Ex. Boissons"
            right={<IconButton icon="add" label="Créer la catégorie" onPress={addCategory} color={colors.primaryText} />}
          />
        </>,
      )}
      {section(
        'Prix',
        <>
          <Row style={{ gap: spacing.md, alignItems: 'flex-start' }}>
            <View style={{ flex: 1 }}>
              <Field label="Prix d’achat" value={form.purchase_price} onChangeText={set('purchase_price')} keyboardType="number-pad" maxLength={10} right={<T variant="label" muted>FCFA</T>} />
            </View>
            <View style={{ flex: 1 }}>
              <Field testID="produit-prix-vente" label="Prix de vente *" value={form.sale_price} onChangeText={set('sale_price')} keyboardType="number-pad" maxLength={10} right={<T variant="label" muted>FCFA</T>} />
            </View>
          </Row>
          {form.sale_price !== '' && (
            <Row style={{ gap: 8 }}>
              <Ionicons name={margin >= 0 ? 'trending-up' : 'trending-down'} size={16} color={margin >= 0 ? colors.success : colors.dangerText} />
              <T variant="small">Marge prévue : {formatFCFA(margin)} par unité</T>
            </Row>
          )}
        </>,
      )}
      {section(
        'Stock',
        <>
          <Row style={{ gap: spacing.md, alignItems: 'flex-start' }}>
            {isNew && (
              <View style={{ flex: 1 }}>
                <Field testID="produit-quantite-initiale" label="Quantité initiale" value={form.initial_quantity} onChangeText={set('initial_quantity')} keyboardType="number-pad" maxLength={6} />
              </View>
            )}
            <View style={{ flex: 1 }}>
              <Field label="Seuil d’alerte" value={form.alert_threshold} onChangeText={set('alert_threshold')} keyboardType="number-pad" maxLength={6} />
            </View>
          </Row>
          <T variant="small" muted>
            {isNew
              ? 'Une alerte apparaît quand la quantité passe sous le seuil.'
              : 'Le stock se modifie par des mouvements (entrée, sortie, inventaire), jamais directement.'}
          </T>
        </>,
      )}
      {section(
        'Autres informations',
        <>
          <Field label="Description (facultatif)" value={form.description} onChangeText={set('description')} placeholder="Format, marque, remarque…" multiline />
          <Row style={{ gap: 12, padding: 14, borderRadius: 16, borderWidth: 1.5, borderStyle: 'dashed', borderColor: colors.borderStrong }}>
            <Ionicons name="image-outline" size={24} color={colors.textMuted} />
            <View style={{ flex: 1 }}>
              <T variant="h3">Photo du produit</T>
              <T variant="small" muted>
                Arrive après le lancement.
              </T>
            </View>
            <Pill label="Bientôt" tone="neutral" dot={false} />
          </Row>
        </>,
      )}
      {error && <Banner tone="danger" title="Impossible d’enregistrer" message={error} />}
      <Button title="Enregistrer le produit" icon="checkmark" onPress={save} loading={saving} />
      {!isNew && <Button title="Annuler" kind="ghost" onPress={() => setEditing(false)} />}
    </Screen>
  );
}
