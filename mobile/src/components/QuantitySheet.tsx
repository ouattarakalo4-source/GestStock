import { useEffect, useState } from 'react';
import { Pressable, Text, TextInput, View } from 'react-native';

import { Sheet } from '@/components/Sheet';
import { Amount, Banner, Button, Row, T, Thumb } from '@/components/ui';
import type { Product } from '@/db/repo';
import { useCart } from '@/store/cart';
import { colors, font, fonts, radius } from '@/theme';

const QUICK = [1, 2, 3, 5, 6, 10, 12, 24];
const MAX = 9999;

/**
 * Saisie directe de la quantité d'un produit dans le panier (au lieu de toucher « + » plusieurs fois).
 * Même règle que l'ajout un par un : au-delà du stock connu de ce téléphone, on demande d'abord.
 */
export function QuantitySheet({ product, onClose }: { product: Product | null; onClose: () => void }) {
  const current = useCart((s) => (product ? (s.lines.find((l) => l.product.id === product.id)?.quantity ?? 0) : 0));
  const setQuantity = useCart((s) => s.setQuantity);
  const [text, setText] = useState('');

  useEffect(() => {
    if (product) {
      setText(current > 0 ? String(current) : '');
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [product?.id]);

  if (!product) return null;

  const qty = text === '' ? 0 : Math.min(MAX, parseInt(text, 10) || 0);
  const stock = Math.max(0, product.quantity);
  const over = qty > stock;

  const apply = (q: number) => {
    setQuantity(product, q);
    onClose();
  };

  const submit = () => {
    if (qty === 0 && current === 0) return;
    apply(qty);
  };

  return (
    <Sheet visible={!!product} onClose={onClose}>
      <Row style={{ gap: 12 }}>
        <Thumb size={44} />
        <View style={{ flex: 1, gap: 2 }}>
          <T variant="h2" numberOfLines={2}>
            {product.name}
          </T>
          <Row style={{ gap: 8 }}>
            <Amount value={product.sale_price} size="sm" />
            <T variant="small" color={stock === 0 ? colors.dangerText : colors.textMuted}>
              {stock === 0 ? 'Plus en stock' : `${stock} en stock`}
            </T>
          </Row>
        </View>
      </Row>

      <View style={{ gap: 6 }}>
        <Text style={[font.label, { color: colors.textMuted }]}>Quantité</Text>
        <TextInput
          value={text}
          onChangeText={(t) => {
            setText(t.replace(/\D/g, '').replace(/^0+(?=\d)/, '').slice(0, 4));
          }}
          keyboardType="number-pad"
          autoFocus
          selectTextOnFocus
          placeholder="0"
          placeholderTextColor={colors.textDisabled}
          selectionColor={colors.primaryText}
          accessibilityLabel={`Quantité de ${product.name}`}
          onSubmitEditing={() => !over && submit()}
          returnKeyType="done"
          style={{
            height: 72,
            borderRadius: radius.lg,
            borderWidth: 2,
            borderColor: over ? colors.warning : colors.primaryText,
            backgroundColor: colors.background,
            color: colors.text,
            fontFamily: fonts.displayBold,
            fontSize: 36,
            textAlign: 'center',
          }}
        />
      </View>

      <Row style={{ flexWrap: 'wrap', gap: 8 }}>
        {QUICK.map((n) => {
          const active = qty === n;
          return (
            <Pressable
              key={n}
              accessibilityRole="button"
              accessibilityLabel={`Quantité ${n}`}
              accessibilityState={{ selected: active }}
              onPress={() => {
                setText(String(n));
              }}
              style={{
                minWidth: 52,
                height: 44,
                paddingHorizontal: 12,
                borderRadius: 22,
                alignItems: 'center',
                justifyContent: 'center',
                backgroundColor: active ? colors.primarySoft : colors.surfaceAlt,
                borderWidth: 1,
                borderColor: active ? colors.primaryText : colors.border,
              }}
            >
              <Text style={{ fontFamily: fonts.semibold, fontSize: 15, color: active ? colors.primaryText : colors.text }}>{n}</Text>
            </Pressable>
          );
        })}
      </Row>

      {qty > 0 && (
        <Row style={{ justifyContent: 'space-between' }}>
          <T muted>
            {qty} × {new Intl.NumberFormat('fr-FR').format(product.sale_price).replace(/\s/g, ' ')} FCFA
          </T>
          <Amount value={qty * product.sale_price} />
        </Row>
      )}

      {over && (
        <Banner
          tone="warning"
          title="Stock insuffisant"
          message={`Il en reste ${stock} selon ce téléphone. Une vente faite sur un autre appareil peut ne pas être encore arrivée.`}
        />
      )}

      {over && stock > 0 && <Button title={`Mettre les ${stock} disponibles`} onPress={() => apply(stock)} />}
      <Button
        title={
          qty === 0
            ? current > 0
              ? 'Retirer du panier'
              : 'Saisir une quantité'
            : over
              ? `Mettre ${qty} quand même`
              : `Mettre ${qty} au panier`
        }
        kind={over ? 'ghost' : qty === 0 && current > 0 ? 'danger' : 'primary'}
        disabled={qty === 0 && current === 0}
        onPress={submit}
      />
      <Button title="Annuler" kind="text" onPress={onClose} />
    </Sheet>
  );
}
