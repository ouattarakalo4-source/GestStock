import { router, useLocalSearchParams } from 'expo-router';
import { ScrollView, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { SyncTrack } from '@/components/SyncTrack';
import { Amount, Button, Card, Pill, Row, T, Thumb } from '@/components/ui';
import { getSale } from '@/db/repo';
import { useLocal } from '@/lib/hooks';
import { formatDateTime, paymentLabel } from '@/lib/util';
import { useSync } from '@/sync/SyncEngine';
import { colors, spacing } from '@/theme';

/** Confirmation après « Marquer comme payé / impayé ». */
export default function VenteEnregistree() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { data } = useLocal(['sale', id], () => getSale(id));
  const online = useSync((s) => s.online);
  if (!data) return <View style={{ flex: 1, backgroundColor: colors.background }} />;
  const { sale, items } = data;
  const articles = items.reduce((s, i) => s + i.quantity, 0);
  const paid = sale.payment_status === 'PAID';

  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: colors.background }}>
      <ScrollView contentContainerStyle={{ padding: spacing.page, gap: spacing.xl, paddingBottom: 32 }}>
        <View style={{ alignItems: 'center', gap: 14, paddingTop: 48 }}>
          <Thumb icon="checkmark" tone="success" size={80} />
          <T variant="h1" style={{ fontSize: 26 }}>
            Vente enregistrée
          </T>
          <Amount value={sale.total_amount} size="xl" />
          <Row>
            <Pill label={paid ? 'Payée' : 'Impayée'} tone={paid ? 'success' : 'warning'} />
            {paid && sale.payment_method ? <Pill label={paymentLabel(sale.payment_method)} dot={false} /> : null}
          </Row>
        </View>
        <Card style={{ gap: 14, padding: 20 }}>
          <SyncTrack status={sale.sync_status} />
          <T variant="small" muted>
            {sale.sync_status === 'SYNCED'
              ? 'Reçue et validée par le serveur.'
              : online
                ? 'Enregistrée sur ce téléphone. Elle part au serveur dans quelques secondes.'
                : 'Enregistrée sur ce téléphone. Elle partira au serveur dès que le réseau revient.'}
          </T>
        </Card>
        <Card style={{ gap: 6 }}>
          <Row style={{ justifyContent: 'space-between' }}>
            <T muted>Vente n°</T>
            <T variant="h3">{sale.reference}</T>
          </Row>
          <Row style={{ justifyContent: 'space-between' }}>
            <T muted>Date</T>
            <T variant="h3">{formatDateTime(sale.occurred_at)}</T>
          </Row>
          <Row style={{ justifyContent: 'space-between' }}>
            <T muted>Articles</T>
            <T variant="h3">{articles}</T>
          </Row>
        </Card>
        <View style={{ gap: 8 }}>
          <Button title="Nouvelle vente" icon="add" onPress={() => router.dismissTo('/(tabs)/caisse')} />
          <Button title="Voir le détail" kind="text" onPress={() => router.replace(`/sale/${sale.id}`)} />
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}
