import * as Crypto from 'expo-crypto';
import { useQueryClient } from '@tanstack/react-query';
import { router } from 'expo-router';
import { useState } from 'react';
import { Share, View } from 'react-native';

import { addMember, ApiError, NetworkError, type Member } from '@/api/client';
import { RoleChoice } from '@/components/RoleChoice';
import { Banner, Button, Card, Field, IconButton, Row, Screen, SectionTitle, T, Thumb } from '@/components/ui';
import { ROLE_LABEL, type StaffRole } from '@/lib/roles';
import { useCurrentStore } from '@/store/session';
import { colors } from '@/theme';

/** Mot de passe provisoire facile à dicter : 4 lettres sans ambiguïté + 4 chiffres. */
function generatePassword(): string {
  const letters = 'abcdefghjkmnpqrstuvwxyz';
  const bytes = Crypto.getRandomBytes(8);
  const l = Array.from(bytes.slice(0, 4), (b) => letters[b % letters.length]).join('');
  const d = Array.from(bytes.slice(4), (b) => String(b % 10)).join('');
  return `${l}${d}`;
}

/** Ajout d'un Gérant ou d'un Caissier : en ligne (le serveur vérifie l'offre et l'unicité de l'identifiant). */
export default function AjoutMembre() {
  const store = useCurrentStore();
  const qc = useQueryClient();
  const [name, setName] = useState('');
  const [identifier, setIdentifier] = useState('');
  const [password, setPassword] = useState(generatePassword);
  const [show, setShow] = useState(true);
  const [role, setRole] = useState<StaffRole>('CASHIER');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [created, setCreated] = useState<{ member: Member; identifier: string; password: string } | null>(null);

  const ident = identifier.trim();
  const isEmail = ident.includes('@');
  const identOk = isEmail ? /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(ident) : ident.replace(/\D/g, '').length >= 8;
  const valid = name.trim().length >= 2 && identOk && password.length >= 8;

  const submit = async () => {
    if (!store) return;
    setError(null);
    setLoading(true);
    try {
      const member = await addMember(store.id, {
        display_name: name.trim(),
        ...(isEmail ? { email: ident.toLowerCase() } : { phone: ident }),
        password,
        role,
      });
      qc.setQueryData<Member[]>(['members', store.id], (old) => (old ? [...old, member] : old));
      setCreated({ member, identifier: ident, password });
    } catch (e) {
      if (e instanceof NetworkError) setError('Connexion Internet requise pour ajouter un membre.');
      else if (e instanceof ApiError && e.status === 402) setError(`${e.message}. Désactivez un compte existant pour en ajouter un autre.`);
      else if (e instanceof ApiError && e.status === 409) setError('Ce téléphone ou cet e-mail est déjà utilisé par un compte GestStock.');
      else setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  };

  if (created) {
    const message = `Bonjour ${created.member.display_name}, voici votre accès GestStock pour ${store?.name} (${ROLE_LABEL[created.member.role].toLowerCase()}).\nIdentifiant : ${created.identifier}\nMot de passe provisoire : ${created.password}`;
    return (
      <Screen edges={['bottom']}>
        <Row style={{ gap: 12 }}>
          <Thumb icon="checkmark-circle" tone="success" size={48} />
          <View style={{ flex: 1 }}>
            <T variant="h2">{created.member.display_name} est ajouté</T>
            <T variant="small" muted>
              {ROLE_LABEL[created.member.role]} · {store?.name}
            </T>
          </View>
        </Row>
        <Card style={{ gap: 10 }}>
          <T variant="small" muted>
            Identifiant
          </T>
          <T variant="h3" selectable>
            {created.identifier}
          </T>
          <T variant="small" muted>
            Mot de passe provisoire
          </T>
          <T variant="h3" selectable style={{ letterSpacing: 1 }}>
            {created.password}
          </T>
        </Card>
        <T variant="small" muted>
          Transmettez-lui ces informations en main propre ou par message. Il se connecte avec, sur son téléphone. Ce mot de passe ne sera plus affiché.
        </T>
        <Button title="Envoyer par message" icon="share-social-outline" onPress={() => void Share.share({ message })} />
        <Button title="Terminé" kind="ghost" onPress={() => router.back()} />
      </Screen>
    );
  }

  return (
    <Screen edges={['bottom']}>
      <T muted>Le compte est créé pour {store?.name}. Connexion Internet requise.</T>
      <Field label="Nom" icon="person-outline" value={name} onChangeText={setName} placeholder="ex. Awa Koné" autoCapitalize="words" />
      <Field
        label="Téléphone ou e-mail"
        icon={isEmail ? 'mail-outline' : 'call-outline'}
        value={identifier}
        onChangeText={setIdentifier}
        placeholder="07 00 00 00 00"
        autoCapitalize="none"
        keyboardType="email-address"
        helper="Il servira à se connecter."
        error={ident && !identOk ? (isEmail ? 'E-mail invalide' : 'Numéro trop court') : null}
      />
      <Field
        label="Mot de passe provisoire"
        icon="key-outline"
        value={password}
        onChangeText={setPassword}
        secureTextEntry={!show}
        autoCapitalize="none"
        autoCorrect={false}
        helper="8 caractères minimum. À lui transmettre après la création."
        error={password && password.length < 8 ? '8 caractères minimum' : null}
        right={
          <Row style={{ gap: 0 }}>
            <IconButton icon="refresh" label="Générer un autre mot de passe" color={colors.textMuted} onPress={() => setPassword(generatePassword())} />
            <IconButton icon={show ? 'eye-off-outline' : 'eye-outline'} label={show ? 'Masquer' : 'Afficher'} color={colors.textMuted} onPress={() => setShow(!show)} />
          </Row>
        }
      />
      <View style={{ gap: 10 }}>
        <SectionTitle>Rôle</SectionTitle>
        <RoleChoice value="CASHIER" current={role} onPress={() => setRole('CASHIER')} />
        <RoleChoice value="MANAGER" current={role} onPress={() => setRole('MANAGER')} />
      </View>
      {error && <Banner tone="danger" title="Membre non ajouté" message={error} />}
      <Button title={`Ajouter comme ${ROLE_LABEL[role].toLowerCase()}`} icon="person-add-outline" onPress={submit} loading={loading} disabled={!valid} />
    </Screen>
  );
}
