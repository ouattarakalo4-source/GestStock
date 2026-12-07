import { API_URL } from '@/lib/util';
import { router } from 'expo-router';
import { useState } from 'react';
import { Image, View } from 'react-native';

import { login, NetworkError } from '@/api/client';
import { Button, Field, Screen, T } from '@/components/ui';
import { useSession } from '@/store/session';
import { colors, spacing } from '@/theme';

export default function LoginScreen() {
  const [identifier, setIdentifier] = useState('');
  const [password, setPassword] = useState('');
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
          ? `Serveur injoignable. Connexion Internet requise pour la première connexion.${__DEV__ ? `\n(${API_URL})` : ''}`
          : e instanceof Error ? e.message : 'Erreur inconnue',
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <Screen edges={['bottom']}>
      <View style={{ alignItems: 'center', marginTop: spacing.md, marginBottom: spacing.lg, gap: spacing.sm }}>
        <View style={{ backgroundColor: '#FFFFFF', borderRadius: 24, padding: 8 }}>
          <Image source={require('../../assets/logo.png')} style={{ width: 140, height: 140 }} accessibilityLabel="Logo GestStock" />
        </View>
        <T muted style={{ textAlign: 'center' }}>
          Votre stock, vos ventes, même sans Internet.
        </T>
      </View>
      <Field
        label="E-mail ou téléphone"
        value={identifier}
        onChangeText={setIdentifier}
        autoCapitalize="none"
        keyboardType="email-address"
        placeholder="ex. 07 00 00 00 00"
      />
      <Field label="Mot de passe" value={password} onChangeText={setPassword} secureTextEntry placeholder="••••••••" />
      {error && <T color={colors.danger}>{error}</T>}
      <Button title="Se connecter" onPress={submit} loading={loading} disabled={!identifier || !password} />
      <Button title="Créer un compte" kind="ghost" onPress={() => router.push('/register')} />
    </Screen>
  );
}
