import { router, useLocalSearchParams } from 'expo-router';
import { useMemo, useState } from 'react';

import { NetworkError, resetPassword } from '@/api/client';
import { AuthHeader } from '@/components/AuthHeader';
import { NewPasswordFields, newPasswordReady } from '@/components/PasswordStrength';
import { Banner, Button, Screen, T } from '@/components/ui';
import { evaluatePassword, personalTokens } from '@/lib/passwordStrength';
import { useSession } from '@/store/session';

export default function NouveauMotDePasse() {
  const { token = '', identifier = '' } = useLocalSearchParams<{ token: string; identifier?: string }>();
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  // Le serveur vérifie aussi le nom et la boutique du compte ; ici, seul l'identifiant saisi est connu.
  const personal = useMemo(() => personalTokens(identifier), [identifier]);
  const evaluation = useMemo(() => evaluatePassword(password, personal), [password, personal]);

  const save = async () => {
    setError(null);
    setLoading(true);
    try {
      await resetPassword(token, password);
      await useSession.getState().completeSignIn();
    } catch (e) {
      setError(e instanceof NetworkError ? 'Serveur injoignable. Vérifiez votre connexion.' : (e as Error).message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <Screen edges={['top', 'bottom']}>
      <AuthHeader title="Nouveau mot de passe" subtitle="Code vérifié. Choisissez un mot de passe que vous n’utilisez pas ailleurs." />
      <NewPasswordFields
        label="Nouveau mot de passe"
        password={password}
        onChangePassword={setPassword}
        confirm={confirm}
        onChangeConfirm={setConfirm}
        personal={personal}
        autoFocus
      />
      <T variant="small" muted>
        Vos autres appareils seront déconnectés. Les ventes non envoyées sur ces appareils restent en attente jusqu’à la reconnexion.
      </T>
      {error && <Banner tone="danger" title="Mot de passe non enregistré" message={error} />}
      <Button title="Enregistrer le mot de passe" onPress={save} loading={loading} disabled={!newPasswordReady(evaluation, password, confirm)} />
      {error?.includes('expiré') && <Button title="Demander un nouveau code" kind="ghost" onPress={() => router.replace('/mot-de-passe-oublie')} />}
    </Screen>
  );
}
