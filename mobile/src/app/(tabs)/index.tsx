import { Ionicons } from '@expo/vector-icons';
import { router } from 'expo-router';
import { useMemo, useState } from 'react';
import { Pressable, Text, View } from 'react-native';

import { formatDay, PeriodSheet } from '@/components/PeriodSheet';
import { StoreSwitcher } from '@/components/StoreSwitcher';
import { SyncIndicator } from '@/components/SyncIndicator';
import { Amount, Banner, Button, Card, Empty, Group, LinkText, Pill, Row, Screen, SectionTitle, Segmented, Stat, T, type IconName } from '@/components/ui';
import { dashboardStats } from '@/db/repo';
import { useLocal } from '@/lib/hooks';
import { formatFCFA } from '@/lib/util';
import { useCan, useSession } from '@/store/session';
import { colors, fonts, spacing } from '@/theme';

type Period = 'today' | 'week' | 'month' | 'custom';

const DAY = 86_400_000;
const midnight = (d: Date) => new Date(d.getFullYear(), d.getMonth(), d.getDate());

function rangeOf(p: Period, custom: { from: Date; to: Date } | null) {
  const today = midnight(new Date());
  const tomorrow = new Date(today.getTime() + DAY);
  if (p === 'week') return { from: new Date(today.getTime() - 6 * DAY), to: tomorrow, label: '7 derniers jours', prev: 'vs 7 jours avant' };
  if (p === 'month') return { from: new Date(today.getFullYear(), today.getMonth(), 1), to: tomorrow, label: 'ce mois-ci', prev: 'vs période précédente' };
  if (p === 'custom' && custom) {
    return { from: custom.from, to: new Date(custom.to.getTime() + DAY), label: `du ${formatDay(custom.from)} au ${formatDay(custom.to)}`, prev: 'vs période précédente' };
  }
  return { from: today, to: tomorrow, label: 'du jour', prev: 'vs hier' };
}

