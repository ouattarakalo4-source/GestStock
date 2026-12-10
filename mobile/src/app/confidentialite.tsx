import { ActivityIndicator } from 'react-native';

import { NetworkError } from '@/api/client';
import { Markdown } from '@/components/Markdown';
import { Banner, Button, Screen } from '@/components/ui';
import { usePrivacyPolicy } from '@/lib/policy';
import { colors } from '@/theme';

/** Politique de confidentialité, servie par le serveur (toujours alignée sur les durées réelles). */
export default function Confidentialite() {
  const { data, error, isLoading, refetch, isRefetching } = usePrivacyPolicy();
  return (
    <Screen edges={['bottom']}>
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
