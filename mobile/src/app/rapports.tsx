import { Ionicons } from '@expo/vector-icons';
import { useQuery } from '@tanstack/react-query';
import { File, Paths } from 'expo-file-system';
import { router } from 'expo-router';
import * as Sharing from 'expo-sharing';
import { useState } from 'react';
import { ActivityIndicator, Text, View } from 'react-native';

import { authorizedDownload, fetchPeriodReport, NetworkError, type PeriodReport, type ReportPeriod } from '@/api/client';
import { Amount, Banner, Button, Card, Empty, Group, IconButton, LinkText, Pill, Row, Screen, SectionTitle, Segmented, T } from '@/components/ui';
import { track } from '@/lib/usage';
import { formatFCFA } from '@/lib/util';
import { useCan, useCurrentStore, useSession } from '@/store/session';
import { colors, fonts, radius, spacing } from '@/theme';

const iso = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;

function shift(d: Date, period: ReportPeriod, step: number): Date {
  if (period === 'week') return new Date(d.getFullYear(), d.getMonth(), d.getDate() + 7 * step);
  return new Date(d.getFullYear(), d.getMonth() + step, 1);
}

/** Premier jour de la période suivante : sert à griser « suivant » quand elle est dans le futur. */
function nextStart(d: Date, period: ReportPeriod): Date {
  if (period === 'month') return new Date(d.getFullYear(), d.getMonth() + 1, 1);
  const monday = new Date(d.getFullYear(), d.getMonth(), d.getDate() - ((d.getDay() + 6) % 7));
  return new Date(monday.getFullYear(), monday.getMonth(), monday.getDate() + 7);
}

function Evolution({ pct }: { pct: number | null }) {
  if (pct === null) return <Pill label="Pas de comparaison" tone="neutral" dot={false} />;
  const up = pct >= 0;
  return <Pill label={`${up ? '+' : ''}${pct.toLocaleString('fr-FR')} % vs avant`} tone={up ? 'success' : 'danger'} dot={false} />;
}

function Kpi({ label, value, sub, tone }: { label: string; value: React.ReactNode; sub?: string; tone?: string }) {
  return (
    <View style={{ flex: 1, minWidth: '46%', padding: 14, gap: 4, borderRadius: radius.lg, backgroundColor: colors.surface }}>
      <T variant="small" muted>
        {label}
      </T>
      {typeof value === 'string' ? <T variant="h2" color={tone}>{value}</T> : value}
      {sub ? (
        <T variant="tiny" muted>
          {sub}
        </T>
      ) : null}
    </View>
  );
}

function Bars({ r }: { r: PeriodReport }) {
  const max = Math.max(1, ...r.days.map((d) => d.amount));
  const few = r.days.length <= 7;
  const today = iso(new Date());
  return (
    <View style={{ flexDirection: 'row', alignItems: 'flex-end', height: 140, gap: few ? 8 : 2 }}>
      {r.days.map((d) => {
        const current = d.day === today;
        const dayNum = Number(d.day.slice(8));
        return (
          <View key={d.day} style={{ flex: 1, alignItems: 'center', gap: 6 }} accessible accessibilityLabel={`${d.label} : ${formatFCFA(d.amount)}, ${d.count} ventes`}>
            <View
              style={{
                width: '100%',
                maxWidth: 28,
                height: Math.max(3, (d.amount / max) * 100),
                borderTopLeftRadius: few ? 6 : 2,
                borderTopRightRadius: few ? 6 : 2,
                backgroundColor: current ? colors.primary : d.amount ? colors.primaryText : colors.borderStrong,
                opacity: current || !d.amount ? 1 : 0.75,
              }}
            />
            {(few || dayNum === 1 || dayNum % 7 === 1) && (
              <Text style={{ fontFamily: current ? fonts.bold : fonts.medium, fontSize: 11, color: current ? colors.text : colors.textMuted }}>
                {few ? d.label.slice(0, 3) : dayNum}
              </Text>
            )}
          </View>
        );
      })}
    </View>
  );
}

function ShareRow({ label, sub, amount, share }: { label: string; sub: string; amount: number; share: number }) {
  return (
    <View style={{ padding: 14, gap: 8 }}>
      <Row style={{ justifyContent: 'space-between' }}>
        <View style={{ flex: 1 }}>
          <T variant="h3" numberOfLines={1}>
            {label}
          </T>
          <T variant="small" muted>
            {sub}
          </T>
        </View>
        <Amount value={amount} size="sm" />
      </Row>
      <View style={{ height: 6, borderRadius: 3, backgroundColor: colors.surfaceAlt, overflow: 'hidden' }}>
        <View style={{ width: `${Math.round(Math.min(1, share) * 100)}%`, height: '100%', backgroundColor: colors.primaryText }} />
      </View>
    </View>
  );
}

