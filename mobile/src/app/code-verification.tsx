import { router, useLocalSearchParams } from 'expo-router';
import { useEffect, useRef, useState } from 'react';
import { Platform, Pressable, Text, TextInput, View, type TextInputInstance } from 'react-native';

import { NetworkError, requestResetCode, verifyResetCode, type ResetChannel } from '@/api/client';
import { AuthHeader } from '@/components/AuthHeader';
import { Banner, Button, LinkText, Row, Screen, T } from '@/components/ui';
import { colors, fonts, radius } from '@/theme';

const RESEND_SECONDS = 60;

export default function CodeVerification() {
  const { identifier = '', channel = 'sms' } = useLocalSearchParams<{ identifier: string; channel: ResetChannel }>();
  const [code, setCode] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [wait, setWait] = useState(RESEND_SECONDS);
  const input = useRef<TextInputInstance>(null);

  useEffect(() => {
    const t = setInterval(() => setWait((w) => (w > 0 ? w - 1 : 0)), 1000);
    return () => clearInterval(t);
  }, []);

  const verify = async (value = code) => {
    if (value.length !== 6 || loading) return;
    setError(null);
    setLoading(true);
    try {
      const token = await verifyResetCode(identifier, value);
      router.replace({ pathname: '/nouveau-mot-de-passe', params: { token, identifier } });
    } catch (e) {
      setError(e instanceof NetworkError ? 'Serveur injoignable. Vérifiez votre connexion.' : (e as Error).message);
      setCode('');
      input.current?.focus();
    } finally {
      setLoading(false);
    }
  };

  const resend = async () => {
    setError(null);
    try {
      await requestResetCode(identifier, channel);
      setInfo('Nouveau code envoyé. Seul le dernier code reçu est valable.');
      setWait(RESEND_SECONDS);
    } catch (e) {
      setError(e instanceof NetworkError ? 'Serveur injoignable. Vérifiez votre connexion.' : (e as Error).message);
    }
  };

  const where = channel === 'sms' ? 'par SMS au numéro du compte' : 'par e-mail à l’adresse du compte';
  return (
    <Screen edges={['top', 'bottom']}>
      <AuthHeader title="Entrez le code" subtitle={`Envoyé ${where}, s’il correspond à « ${identifier} ». Il expire dans 10 minutes.`} />
      <Pressable onPress={() => input.current?.focus()} accessibilityLabel="Code à 6 chiffres" accessibilityHint="Touchez pour saisir le code">
        <Row style={{ gap: 8 }}>
          {Array.from({ length: 6 }, (_, i) => {
            const active = i === Math.min(code.length, 5);
            return (
              <View
                key={i}
                style={{
                  flex: 1,
                  height: 56,
                  borderRadius: radius.md,
                  backgroundColor: colors.surface,
                  borderWidth: active ? 2 : 1,
                  borderColor: error ? colors.danger : active ? colors.primaryText : colors.borderStrong,
                  alignItems: 'center',
                  justifyContent: 'center',
                }}
              >
                <Text style={{ fontFamily: fonts.displayBold, fontSize: 24, color: colors.text }}>{code[i] ?? ''}</Text>
              </View>
            );
          })}
        </Row>
      </Pressable>
      <TextInput
        ref={input}
        value={code}
        onChangeText={(v) => {
          const digits = v.replace(/\D/g, '').slice(0, 6);
          setCode(digits);
          if (digits.length === 6) void verify(digits);
        }}
        keyboardType="number-pad"
        textContentType="oneTimeCode"
        autoComplete={Platform.OS === 'android' ? 'sms-otp' : 'one-time-code'}
        autoFocus
        maxLength={6}
        style={{ position: 'absolute', opacity: 0, height: 1, width: 1 }}
        accessibilityLabel="Code à 6 chiffres"
      />
      {error && <Banner tone="danger" title="Code refusé" message={error} />}
      {info && !error && <Banner tone="success" title="C’est reparti" message={info} />}
      <Button title="Vérifier le code" onPress={() => verify()} loading={loading} disabled={code.length !== 6} />
      <Row style={{ justifyContent: 'center' }}>
        {wait > 0 ? (
          <T variant="small" muted>
            Renvoyer le code dans 0:{String(wait).padStart(2, '0')}
          </T>
        ) : (
          <LinkText onPress={resend}>Renvoyer le code</LinkText>
        )}
      </Row>
      <Row style={{ justifyContent: 'center' }}>
        <LinkText onPress={() => router.back()}>{channel === 'sms' ? 'Recevoir plutôt par e-mail' : 'Recevoir plutôt par SMS'}</LinkText>
      </Row>
    </Screen>
  );
}
