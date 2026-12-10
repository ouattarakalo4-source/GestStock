import { router } from 'expo-router';
import { useState } from 'react';
import { View } from 'react-native';

import { cancelAccountDeletion, NetworkError } from '@/api/client';
import { Banner, Button, Screen, T, Thumb } from '@/components/ui';
import { useSession } from '@/store/session';
import { SyncEngine } from '@/sync/SyncEngine';

/** Affiché au propriétaire qui se reconnecte pendant le délai de grâce d'une suppression. */
export function DeletionPending({ date }: { date: string }) {
  const me = useSession((s) => s.me);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const when = new Date(date).toLocaleDateString('fr-FR', { day: 'numeric', month: 'long', year: 'numeric' });

  const cancel = async () => {
    setLoading(true);
    setError(null);
    try {
      await cancelAccountDeletion();
      await useSession.getState().refreshMe();
      SyncEngine.trigger('deletion-cancelled');
    } catch (e) {
      setError(e instanceof NetworkError ? 'Connexion Internet requise pour annuler.' : (e as Error).message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <Screen edges={['top', 'bottom']}>
      <View style={{ alignItems: 'center', gap: 12, paddingTop: 24 }}>
        <Thumb icon="time-outline" tone="danger" size={64} />
        <T variant="h1" style={{ textAlign: 'center' }}>
          Suppression programmée
        </T>
        <T muted style={{ textAlign: 'center' }}>
          « {me?.organization_name} » et tout son contenu seront effacés le {when}. D’ici là, la boutique est fermée : personne ne peut
          vendre ni se connecter, sauf vous.
        </T>
      </View>
      {error && <Banner tone="danger" title="Suppression non annulée" message={error} />}
      <Button title="Annuler la suppression" icon="refresh" loading={loading} onPress={cancel} />
      <Button title="Télécharger mes données" icon="download-outline" kind="secondary" onPress={() => router.push('/compte')} />
      <Button title="Se déconnecter" kind="ghost" onPress={() => void useSession.getState().signOut()} />
    </Screen>
  );
}
