import { router } from 'expo-router';
import { useEffect, useState } from 'react';
import { View } from 'react-native';

import { login, NetworkError } from '@/api/client';
import { AuthHeader } from '@/components/AuthHeader';
import { Banner, Button, Field, IconButton, LinkText, Row, Screen, T } from '@/components/ui';
import { getApiUrl, IS_TEST_BUILD } from '@/lib/util';
import { ServerSetting } from '@/components/ServerSetting';
import { kvGet } from '@/db/database';
import { countUnsentOps, useSession } from '@/store/session';
import { colors, spacing } from '@/theme';

export default function LoginScreen() {
  const [identifier, setIdentifier] = useState('');
  const [password, setPassword] = useState('');
  const [show, setShow] = useState(false);
  const [unsent, setUnsent] = useState(0);

  // Session expirée avec des opérations non envoyées : on les garde et on le dit.
  useEffect(() => {
    (async () => {
      if (await kvGet('locked_user')) setUnsent(await countUnsentOps());
    })();
  }, []);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const submit = async () => {
    setError(null);
    setLoading(true);
    try {
      await login(identifier.trim(), password);
      await useSession.getState().completeSignIn();
    } catch (e) {
      setError(
        e instanceof NetworkError
          ? `Serveur injoignable. Une connexion Internet est nécessaire la première fois.${IS_TEST_BUILD ? `\n(${getApiUrl()})` : ''}`
          : e instanceof Error ? e.message : 'Erreur inconnue',
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <Screen edges={['top', 'bottom']}>
      <AuthHeader title="Connexion" subtitle="Retrouvez votre boutique et vos ventes." />
      {unsent > 0 && (
        <Banner
          tone="warning"
          title="Session expirée"
          message={`${unsent} opération${unsent > 1 ? 's' : ''} non envoyée${unsent > 1 ? 's sont conservées' : ' est conservée'} sur ce téléphone. Reconnectez-vous avec le même compte pour les envoyer.`}
        />
      )}
      <Field
        testID="connexion-identifiant"
        label="Téléphone ou e-mail"
        icon="person-outline"
        value={identifier}
        onChangeText={setIdentifier}
        autoCapitalize="none"
        autoCorrect={false}
        spellCheck={false}
        autoComplete="username"
        textContentType="username"
        keyboardType="email-address"
        placeholder="07 00 00 00 00"
      />
      <View style={{ gap: 0 }}>
        <Field
          testID="connexion-mot-de-passe"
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
          <LinkText onPress={() => router.push({ pathname: '/mot-de-passe-oublie', params: identifier ? { identifier } : {} })}>Mot de passe oublié ?</LinkText>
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

      <ServerSetting />
    </Screen>
  );
}
