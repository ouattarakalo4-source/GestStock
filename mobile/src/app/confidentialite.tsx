import { useEffect, useState } from 'react';
import { ActivityIndicator, Switch, View } from 'react-native';

import { NetworkError } from '@/api/client';
import { Markdown } from '@/components/Markdown';
import { Banner, Button, Card, Row, Screen, T } from '@/components/ui';
import { usePrivacyPolicy } from '@/lib/policy';
import { isUsageEnabled, setUsageEnabled } from '@/lib/usage';
import { colors, spacing } from '@/theme';

/** Choix « statistiques d'utilisation anonymes » : effet immédiat, gardé après déconnexion. */
function UsageChoice() {
  const [on, setOn] = useState<boolean | null>(null);
  useEffect(() => {
    void isUsageEnabled().then(setOn);
  }, []);
  if (on === null) return null;
  const toggle = (value: boolean) => {
    setOn(value);
    void setUsageEnabled(value);
  };
  return (
    <Card>
      <Row style={{ gap: spacing.md, alignItems: 'center' }}>
        <View style={{ flex: 1, gap: 2 }}>
          <T variant="h3" style={{ fontSize: 15 }}>
            Statistiques d’utilisation anonymes
          </T>
          <T variant="small" muted>
            Écrans ouverts, actions et erreurs de l’application, sans nom, téléphone, boutique ni contenu de vos ventes. Aide à améliorer GestStock.
          </T>
        </View>
        <Switch
          value={on}
          onValueChange={toggle}
          accessibilityLabel="Envoyer les statistiques d’utilisation anonymes"
          trackColor={{ true: colors.primary, false: colors.borderStrong }}
          thumbColor={on ? colors.primaryText : colors.surfaceAlt}
        />
      </Row>
    </Card>
  );
}

/** Politique de confidentialité, servie par le serveur (toujours alignée sur les durées réelles). */
export default function Confidentialite() {
  const { data, error, isLoading, refetch, isRefetching } = usePrivacyPolicy();
  return (
    <Screen edges={['bottom']}>
      <UsageChoice />
      {isLoading ? (
        <ActivityIndicator color={colors.primaryText} style={{ marginTop: 32 }} />
      ) : data ? (
        <>
          {data.offline && (
            <Banner tone="info" title="Copie enregistrée sur ce téléphone" message="Hors ligne : la version affichée est la dernière reçue." />
          )}
          <Markdown text={data.markdown} />
        </>
      ) : (
        <Banner
          tone="danger"
          title="Politique indisponible"
          message={error instanceof NetworkError ? 'Connexion Internet requise pour l’afficher la première fois.' : (error as Error)?.message}
          action={<Button title="Réessayer" kind="secondary" size="md" loading={isRefetching} onPress={() => void refetch()} />}
        />
      )}
    </Screen>
  );
}
