import { router, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { View } from 'react-native';

import { NetworkError, requestResetCode, type ResetChannel } from '@/api/client';
import { AuthHeader } from '@/components/AuthHeader';
import { Banner, Button, Field, Screen, Segmented, T } from '@/components/ui';

export default function MotDePasseOublie() {
  const params = useLocalSearchParams<{ identifier?: string }>();
  const [channel, setChannel] = useState<ResetChannel>(params.identifier?.includes('@') ? 'email' : 'sms');
  const [identifier, setIdentifier] = useState(params.identifier ?? '');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const send = async () => {
    setError(null);
    setLoading(true);
    try {
      await requestResetCode(identifier.trim(), channel);
      router.push({ pathname: '/code-verification', params: { identifier: identifier.trim(), channel } });
    } catch (e) {
      setError(e instanceof NetworkError ? 'Serveur injoignable. Une connexion Internet est nécessaire pour recevoir un code.' : (e as Error).message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <Screen edges={['top', 'bottom']}>
      <AuthHeader title="Mot de passe oublié" subtitle="Indiquez l’identifiant de votre compte. Nous y envoyons un code à 6 chiffres." />
      <View style={{ gap: 8 }}>
        <T variant="label" muted>
          Recevoir le code par
        </T>
        <Segmented<ResetChannel>
          value={channel}
          onChange={setChannel}
          options={[
            { value: 'sms', label: 'SMS' },
            { value: 'email', label: 'E-mail' },
          ]}
        />
      </View>
      <Field
        label="Téléphone ou e-mail du compte"
        icon={channel === 'sms' ? 'call-outline' : 'mail-outline'}
        value={identifier}
        onChangeText={setIdentifier}
        autoCapitalize="none"
        autoCorrect={false}
        spellCheck={false}
        autoComplete="username"
        textContentType="username"
        keyboardType={channel === 'sms' ? 'phone-pad' : 'email-address'}
        placeholder={channel === 'sms' ? '07 00 00 00 00' : 'vous@exemple.ci'}
        helper={channel === 'sms' ? 'Le code part par SMS au numéro enregistré sur le compte.' : 'Le code part à l’adresse e-mail enregistrée sur le compte.'}
      />
      {error && <Banner tone="danger" title="Code non envoyé" message={error} />}
      <Button title="Recevoir le code" onPress={send} loading={loading} disabled={identifier.trim().length < 3} />
      <Banner
        tone="info"
        title="Plus d’accès à ce numéro ?"
        message="Choisissez E-mail si vous en avez renseigné un. Sinon, caissiers et gérants : demandez au propriétaire de la boutique."
      />
    </Screen>
  );
}