/** Rapports de la semaine et du mois (T35) : en ligne, calculés par le serveur sur toutes les ventes synchronisées. */
export default function Rapports() {
  const store = useCurrentStore();
  const me = useSession((s) => s.me);
  const canAudit = useCan('audit.read');
  const canExport = !!me?.plan.features?.export;
  const [period, setPeriod] = useState<ReportPeriod>('week');
  const [ref, setRef] = useState(new Date());
  const [exporting, setExporting] = useState<'pdf' | 'xlsx' | null>(null);
  const [exportError, setExportError] = useState<string | null>(null);

  const date = iso(ref);
  const { data: r, error, isLoading, refetch, isRefetching } = useQuery({
    queryKey: ['period-report', store?.id, period, date],
    queryFn: () => fetchPeriodReport(store!.id, period, date),
    enabled: !!store,
    retry: false,
  });
  const nextDisabled = nextStart(ref, period) > new Date();

  const doExport = async (format: 'pdf' | 'xlsx') => {
    if (!store) return;
    setExporting(format);
    setExportError(null);
    try {
      const { url, headers } = await authorizedDownload(`/stores/${store.id}/reports/period/export?period=${period}&date=${date}&format=${format}`);
      const name = `geststock-rapport-${date}-${period === 'week' ? 'semaine' : 'mois'}.${format}`;
      const file = await File.downloadFileAsync(url, new File(Paths.cache, name), { headers, idempotent: true });
      if (!(await Sharing.isAvailableAsync())) throw new Error('Le partage de fichiers n’est pas disponible sur ce téléphone.');
      await Sharing.shareAsync(file.uri, {
        mimeType: format === 'pdf' ? 'application/pdf' : 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        dialogTitle: 'Enregistrer ou envoyer le rapport',
      });
      void track(`action:rapport_export_${format}`);
    } catch (e) {
      const msg = e instanceof Error ? e.message : String(e);
      setExportError(
        e instanceof NetworkError
          ? 'Connexion Internet requise pour exporter.'
          : /\b402\b/.test(msg)
            ? 'L’export PDF et Excel n’est pas inclus dans votre offre.'
            : 'Export impossible. Vérifiez la connexion et réessayez.',
      );
    } finally {
      setExporting(null);
    }
  };

  return (
    <Screen edges={['bottom']}>
      <Segmented
        options={[
          { value: 'week', label: 'Semaine' },
          { value: 'month', label: 'Mois' },
        ]}
        value={period}
        onChange={(p) => {
          setPeriod(p);
          setRef(new Date());
        }}
      />
      <Row style={{ justifyContent: 'space-between' }}>
        <IconButton icon="chevron-back" label="Période précédente" onPress={() => setRef(shift(ref, period, -1))} />
        <T variant="h3" style={{ flex: 1, textAlign: 'center' }}>
          {r?.label ?? ' '}
        </T>
        <View style={{ opacity: nextDisabled ? 0.3 : 1 }}>
          <IconButton icon="chevron-forward" label="Période suivante" onPress={() => !nextDisabled && setRef(shift(ref, period, 1))} />
        </View>
      </Row>

      {isLoading ? (
        <ActivityIndicator color={colors.primaryText} style={{ marginTop: spacing.xl }} />
      ) : error ? (
        <Banner
          tone="danger"
          title="Rapport indisponible"
          message={
            error instanceof NetworkError
              ? 'Connexion Internet requise : les rapports sont calculés sur toutes les ventes de la boutique. Les chiffres du jour restent sur l’Accueil.'
              : (error as Error).message
          }
          action={<Button title="Réessayer" kind="secondary" size="md" loading={isRefetching} onPress={() => void refetch()} />}
        />
      ) : r && r.sales_count === 0 && r.cancelled_count === 0 && r.movements.length === 0 ? (
        <Empty icon="document-text-outline" title="Aucune activité sur cette période" hint="Les ventes et mouvements de stock enregistrés apparaîtront ici." />
      ) : r ? (
        <>
          <Card style={{ gap: 8 }}>
            <T variant="small" muted>
              Chiffre d’affaires
            </T>
            <Amount value={r.sales_amount} size="xl" />
            <Row style={{ gap: 8, flexWrap: 'wrap' }}>
              <Evolution pct={r.evolution_amount_pct} />
              <T variant="small" muted>
                Avant : {formatFCFA(r.previous_sales_amount)}
              </T>
            </Row>
          </Card>

          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 10 }}>
            <Kpi label="Encaissé" value={formatFCFA(r.paid_amount)} />
            <Kpi label="Impayé" value={formatFCFA(r.unpaid_amount)} tone={r.unpaid_amount ? colors.warning : undefined} />
            <Kpi label="Ventes" value={String(r.sales_count)} sub={`Panier moyen ${formatFCFA(r.average_basket)}`} />
            <Kpi
              label="Annulées"
              value={String(r.cancelled_count)}
              sub={r.cancelled_count ? formatFCFA(r.cancelled_amount) : `${r.items_sold} articles vendus`}
            />
          </View>

          <Card style={{ gap: spacing.lg }}>
            <SectionTitle right={<T variant="tiny" muted>FCFA</T>}>Ventes par jour</SectionTitle>
            <Bars r={r} />
          </Card>

          {r.payment_methods.length > 0 && (
            <View style={{ gap: 8 }}>
              <SectionTitle>Moyens de paiement</SectionTitle>
              <Group>
                {r.payment_methods.map((p) => (
                  <ShareRow key={p.label} label={p.label} sub={`${p.count} vente${p.count > 1 ? 's' : ''}`} amount={p.amount} share={r.sales_amount ? p.amount / r.sales_amount : 0} />
                ))}
              </Group>
            </View>
          )}

          {r.top_products.length > 0 && (
            <View style={{ gap: 8 }}>
              <SectionTitle right={<LinkText onPress={() => router.push('/top-products')}>Classement complet</LinkText>}>Produits les plus vendus</SectionTitle>
              <Group>
                {r.top_products.slice(0, 5).map((p) => (
                  <ShareRow key={p.rank} label={`${p.rank}. ${p.name}`} sub={`${p.quantity} vendus · ${Math.round(p.share * 100)} % du CA`} amount={p.amount} share={p.share} />
                ))}
              </Group>
            </View>
          )}

          {r.sellers.length > 1 && (
            <View style={{ gap: 8 }}>
              <SectionTitle>Vendeurs</SectionTitle>
              <Group>
                {r.sellers.map((s) => (
                  <ShareRow key={s.name} label={s.name} sub={`${s.count} vente${s.count > 1 ? 's' : ''}`} amount={s.amount} share={r.sales_amount ? s.amount / r.sales_amount : 0} />
                ))}
              </Group>
            </View>
          )}

          <View style={{ gap: 8 }}>
            <SectionTitle>Stock</SectionTitle>
            <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 10 }}>
              <Kpi label="Valeur (prix de vente)" value={formatFCFA(r.stock_value_sale)} sub={`Achat : ${formatFCFA(r.stock_value_purchase)}`} />
              <Kpi
                label="Alertes"
                value={`${r.out_of_stock_count} rupture${r.out_of_stock_count > 1 ? 's' : ''}`}
                tone={r.out_of_stock_count ? colors.dangerText : undefined}
                sub={`${r.low_stock_count} en stock bas · ${r.products_count} produits`}
              />
            </View>
            {r.movements.length > 0 && (
              <Group>
                {r.movements.map((m) => (
                  <Row key={m.type} style={{ justifyContent: 'space-between', padding: 14 }}>
                    <View>
                      <T>{m.label}</T>
                      <T variant="small" muted>
                        {m.count} mouvement{m.count > 1 ? 's' : ''}
                      </T>
                    </View>
                    <T variant="h3" color={m.quantity < 0 ? colors.textMuted : colors.success}>
                      {m.quantity > 0 ? '+' : ''}
                      {m.quantity}
                    </T>
                  </Row>
                ))}
              </Group>
            )}
          </View>

          <View style={{ gap: 10 }}>
            <SectionTitle>Exporter</SectionTitle>
            {canExport ? (
              <>
                <Row style={{ gap: 10 }}>
                  <View style={{ flex: 1 }}>
                    <Button title="PDF" icon="document-outline" kind="secondary" loading={exporting === 'pdf'} disabled={!!exporting} onPress={() => doExport('pdf')} />
                  </View>
                  <View style={{ flex: 1 }}>
                    <Button title="Excel" icon="grid-outline" kind="secondary" loading={exporting === 'xlsx'} disabled={!!exporting} onPress={() => doExport('xlsx')} />
                  </View>
                </Row>
                <T variant="tiny" muted>
                  PDF pour lire ou imprimer ; Excel avec le détail de chaque vente.
                </T>
              </>
            ) : (
              <Row style={{ gap: 10, padding: 14, borderRadius: radius.lg, borderWidth: 1, borderColor: colors.border }}>
                <Ionicons name="lock-closed-outline" size={20} color={colors.textMuted} />
                <View style={{ flex: 1 }}>
                  <T variant="h3">Export PDF et Excel</T>
                  <T variant="small" muted>
                    Non inclus dans l’offre {me?.plan.name ?? 'actuelle'}.
                  </T>
                </View>
                <Pill label="Offre supérieure" tone="neutral" dot={false} />
              </Row>
            )}
            {exportError && <Banner tone="danger" title="Export impossible" message={exportError} />}
          </View>
        </>
      ) : null}

      {canAudit && <Button title="Journal des actions" icon="list-outline" kind="ghost" onPress={() => router.push('/journal')} />}
    </Screen>
  );
}
