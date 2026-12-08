import { Ionicons } from '@expo/vector-icons';
import { router, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { View } from 'react-native';

import { NetworkError, resetPassword } from '@/api/client';
import { AuthHeader } from '@/components/AuthHeader';
import { Banner, Button, Field, IconButton, Row, Screen, T } from '@/components/ui';
import { useSession } from '@/store/session';
import { colors } from '@/theme';

function Rule({ ok, label }: { ok: boolean; label: string }) {
  return (
    <Row style={{ gap: 8 }}>
      <Ionicons name={ok ? 'checkmark' : 'close'} size={16} color={ok ? colors.success : colors.textMuted} />
      <T variant="small" color={ok ? colors.text : colors.textMuted}>
        {label}
      </T>
    </Row>
  );
}

export default function NouveauMotDePasse() {
  const { token = '' } = useLocalSearchParams<{ token: string }>();
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [show, setShow] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const long = password.length >= 8;
  const digit = /\d/.test(password);
  const mismatch = confirm.length > 0 && confirm !== password;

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
      <View style={{ gap: 8 }}>
        <Field
          label="Nouveau mot de passe"
          icon="lock-closed-outline"
          value={password}
          onChangeText={setPassword}
          secureTextEntry={!show}
          autoComplete="new-password"
          autoFocus
          right={<IconButton icon={show ? 'eye-off-outline' : 'eye-outline'} label={show ? 'Masquer le mot de passe' : 'Afficher le mot de passe'} color={colors.textMuted} onPress={() => setShow(!show)} />}
        />
        <Rule ok={long} label="8 caractères minimum" />
        <Rule ok={digit} label="Au moins un chiffre (conseillé)" />
      </View>
      <Field
        label="Confirmer le mot de passe"
        icon="lock-closed-outline"
        value={confirm}
        onChangeText={setConfirm}
        secureTextEntry={!show}
        error={mismatch ? 'Les deux mots de passe sont différents.' : null}
      />
      <T variant="small" muted>
        Vos autres appareils seront déconnectés. Les ventes non envoyées sur ces appareils restent en attente jusqu’à la reconnexion.
      </T>
      {error && <Banner tone="danger" title="Mot de passe non enregistré" message={error} />}
      <Button title="Enregistrer le mot de passe" onPress={save} loading={loading} disabled={!long || confirm !== password} />
      {error?.includes('expiré') && <Button title="Demander un nouveau code" kind="ghost" onPress={() => router.replace('/mot-de-passe-oublie')} />}
    </Screen>
  );
}
