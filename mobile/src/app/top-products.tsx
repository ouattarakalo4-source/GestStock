import { Ionicons } from '@expo/vector-icons';
import { useState } from 'react';
import { View } from 'react-native';

import { Card, Chip, Empty, IconButton, Row, Screen, T } from '@/components/ui';
import { topProducts, type RankedProduct, type TopPeriod } from '@/db/repo';
import { useLocal } from '@/lib/hooks';
import { formatFCFA } from '@/lib/util';
import { useSession } from '@/store/session';
import { colors, radius, spacing } from '@/theme';

const MEDAL = [colors.primary, '#C9D3E3', '#C98A5A'];

function Trend({ p }: { p: RankedProduct }) {
  if (p.previous_quantity === 0) {
    return (
      <T variant="small" color={colors.info}>
        Nouveau
      </T>
    );
  }
  const diff = p.quantity - p.previous_quantity;
  const pct = Math.round((diff / p.previous_quantity) * 100);
  const up = diff >= 0;
  return (
    <Row style={{ gap: 2 }}>
      <Ionicons name={up ? 'arrow-up' : 'arrow-down'} size={12} color={up ? colors.success : colors.danger} />
      <T variant="small" color={up ? colors.success : colors.danger}>
        {up ? '+' : ''}
        {pct} %
      </T>
    </Row>
  );
}

/** Classement des produits les plus vendus du mois ou de l'année (fonctionne hors ligne). */
export default function TopProductsScreen() {
  const storeId = useSession((s) => s.storeId)!;
  const now = new Date();
  const [period, setPeriod] = useState<TopPeriod>('month');
  const [year, setYear] = useState(now.getFullYear());
  const [month, setMonth] = useState(now.getMonth() + 1);
  const { data } = useLocal(['top-products', period, year, month], () => topProducts(storeId, period, year, month));

  const shift = (delta: number) => {
    if (period === 'year') return setYear((y) => y + delta);
    const d = new Date(year, month - 1 + delta, 1);
    setYear(d.getFullYear());
    setMonth(d.getMonth() + 1);
  };
  const isCurrent = period === 'year' ? year === now.getFullYear() : year === now.getFullYear() && month === now.getMonth() + 1;
  const max = Math.max(1, ...(data?.products.map((p) => p.quantity) ?? [1]));

  return (
    <Screen edges={['bottom']}>
      <Row>
        <Chip label="Ce mois" active={period === 'month'} onPress={() => setPeriod('month')} />
        <Chip label="Cette année" active={period === 'year'} onPress={() => setPeriod('year')} />
      </Row>

      <Row style={{ justifyContent: 'space-between' }}>
        <IconButton icon="chevron-back" label="Période précédente" onPress={() => shift(-1)} />
        <T variant="h2">{data?.label ?? ''}</T>
        <IconButton
          icon="chevron-forward"
          label="Période suivante"
          onPress={() => !isCurrent && shift(1)}
          color={isCurrent ? colors.border : colors.text}
        />
      </Row>

      <Row style={{ gap: spacing.md }}>
        <Card style={{ flex: 1, gap: 4 }}>
          <T variant="small" muted>
            Articles vendus
          </T>
          <T variant="h2">{data?.total_quantity ?? 0}</T>
        </Card>
        <Card style={{ flex: 1, gap: 4 }}>
          <T variant="small" muted>
            Chiffre d'affaires
          </T>
          <T variant="h3">{formatFCFA(data?.total_amount ?? 0)}</T>
        </Card>
      </Row>

      {data && data.products.length === 0 && (
        <Empty icon="trophy-outline" title="Aucune vente sur cette période" hint="Les ventes annulées ne sont pas comptées." />
      )}

      {data?.products.map((p) => (
        <Card key={p.product_id} style={{ gap: spacing.sm, paddingVertical: spacing.md }}>
          <Row>
            <View
              style={{
                width: 28,
                height: 28,
                borderRadius: radius.pill,
                alignItems: 'center',
                justifyContent: 'center',
                backgroundColor: p.rank <= 3 ? MEDAL[p.rank - 1] : colors.surfaceAlt,
              }}
            >
              <T variant="h3" color={p.rank <= 3 ? colors.onPrimary : colors.text}>
                {p.rank}
              </T>
            </View>
            <View style={{ flex: 1 }}>
              <T variant="h3" numberOfLines={1}>
                {p.name}
              </T>
              <T variant="small" muted>
                {p.sales_count} vente(s) · {Math.round(p.share * 100)} % du CA
              </T>
            </View>
            <View style={{ alignItems: 'flex-end' }}>
              <T variant="h3">{p.quantity} vendus</T>
              <Trend p={p} />
            </View>
          </Row>
          <View style={{ height: 6, backgroundColor: colors.surfaceAlt, borderRadius: radius.pill }}>
            <View
              style={{
                height: 6,
                width: `${(p.quantity / max) * 100}%`,
                backgroundColor: p.rank === 1 ? colors.primary : colors.accent,
                borderRadius: radius.pill,
              }}
            />
          </View>
          <T variant="small" muted>
            {formatFCFA(p.amount)}
          </T>
        </Card>
      ))}

      <T variant="small" muted style={{ textAlign: 'center' }}>
        Calculé sur les ventes enregistrées sur ce téléphone. Évolution comparée {period === 'year' ? "à l'année" : 'au mois'} précédent(e).
      </T>
    </Screen>
  );
}
