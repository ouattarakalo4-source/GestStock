import { Ionicons } from '@expo/vector-icons';
import { router } from 'expo-router';
import { useMemo, useState } from 'react';
import { Pressable } from 'react-native';

import { NetworkError, register } from '@/api/client';
import { AuthHeader } from '@/components/AuthHeader';
import { NewPasswordFields, newPasswordReady } from '@/components/PasswordStrength';
import { Banner, Button, Field, LinkText, Row, Screen, T } from '@/components/ui';
import { evaluatePassword, personalTokens } from '@/lib/passwordStrength';
import { usePrivacyPolicy } from '@/lib/policy';
import { getApiUrl, IS_TEST_BUILD } from '@/lib/util';
import { ServerSetting } from '@/components/ServerSetting';
import { useSession } from '@/store/session';
import { colors, spacing } from '@/theme';

export default function RegisterScreen() {
  const [form, setForm] = useState({
    display_name: '',
    identifier: '',
    password: '',
    organization_name: '',
    store_name: '',
    store_activity: '',
  });
  const [confirm, setConfirm] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [accepted, setAccepted] = useState(false);
  const policy = usePrivacyPolicy();
  const set = (k: keyof typeof form) => (v: string) => setForm((f) => ({ ...f, [k]: v }));
  // Nom, identifiant et boutique : comparés au mot de passe sur le téléphone, jamais envoyés ailleurs.
  const personal = useMemo(
    () => personalTokens(form.display_name, form.identifier, form.store_name, form.organization_name),
    [form.display_name, form.identifier, form.store_name, form.organization_name],
  );
  const evaluation = useMemo(() => evaluatePassword(form.password, personal), [form.password, personal]);
  const passwordOk = newPasswordReady(evaluation, form.password, confirm);

  const submit = async () => {
    setError(null);
    if (!evaluation.meetsMinimum) return setError(evaluation.problem ?? 'Mot de passe insuffisant.');
    if (confirm !== form.password) return setError('Les deux mots de passe sont différents.');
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
        accept_policy_version: policy.data?.version,
      });
      await useSession.getState().completeSignIn();
    } catch (e) {
      setError(
        e instanceof NetworkError
          ? `Serveur injoignable. Une connexion Internet est nécessaire pour créer un compte.${IS_TEST_BUILD ? `\n(${getApiUrl()})` : ''}`
          : (e as Error).message,
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <Screen edges={['top', 'bottom']}>
      <AuthHeader title="Créer votre compte" subtitle="Seules les informations nécessaires à votre activité sont demandées." />
      <Field testID="inscription-nom" label="Votre nom" icon="person-outline" value={form.display_name} onChangeText={set('display_name')} placeholder="Ex. Awa Koné" autoComplete="name" />
      <Field
        testID="inscription-identifiant"
        label="Téléphone ou e-mail"
        icon="call-outline"
        value={form.identifier}
        onChangeText={set('identifier')}
        autoCapitalize="none"
        autoCorrect={false}
        spellCheck={false}
        autoComplete="username"
        textContentType="username"
        keyboardType="email-address"
        placeholder="07 00 00 00 00"
        helper="Il servira à vous connecter."
      />
      <NewPasswordFields
        password={form.password}
        onChangePassword={set('password')}
        confirm={confirm}
        onChangeConfirm={setConfirm}
        personal={personal}
      />
      <Field testID="inscription-boutique" label="Nom de la boutique" icon="storefront-outline" value={form.store_name} onChangeText={set('store_name')} placeholder="Ex. Boutique Cocody" />
      <Field label="Nom de l’entreprise (facultatif)" icon="business-outline" value={form.organization_name} onChangeText={set('organization_name')} helper="Si vide, votre nom est utilisé." />
      <Field label="Activité (facultatif)" icon="pricetag-outline" value={form.store_activity} onChangeText={set('store_activity')} placeholder="Alimentation, cosmétiques, quincaillerie…" />
      <Row style={{ gap: 12, alignItems: 'flex-start' }}>
        <Pressable
          testID="inscription-politique"
          accessibilityRole="checkbox"
          accessibilityState={{ checked: accepted }}
          accessibilityLabel="J’accepte la politique de confidentialité"
          onPress={() => setAccepted(!accepted)}
          hitSlop={10}
          style={{
            width: 26,
            height: 26,
            marginTop: 2,
            borderRadius: 7,
            borderWidth: 2,
            borderColor: accepted ? colors.primaryText : colors.borderStrong,
            backgroundColor: accepted ? colors.primary : 'transparent',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          {accepted && <Ionicons name="checkmark" size={18} color={colors.onPrimary} />}
        </Pressable>
        <T variant="small" style={{ flex: 1 }} onPress={() => setAccepted(!accepted)}>
          J’ai lu et j’accepte la{' '}
          <T variant="small" color={colors.primaryText} onPress={() => router.push('/confidentialite')}>
            politique de confidentialité
          </T>
          . GestStock ne garde aucune information sur vos clients.
        </T>
      </Row>
      {error && <Banner tone="danger" title="Compte non créé" message={error} />}
      <Button
        title="Créer mon compte"
        onPress={submit}
        loading={loading}
        disabled={!accepted || !form.display_name.trim() || !form.identifier.trim() || !passwordOk || !form.store_name.trim()}
      />
      <Row style={{ justifyContent: 'center', marginTop: spacing.sm }}>
        <T variant="small" muted>
          Déjà inscrit ?
        </T>
        <LinkText onPress={() => router.replace('/login')}>Se connecter</LinkText>
      </Row>
      <ServerSetting />
    </Screen>
  );
}
