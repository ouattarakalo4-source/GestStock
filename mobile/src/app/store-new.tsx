import { router } from 'expo-router';
import { useState } from 'react';

import { ApiError, createStore, NetworkError } from '@/api/client';
import { Banner, Button, Field, Screen, T } from '@/components/ui';
import { useSession } from '@/store/session';
import { SyncEngine } from '@/sync/SyncEngine';

/** Création de boutique : nécessite Internet (contrôle du forfait côté serveur). */
export default function NewStore() {
  const [name, setName] = useState('');
  const [address, setAddress] = useState('');
  const [activity, setActivity] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const submit = async () => {
    setError(null);
    setLoading(true);
    try {
      const store = await createStore({ name: name.trim(), address: address.trim() || undefined, activity_category: activity.trim() || undefined });
      await useSession.getState().refreshMe();
      await useSession.getState().setStore(store.id);
      SyncEngine.trigger('store');
      router.back();
    } catch (e) {
      if (e instanceof NetworkError) setError('Connexion Internet requise pour créer une boutique.');
      else if (e instanceof ApiError && e.status === 402) setError(`${e.message}. Les forfaits supérieurs seront proposés prochainement.`);
      else setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <Screen edges={['bottom']}>
      <T muted>Chaque boutique a son propre stock, ses ventes et son équipe. Création possible seulement en ligne.</T>
      <Field label="Nom de la boutique *" value={name} onChangeText={setName} placeholder="ex. Boutique Cocody" />
      <Field label="Quartier ou adresse (facultatif)" value={address} onChangeText={setAddress} placeholder="ex. Cocody, Riviera 2" />
      <Field label="Activité (facultatif)" value={activity} onChangeText={setActivity} placeholder="ex. Alimentation générale" />
      {error && <Banner tone="danger" title="Boutique non créée" message={error} />}
      <Button title="Créer la boutique" onPress={submit} loading={loading} disabled={name.trim().length < 2} />
    </Screen>
  );
}
