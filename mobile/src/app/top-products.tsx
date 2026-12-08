import { Ionicons } from '@expo/vector-icons';
import { useState } from 'react';
import { View } from 'react-native';

import { Amount, Card, Empty, Group, IconButton, Row, Screen, SectionTitle, Segmented, T } from '@/components/ui';
import { topProducts, type RankedProduct, type TopPeriod } from '@/db/repo';
import { useLocal } from '@/lib/hooks';
import { useSession } from '@/store/session';
import { colors, radius, spacing } from '@/theme';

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
      <Ionicons name={up ? 'arrow-up' : 'arrow-down'} size={12} color={up ? colors.success : colors.dangerText} />
      <T variant="small" color={up ? colors.success : colors.dangerText}>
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
      <Segmented<TopPeriod>
        value={period}
        onChange={setPeriod}
        options={[
          { value: 'month', label: 'Mois' },
          { value: 'year', label: 'Année' },
        ]}
      />

      <Row style={{ justifyContent: 'space-between' }}>
        <IconButton icon="chevron-back" label="Période précédente" filled onPress={() => shift(-1)} />
        <T variant="section">{data?.label ?? ''}</T>
        <IconButton
          icon="chevron-forward"
          label="Période suivante"
          filled
          onPress={() => !isCurrent && shift(1)}
          color={isCurrent ? colors.textDisabled : colors.text}
        />
      </Row>

      <Row style={{ gap: spacing.sm }}>
        <Card style={{ flex: 1, gap: 4, padding: 14 }}>
          <T variant="tiny" muted>
            Unités vendues
          </T>
          <T variant="amount" style={{ fontSize: 20, lineHeight: 24 }}>
            {data?.total_quantity ?? 0}
          </T>
        </Card>
        <Card style={{ flex: 1.4, gap: 4, padding: 14 }}>
          <T variant="tiny" muted>
            Chiffre d’affaires
          </T>
          <Amount value={data?.total_amount ?? 0} size="sm" />
        </Card>
        <Card style={{ flex: 1, gap: 4, padding: 14 }}>
          <T variant="tiny" muted>
            Produits vendus
          </T>
          <T variant="amount" style={{ fontSize: 20, lineHeight: 24 }}>
            {data?.products.length ?? 0}
          </T>
        </Card>
      </Row>

      {data && data.products.length === 0 ? (
        <Empty icon="trophy-outline" title="Aucune vente sur cette période" hint="Les ventes annulées ne sont pas comptées." />
      ) : (
        <View style={{ gap: 8 }}>
          <SectionTitle right={<T variant="tiny" muted>par unités vendues</T>}>Classement</SectionTitle>
          <Group>
            {(data?.products ?? []).map((p) => (
              <Row key={p.product_id} style={{ gap: 12, padding: 14, alignItems: 'flex-start' }}>
                <View style={{ width: 28, height: 28, borderRadius: 8, alignItems: 'center', justifyContent: 'center', backgroundColor: p.rank === 1 ? colors.primarySoft : colors.surfaceAlt }}>
                  <T variant="amount" style={{ fontSize: 14, lineHeight: 18 }} color={p.rank === 1 ? colors.primaryText : colors.text}>
                    {p.rank}
                  </T>
                </View>
                <View style={{ flex: 1, gap: 8 }}>
                  <Row style={{ justifyContent: 'space-between' }}>
                    <T variant="h3" numberOfLines={1} style={{ flex: 1 }}>
                      {p.name}
                    </T>
                    <Amount value={p.amount} size="sm" />
                  </Row>
                  <View style={{ height: 8, backgroundColor: colors.surfaceAlt, borderRadius: radius.pill, overflow: 'hidden' }}>
                    <View style={{ height: 8, width: `${(p.quantity / max) * 100}%`, backgroundColor: colors.primaryText, borderRadius: radius.pill }} />
                  </View>
                  <Row style={{ justifyContent: 'space-between' }}>
                    <T variant="small" muted>
                      {p.quantity} vendus · {Math.round(p.share * 100)} % du CA
                    </T>
                    <Trend p={p} />
                  </Row>
                </View>
              </Row>
            ))}
          </Group>
        </View>
      )}

      <T variant="tiny" muted style={{ textAlign: 'center' }}>
        Calculé sur les ventes de ce téléphone, ventes non envoyées comprises. Évolution comparée {period === 'year' ? 'à l’année précédente' : 'au mois précédent'}.
      </T>
    </Screen>
  );
}
