import { router } from 'expo-router';
import { useState } from 'react';
import { View } from 'react-native';

import { login, NetworkError } from '@/api/client';
import { AuthHeader } from '@/components/AuthHeader';
import { Sheet } from '@/components/Sheet';
import { Banner, Button, Field, IconButton, LinkText, Row, Screen, T } from '@/components/ui';
import { API_URL } from '@/lib/util';
import { useSession } from '@/store/session';
import { colors, spacing } from '@/theme';

export default function LoginScreen() {
  const [identifier, setIdentifier] = useState('');
  const [password, setPassword] = useState('');
  const [show, setShow] = useState(false);
  const [forgot, setForgot] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const submit = async () => {
    setError(null);
    setLoading(true);
    try {
      await login(identifier.trim(), password);
      await useSession.getState().refreshMe();
      useSession.setState({ phase: 'signedIn' });
    } catch (e) {
      setError(
        e instanceof NetworkError
          ? `Serveur injoignable. Une connexion Internet est nécessaire la première fois.${__DEV__ ? `\n(${API_URL})` : ''}`
          : e instanceof Error ? e.message : 'Erreur inconnue',
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <Screen edges={['top', 'bottom']}>
      <AuthHeader title="Connexion" subtitle="Retrouvez votre boutique et vos ventes." />
      <Field
        label="Téléphone ou e-mail"
        icon="person-outline"
        value={identifier}
        onChangeText={setIdentifier}
        autoCapitalize="none"
        autoComplete="username"
        keyboardType="email-address"
        placeholder="07 00 00 00 00"
      />
      <View style={{ gap: 0 }}>
        <Field
          label="Mot de passe"
          icon="lock-closed-outline"
          value={password}
          onChangeText={setPassword}
          secureTextEntry={!show}
          autoComplete="current-password"
          placeholder="••••••••"
          onSubmitEditing={submit}
          right={<IconButton icon={show ? 'eye-off-outline' : 'eye-outline'} label={show ? 'Masquer le mot de passe' : 'Afficher le mot de passe'} color={colors.textMuted} onPress={() => setShow(!show)} />}
        />
        <Row style={{ justifyContent: 'flex-end' }}>
          <LinkText onPress={() => setForgot(true)}>Mot de passe oublié ?</LinkText>
        </Row>
      </View>
      {error && <Banner tone="danger" title="Connexion impossible" message={error} />}
      <Button title="Se connecter" onPress={submit} loading={loading} disabled={!identifier || !password} />
      <Row style={{ justifyContent: 'center', marginTop: spacing.sm }}>
        <T variant="small" muted>
          Pas encore de compte ?
        </T>
        <LinkText onPress={() => router.replace('/register')}>Créer un compte</LinkText>
      </Row>

      <Sheet visible={forgot} onClose={() => setForgot(false)}>
        <T variant="h2">Mot de passe oublié</T>
        <T muted>
          La réinitialisation par code à 6 chiffres, envoyé par SMS ou par e-mail, arrive dans une prochaine version.
        </T>
        <Banner
          tone="info"
          title="En attendant"
          message="Si vous êtes caissier ou gérant, demandez au propriétaire de la boutique. Sinon, contactez l’assistance GestStock."
        />
        <Button title="Compris" kind="ghost" onPress={() => setForgot(false)} />
      </Sheet>
    </Screen>
  );
}
