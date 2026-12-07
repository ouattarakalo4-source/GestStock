import { Ionicons } from '@expo/vector-icons';
import { router } from 'expo-router';
import { Image, View } from 'react-native';

import { Button, Card, Row, Screen, T, type IconName } from '@/components/ui';
import { colors, radius, spacing } from '@/theme';

const BENEFITS: { icon: IconName; title: string; text: string }[] = [
  { icon: 'cloud-offline-outline', title: 'Fonctionne sans Internet', text: 'Vendez même quand le réseau coupe. Tout se synchronise au retour de la connexion.' },
  { icon: 'barcode-outline', title: 'Scan des codes-barres', text: 'Ajoutez vos produits et encaissez en un geste avec la caméra.' },
  { icon: 'stats-chart-outline', title: 'Suivez votre commerce', text: 'Stock, ventes du jour, impayés et meilleures ventes en un coup d’œil.' },
  { icon: 'storefront-outline', title: 'Une ou plusieurs boutiques', text: 'Chaque boutique garde son stock, ses ventes et ses vendeurs.' },
];

/** Page d'accueil affichée avant la connexion. */
export default function Welcome() {
  return (
    <Screen edges={['top', 'bottom']}>
      <View style={{ alignItems: 'center', gap: spacing.md, marginTop: spacing.xl }}>
        <View style={{ backgroundColor: '#FFFFFF', borderRadius: 28, padding: 10 }}>
          <Image source={require('../../assets/logo.png')} style={{ width: 120, height: 120 }} accessibilityLabel="Logo GestStock" />
        </View>
        <T variant="h1" style={{ textAlign: 'center' }}>
          Gérez votre boutique{'\n'}depuis votre téléphone
        </T>
        <T muted style={{ textAlign: 'center' }}>
          Stock, caisse et ventes pour les commerçants de Côte d’Ivoire. Gratuit.
        </T>
      </View>

      <View style={{ gap: spacing.sm, marginVertical: spacing.md }}>
        {BENEFITS.map((b) => (
          <Card key={b.title} style={{ flexDirection: 'row', gap: spacing.md, alignItems: 'flex-start', paddingVertical: spacing.md }}>
            <View style={{ backgroundColor: colors.accent, borderRadius: radius.sm, padding: 8 }}>
              <Ionicons name={b.icon} size={22} color={colors.primary} />
            </View>
            <View style={{ flex: 1, gap: 2 }}>
              <T variant="h3">{b.title}</T>
              <T variant="small" muted>
                {b.text}
              </T>
            </View>
          </Card>
        ))}
      </View>

      <Button title="Créer mon compte gratuit" onPress={() => router.push('/register')} />
      <Button title="J’ai déjà un compte" kind="ghost" onPress={() => router.push('/login')} />
      <Row style={{ justifyContent: 'center', marginTop: spacing.sm }}>
        <Ionicons name="shield-checkmark-outline" size={14} color={colors.textMuted} />
        <T variant="small" muted>
          Aucune donnée de vos clients n’est collectée.
        </T>
      </Row>
    </Screen>
  );
}