export default function Accueil() {
  const storeId = useSession((s) => s.storeId)!;
  const canSell = useCan('sale.create');
  const canReports = useCan('reports.read');
  const canWrite = useCan('product.write');
  const [period, setPeriod] = useState<Period>('today');
  const [custom, setCustom] = useState<{ from: Date; to: Date } | null>(null);
  const [sheet, setSheet] = useState(false);
  const r = useMemo(() => rangeOf(period, custom), [period, custom]);
  const { data } = useLocal(['dashboard', r.from.toISOString(), r.to.toISOString()], () =>
    dashboardStats(storeId, { from: r.from.toISOString(), to: r.to.toISOString() }),
  );

  const delta = data && data.previousAmount > 0 ? Math.round(((data.amount - data.previousAmount) / data.previousAmount) * 100) : null;
  const max = Math.max(1, ...(data?.series.map((s) => s.amount) ?? [1]));
  const topMax = Math.max(1, ...(data?.top.map((t) => t.amount) ?? [1]));

  const quick: { icon: IconName; label: string; onPress: () => void; main?: boolean }[] = [
    ...(canSell ? [{ icon: 'cart' as IconName, label: 'Nouvelle vente', onPress: () => router.push('/caisse'), main: true }] : []),
    ...(canWrite ? [{ icon: 'add-circle-outline' as IconName, label: 'Ajouter un produit', onPress: () => router.push('/product/new') }] : []),
    { icon: 'wallet-outline', label: 'Impayés', onPress: () => router.push('/sales?filter=UNPAID') },
    ...(canReports ? [{ icon: 'trophy-outline' as IconName, label: 'Meilleures ventes', onPress: () => router.push('/top-products') }] : []),
  ];

  // Premier lancement : aucun produit encore.
  if (data && data.productsCount === 0 && data.count === 0) {
    return (
      <Screen>
        <Row style={{ justifyContent: 'space-between' }}>
          <StoreSwitcher />
          <SyncIndicator />
        </Row>
        <Card style={{ gap: spacing.lg, padding: 20 }}>
          <T variant="h1" style={{ fontSize: 22 }}>
            Bienvenue
          </T>
          <T muted>Trois étapes et votre caisse est prête.</T>
          {[
            ['add-circle-outline', 'Ajoutez vos premiers produits', 'Saisie manuelle ou scan du code-barres.'],
            ['cart-outline', 'Enregistrez une vente', 'Elle reste sur ce téléphone même sans réseau.'],
            ['people-outline', 'Invitez un caissier', 'Facultatif. Chacun a son propre accès.'],
          ].map(([icon, title, hint], i) => (
            <Row key={title} style={{ gap: 12, alignItems: 'flex-start' }}>
              <View style={{ width: 36, height: 36, borderRadius: 10, alignItems: 'center', justifyContent: 'center', backgroundColor: i === 0 ? colors.primarySoft : colors.surfaceAlt }}>
                <Ionicons name={icon as IconName} size={18} color={i === 0 ? colors.primaryText : colors.text} />
              </View>
              <View style={{ flex: 1 }}>
                <T variant="h3">{title}</T>
                <T variant="small" muted>
                  {hint}
                </T>
              </View>
            </Row>
          ))}
          {canWrite && <Button title="Ajouter un produit" icon="add" onPress={() => router.push('/product/new')} />}
        </Card>
        <Empty icon="bar-chart-outline" title="Pas encore de ventes" hint="Vos chiffres, alertes et meilleures ventes s’afficheront ici dès la première vente." />
      </Screen>
    );
  }

  return (
    <Screen bottomInset={32}>
      <Row style={{ justifyContent: 'space-between', gap: spacing.md }}>
        <StoreSwitcher />
        <SyncIndicator />
      </Row>

      <Segmented<Period>
        value={period}
        onChange={(v) => (v === 'custom' ? setSheet(true) : setPeriod(v))}
        options={[
          { value: 'today', label: 'Aujourd’hui' },
          { value: 'week', label: '7 jours' },
          { value: 'month', label: 'Mois' },
          { value: 'custom', label: 'Période' },
        ]}
      />

      <Card style={{ gap: 14, padding: 20 }}>
        <Row style={{ justifyContent: 'space-between' }}>
          <T variant="small" muted style={{ flex: 1 }}>
            Chiffre d’affaires {r.label}
          </T>
          {delta !== null && <Pill label={`${delta > 0 ? '+' : ''}${delta} % ${r.prev}`} tone={delta >= 0 ? 'success' : 'danger'} dot={false} />}
        </Row>
        <Amount value={data?.amount ?? 0} size="xl" />
        {(data?.amount ?? 0) > 0 && (
          <>
            <View style={{ flexDirection: 'row', height: 10, borderRadius: 5, overflow: 'hidden', gap: 2 }}>
              <View style={{ flex: data!.paidAmount, backgroundColor: colors.success }} />
              <View style={{ flex: data!.unpaidInPeriod, backgroundColor: colors.warning }} />
            </View>
            <Row style={{ gap: 20 }}>
              <Row style={{ gap: 6 }}>
                <View style={{ width: 8, height: 8, borderRadius: 4, backgroundColor: colors.success }} />
                <T variant="small">Payé {formatFCFA(data!.paidAmount)}</T>
              </Row>
              <Row style={{ gap: 6 }}>
                <View style={{ width: 8, height: 8, borderRadius: 4, backgroundColor: colors.warning }} />
                <T variant="small">Impayé {formatFCFA(data!.unpaidInPeriod)}</T>
              </Row>
            </Row>
          </>
        )}
      </Card>

      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.md }}>
        <Stat icon="receipt-outline" label="Ventes" value={String(data?.count ?? 0)} sub={data?.pendingCount ? `dont ${data.pendingCount} en attente d’envoi` : 'toutes envoyées'} onPress={() => router.push('/sales')} />
        <Stat icon="wallet-outline" tone="warning" label="Impayés" value={String(data?.unpaidCount ?? 0)} sub={`${formatFCFA(data?.unpaidAmount ?? 0)} à encaisser`} onPress={() => router.push('/sales?filter=UNPAID')} />
        <Stat icon="cube-outline" label="Produits" value={String(data?.productsCount ?? 0)} sub={`${data?.lowStock ?? 0} sous le seuil`} onPress={() => router.push('/products')} />
        <Stat icon="warning-outline" tone="danger" label="Ruptures" value={String(data?.outOfStock ?? 0)} sub="à réapprovisionner" onPress={() => router.push('/products')} />
      </View>

      <View style={{ flexDirection: 'row', gap: 8 }}>
        {quick.map((q) => (
          <Pressable key={q.label} onPress={q.onPress} accessibilityRole="button" accessibilityLabel={q.label} style={{ flex: 1, alignItems: 'center', gap: 8 }}>
            <View style={{ width: 56, height: 56, borderRadius: 18, alignItems: 'center', justifyContent: 'center', backgroundColor: q.main ? colors.primary : colors.surfaceAlt }}>
              <Ionicons name={q.icon} size={24} color={q.main ? colors.onPrimary : colors.text} />
            </View>
            <Text style={{ fontFamily: fonts.semibold, fontSize: 12, lineHeight: 16, color: colors.text, textAlign: 'center' }}>{q.label}</Text>
          </Pressable>
        ))}
      </View>

      {(data?.outOfStock ?? 0) > 0 && (
        <Banner
          tone="danger"
          title={`${data!.outOfStock} produit${data!.outOfStock > 1 ? 's' : ''} en rupture`}
          message={data!.alerts.filter((p) => p.quantity <= 0).slice(0, 3).map((p) => p.name).join(', ')}
          action={<LinkText onPress={() => router.push('/products')}>Voir les produits</LinkText>}
        />
      )}
      {(data?.unpaidCount ?? 0) > 0 && (
        <Banner
          tone="warning"
          title={`${data!.unpaidCount} vente${data!.unpaidCount > 1 ? 's' : ''} impayée${data!.unpaidCount > 1 ? 's' : ''}`}
          message={`${formatFCFA(data!.unpaidAmount)} à encaisser.`}
          action={<LinkText onPress={() => router.push('/sales?filter=UNPAID')}>Voir les impayés</LinkText>}
        />
      )}

      <Card style={{ gap: spacing.lg }}>
        <SectionTitle right={<T variant="tiny" muted>FCFA</T>}>{period === 'today' ? 'Ventes de la semaine' : 'Ventes de la période'}</SectionTitle>
        <View style={{ flexDirection: 'row', alignItems: 'flex-end', height: 150, gap: data && data.series.length > 14 ? 2 : 8 }}>
          {data?.series.map((d, i) => {
            const few = data.series.length <= 14;
            return (
              <View key={i} style={{ flex: 1, alignItems: 'center', gap: 6 }} accessible accessibilityLabel={`${d.label} : ${formatFCFA(d.amount)}`}>
                <View style={{ width: '100%', maxWidth: 28, height: Math.max(4, (d.amount / max) * 110), borderTopLeftRadius: 6, borderTopRightRadius: 6, borderBottomLeftRadius: 2, borderBottomRightRadius: 2, backgroundColor: d.current ? colors.primary : colors.borderStrong }} />
                {(few || i % 5 === 0 || d.current) && (
                  <Text style={{ fontFamily: d.current ? fonts.bold : fonts.medium, fontSize: 11, color: d.current ? colors.text : colors.textMuted }}>{d.current && period === 'today' ? 'Auj.' : d.label}</Text>
                )}
              </View>
            );
          })}
        </View>
      </Card>

      {!!data?.top.length && (
        <View style={{ gap: 8 }}>
          <SectionTitle right={canReports ? <LinkText onPress={() => router.push('/top-products')}>Tout voir</LinkText> : undefined}>Meilleures ventes</SectionTitle>
          <Group>
            {data.top.map((t, i) => (
              <Row key={t.name} style={{ gap: 12, padding: 14, alignItems: 'flex-start' }}>
                <View style={{ width: 28, height: 28, borderRadius: 8, alignItems: 'center', justifyContent: 'center', backgroundColor: i === 0 ? colors.primarySoft : colors.surfaceAlt }}>
                  <Text style={{ fontFamily: fonts.displayBold, fontSize: 14, color: i === 0 ? colors.primaryText : colors.text }}>{i + 1}</Text>
                </View>
                <View style={{ flex: 1, gap: 8 }}>
                  <Row style={{ justifyContent: 'space-between' }}>
                    <T variant="h3" numberOfLines={1} style={{ flex: 1 }}>
                      {t.name}
                    </T>
                    <Amount value={t.amount} size="sm" />
                  </Row>
                  <View style={{ height: 8, borderRadius: 4, backgroundColor: colors.surfaceAlt, overflow: 'hidden' }}>
                    <View style={{ width: `${Math.round((100 * t.amount) / topMax)}%`, height: '100%', borderRadius: 4, backgroundColor: colors.primaryText }} />
                  </View>
                  <T variant="small" muted>
                    {t.quantity} vendus
                  </T>
                </View>
              </Row>
            ))}
          </Group>
        </View>
      )}

      <PeriodSheet
        visible={sheet}
        initial={custom}
        onClose={() => setSheet(false)}
        onApply={(from, to) => {
          setCustom({ from, to });
          setPeriod('custom');
          setSheet(false);
        }}
      />
    </Screen>
  );
}
