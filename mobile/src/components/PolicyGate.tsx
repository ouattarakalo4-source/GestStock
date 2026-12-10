import { router } from 'expo-router';
import { useState } from 'react';
import { View } from 'react-native';

import { acceptPrivacyPolicy, NetworkError } from '@/api/client';
import { Banner, Button, Screen, T, Thumb } from '@/components/ui';
import { useSession } from '@/store/session';

/**
 * Demande d'accord sur la politique de confidentialité (jamais acceptée, ou nouvelle version).
 * « Plus tard » ne bloque pas la boutique (ex. hors ligne en pleine vente) : la demande revient
 * au prochain démarrage de l'app.
 */
export function PolicyGate({ version, onLater, isUpdate }: { version: string; onLater: () => void; isUpdate: boolean }) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const accept = async () => {
    setLoading(true);
    setError(null);
    try {
      await acceptPrivacyPolicy(version);
      await useSession.getState().refreshMe();
    } catch (e) {
      setError(e instanceof NetworkError ? 'Connexion Internet requise pour enregistrer votre accord.' : (e as Error).message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <Screen edges={['top', 'bottom']}>
      <View style={{ alignItems: 'center', gap: 12, paddingTop: 24 }}>
        <Thumb icon="shield-checkmark-outline" tone="brand" size={64} />
        <T variant="h1" style={{ textAlign: 'center' }}>
          {isUpdate ? 'Notre politique de confidentialité change' : 'Vos données et GestStock'}
        </T>
        <T muted style={{ textAlign: 'center' }}>
          GestStock ne garde aucune information sur vos clients et n’encaisse aucun paiement. Lisez ce que nous gardons sur vous et votre
          boutique, combien de temps, et vos droits.
        </T>
      </View>
      {error && <Banner tone="danger" title="Accord non enregistré" message={error} />}
      <Button title="Lire la politique" icon="document-text-outline" kind="secondary" onPress={() => router.push('/confidentialite')} />
      <Button title="J’ai lu et j’accepte" loading={loading} onPress={accept} />
      <Button title="Plus tard" kind="ghost" onPress={onLater} />
    </Screen>
  );
}
