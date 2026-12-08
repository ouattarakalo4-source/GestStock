import { Ionicons } from '@expo/vector-icons';
import { View } from 'react-native';

import { Card, Pill, Row, Screen, T } from '@/components/ui';
import { useSession } from '@/store/session';
import { colors, radius } from '@/theme';

function Feature({ label, on = true }: { label: string; on?: boolean }) {
  return (
    <Row style={{ gap: 10 }}>
      <Ionicons name={on ? 'checkmark' : 'lock-closed'} size={16} color={on ? colors.success : colors.textMuted} />
      <T variant="small" color={on ? colors.text : colors.textMuted}>
        {label}
      </T>
    </Row>
  );
}

/** Offre actuelle (lue sur le serveur) et offres à venir. Rien n'est facturé depuis l'application. */
export default function Abonnement() {
  const plan = useSession((s) => s.me?.plan);
  if (!plan) return null;
  const multi = plan.max_stores > 1;
  return (
    <Screen edges={['bottom']}>
      <T muted>
        GestStock est gratuit pendant le lancement. Les offres payantes arriveront plus tard ; rien ne sera facturé sans votre accord.
      </T>
      <Card style={{ gap: 14, padding: 20, borderWidth: 2, borderColor: colors.primaryText }}>
        <Row style={{ justifyContent: 'space-between' }}>
          <T variant="h2">{plan.name}</T>
          <Pill label="Votre offre" tone="success" />
        </Row>
        <View style={{ gap: 8 }}>
          <Feature label={`${plan.max_stores} boutique${multi ? 's' : ''}`} />
          <Feature label={`${plan.max_users_per_store} utilisateur${plan.max_users_per_store > 1 ? 's' : ''} par boutique`} />
          <Feature label="Ventes, stock et synchronisation hors ligne" />
          <Feature label="Plusieurs boutiques" on={multi} />
        </View>
      </Card>
      <Card style={{ gap: 12, padding: 20, borderRadius: radius.lg, borderWidth: 1, borderColor: colors.borderStrong }}>
        <Row style={{ justifyContent: 'space-between' }}>
          <T variant="h2">Offres à venir</T>
          <Pill label="Bientôt" dot={false} />
        </Row>
        <T variant="small" muted>
          Prévues après le lancement : plusieurs boutiques, une équipe plus grande, des rapports détaillés et des exports.
        </T>
      </Card>
    </Screen>
  );
}
