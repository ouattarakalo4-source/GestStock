import { router } from 'expo-router';
import { Image, View } from 'react-native';

import { colors, spacing } from '@/theme';

import { IconButton, T } from './ui';

/** En-tête des écrans Connexion / Inscription : retour (ou logo), titre, sous-titre. */
export function AuthHeader({ title, subtitle }: { title: string; subtitle: string }) {
  const canBack = router.canGoBack();
  return (
    <View style={{ gap: spacing.md, marginTop: spacing.lg, marginBottom: spacing.sm }}>
      {canBack ? (
        <View style={{ marginLeft: -12 }}>
          <IconButton icon="arrow-back" label="Retour" onPress={() => router.back()} />
        </View>
      ) : (
        <View style={{ width: 56, height: 56, borderRadius: 16, backgroundColor: '#FFFFFF', overflow: 'hidden', alignItems: 'center', justifyContent: 'center' }}>
          <Image source={require('../../assets/logo-tile.png')} style={{ width: 56, height: 56 }} accessibilityLabel="Logo GestStock" />
        </View>
      )}
      <T variant="h1" style={{ fontSize: 28, lineHeight: 34 }} >
        {title}
      </T>
      <T muted style={{ fontSize: 15, lineHeight: 22, color: colors.textMuted }}>
        {subtitle}
      </T>
    </View>
  );
}
