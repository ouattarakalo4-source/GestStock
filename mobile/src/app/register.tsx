import { API_URL } from '@/lib/util';
import { useState } from 'react';

import { NetworkError, register } from '@/api/client';
import { Button, Field, Screen, T } from '@/components/ui';
import { useSession } from '@/store/session';
import { colors } from '@/theme';

export default function RegisterScreen() {
  const [form, setForm] = useState({
    display_name: '',
    identifier: '',
    password: '',
    organization_name: '',
    store_name: 'Ma boutique principale',
    store_activity: '',
  });
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const set = (k: keyof typeof form) => (v: string) => setForm((f) => ({ ...f, [k]: v }));

  const submit = async () => {
    setError(null);
    if (form.password.length < 8) return setError('Le mot de passe doit contenir au moins 8 caractères');
    setLoading(true);
    try {
      const id = form.identifier.trim();
      await register({
        display_name: form.display_name.trim(),
        ...(id.includes('@') ? { email: id } : { phone: id }),
        password: form.password,
        organization_name: form.organization_name.trim() || form.display_name.trim(),
        store_name: form.store_name.trim(),
        store_activity: form.store_activity.trim() || undefined,
      });
      await useSession.getState().refreshMe();
      useSession.setState({ phase: 'signedIn' });
    } catch (e) {
      setError(e instanceof NetworkError ? `Serveur injoignable. Connexion Internet requise pour créer un compte.${__DEV__ ? `\n(${API_URL})` : ''}` : (e as Error).message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <Screen edges={['bottom']}>
      <T muted>Seules les informations nécessaires à votre activité sont demandées.</T>
      <Field label="Votre nom (affiché aux vendeurs)" value={form.display_name} onChangeText={set('display_name')} />
      <Field
        label="E-mail ou téléphone"
        value={form.identifier}
        onChangeText={set('identifier')}
        autoCapitalize="none"
        keyboardType="email-address"
      />
      <Field label="Mot de passe (8 caractères min.)" value={form.password} onChangeText={set('password')} secureTextEntry />
      <Field label="Nom de l'entreprise" value={form.organization_name} onChangeText={set('organization_name')} />
      <Field label="Nom de la boutique" value={form.store_name} onChangeText={set('store_name')} />
      <Field
        label="Activité (facultatif)"
        value={form.store_activity}
        onChangeText={set('store_activity')}
        placeholder="Alimentation, cosmétiques, quincaillerie…"
      />
      {error && <T color={colors.danger}>{error}</T>}
      <Button
        title="Créer mon compte"
        onPress={submit}
        loading={loading}
        disabled={!form.display_name || !form.identifier || !form.password || !form.store_name}
      />
    </Screen>
  );
}
