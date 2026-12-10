import { Ionicons } from '@expo/vector-icons';
import { router } from 'expo-router';
import { Image, Text, View } from 'react-native';

import { ServerSetting } from '@/components/ServerSetting';
import { Button, Card, Row, Screen, T, type IconName } from '@/components/ui';
import { colors, fonts, spacing } from '@/theme';

const BENEFITS: { icon: IconName; title: string; text: string }[] = [
  { icon: 'cart-outline', title: 'Vendez en quelques touches', text: 'Recherche, scan ou catégorie, puis panier.' },
  { icon: 'cube-outline', title: 'Suivez stock et impayés', text: 'Alertes de rupture et ventes à encaisser.' },
  { icon: 'cloud-offline-outline', title: 'Même sans réseau', text: 'Tout reste sur le téléphone, puis part au serveur.' },
  { icon: 'storefront-outline', title: 'Une ou plusieurs boutiques', text: 'Chaque boutique garde son stock, ses ventes et son équipe.' },
];

/** Page d'accueil affichée avant la connexion. */
export default function Welcome() {
  return (
    <Screen edges={['top', 'bottom']}>
      <Card style={{ gap: 20, padding: 20, paddingTop: 24, borderRadius: 28, marginTop: spacing.lg }}>
        <Row style={{ gap: 12 }}>
          <View style={{ width: 48, height: 48, borderRadius: 14, backgroundColor: '#FFFFFF', overflow: 'hidden' }}>
            <Image source={require('../../assets/logo-tile.png')} style={{ width: 48, height: 48 }} accessibilityLabel="Logo GestStock" />
          </View>
          <Text style={{ fontFamily: fonts.displayBold, fontSize: 20, color: colors.text }}>GestStock</Text>
        </Row>
        <Text accessibilityRole="header" style={{ fontFamily: fonts.displayBold, fontSize: 30, lineHeight: 36, letterSpacing: -0.6, color: colors.text }}>
          La caisse et le stock de votre boutique, dans votre poche.
        </Text>
        <View style={{ gap: 16 }}>
          {BENEFITS.map((b) => (
            <Row key={b.title} style={{ gap: 14, alignItems: 'flex-start' }}>
              <View style={{ width: 44, height: 44, borderRadius: 14, backgroundColor: colors.primarySoft, alignItems: 'center', justifyContent: 'center' }}>
                <Ionicons name={b.icon} size={22} color={colors.primaryText} />
              </View>
              <View style={{ flex: 1, gap: 2 }}>
                <T variant="h3">{b.title}</T>
                <T variant="small" muted>
                  {b.text}
                </T>
              </View>
            </Row>
          ))}
        </View>
      </Card>

      <View style={{ gap: 12, marginTop: spacing.sm }}>
        <Button title="Créer mon compte" onPress={() => router.push('/register')} />
        <Button title="J’ai déjà un compte" kind="ghost" onPress={() => router.push('/login')} />
      </View>
      <Row style={{ justifyContent: 'center', gap: 6 }}>
        <Ionicons name="shield-checkmark-outline" size={14} color={colors.textMuted} />
        <T variant="small" muted>
          Gratuit pendant le lancement. Aucune donnée sur vos acheteurs.
        </T>
      </Row>
      <ServerSetting />
    </Screen>
  );
}
