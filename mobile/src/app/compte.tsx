import { Ionicons } from '@expo/vector-icons';
import { useQuery } from '@tanstack/react-query';
import { File, Paths } from 'expo-file-system';
import { router } from 'expo-router';
import * as Sharing from 'expo-sharing';
import { useMemo, useState } from 'react';
import { Platform, Pressable, TextInput, View } from 'react-native';

import {
  changePassword,
  confirmContactChange,
  exportAccountData,
  getRetention,
  NetworkError,
  requestContactChange,
  updateProfile,
  type ContactChannel,
} from '@/api/client';
import { NewPasswordFields, newPasswordReady } from '@/components/PasswordStrength';
import { Sheet } from '@/components/Sheet';
import { Banner, Button, Field, IconButton, Row, Screen, SectionTitle, T, type IconName } from '@/components/ui';
import { evaluatePassword, personalTokens } from '@/lib/passwordStrength';
import { ROLE_LABEL } from '@/lib/roles';
import { useCurrentStore, useSession } from '@/store/session';
import { colors, fonts, radius } from '@/theme';

const errText = (e: unknown) =>
  e instanceof NetworkError ? 'Connexion Internet requise.' : e instanceof Error ? e.message : 'Erreur inconnue';

function Line({ icon, label, value, onPress, first }: { icon: IconName; label: string; value: string; onPress?: () => void; first?: boolean }) {
  return (
    <Pressable
      disabled={!onPress}
      onPress={onPress}
      accessibilityRole={onPress ? 'button' : undefined}
      accessibilityLabel={`${label} : ${value}${onPress ? '. Modifier' : ''}`}
      style={({ pressed }) => [
        { flexDirection: 'row', alignItems: 'center', gap: 12, minHeight: 60, paddingHorizontal: 16, paddingVertical: 10 },
        !first && { borderTopWidth: 1, borderTopColor: colors.border },
        pressed && { backgroundColor: colors.surfaceAlt },
      ]}
    >
      <Ionicons name={icon} size={20} color={colors.textMuted} />
      <View style={{ flex: 1 }}>
        <T variant="small" muted>
          {label}
        </T>
        <T numberOfLines={1}>{value}</T>
      </View>
      {onPress && <T color={colors.primaryText}>Modifier</T>}
    </Pressable>
  );
}

const box = { backgroundColor: colors.surface, borderRadius: radius.lg, overflow: 'hidden' as const };

/** Mon compte : corriger ses informations, récupérer ses données, supprimer son compte (T28). */
export default function Compte() {
  const me = useSession((s) => s.me);
  const store = useCurrentStore();
  const retention = useQuery({ queryKey: ['retention'], queryFn: getRetention, retry: false });

  // Nom
  const [nameOpen, setNameOpen] = useState(false);
  const [name, setName] = useState('');
  // Téléphone / e-mail
  const [contact, setContact] = useState<ContactChannel | null>(null);
  const [value, setValue] = useState('');
  const [codeSent, setCodeSent] = useState(false);
  const [code, setCode] = useState('');
  // Mot de passe
  const [pwdOpen, setPwdOpen] = useState(false);
  const [current, setCurrent] = useState('');
  const [next, setNext] = useState('');
  const [confirmNext, setConfirmNext] = useState('');
  const [showCurrent, setShowCurrent] = useState(false);
  // Nom, téléphone, e-mail, entreprise et boutiques : comparés sur le téléphone seulement.
  const personal = useMemo(
    () =>
      me
        ? personalTokens(me.user.display_name, me.user.email, me.user.phone, me.organization_name, ...me.stores.map((st) => st.name))
        : [],
    [me],
  );
  const nextEval = useMemo(() => evaluatePassword(next, personal), [next, personal]);
  const sameAsCurrent = next.length > 0 && next === current;

  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);
  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState<string | null>(null);

  if (!me) return null;
  const user = me.user;

  const run = async (fn: () => Promise<void>, success: string) => {
    setBusy(true);
    setError(null);
    try {
      await fn();
      await useSession.getState().refreshMe();
      setDone(success);
      return true;
    } catch (e) {
      setError(errText(e));
      return false;
    } finally {
      setBusy(false);
    }
  };

  const closeAll = () => {
    setNameOpen(false);
    setContact(null);
    setPwdOpen(false);
    setError(null);
  };

  const openContact = (channel: ContactChannel) => {
    setContact(channel);
    setValue('');
    setCode('');
    setCodeSent(false);
    setError(null);
  };

  const sendCode = async () => {
    setBusy(true);
    setError(null);
    try {
      await requestContactChange(contact!, value.trim());
      setCodeSent(true);
    } catch (e) {
      setError(errText(e));
    } finally {
      setBusy(false);
    }
  };

  const doExport = async () => {
    setExporting(true);
    setExportError(null);
    try {
      const json = await exportAccountData();
      const file = new File(Paths.cache, `geststock-export-${new Date().toISOString().slice(0, 10)}.json`);
      if (file.exists) file.delete();
      file.create();
      await file.write(json);
      if (!(await Sharing.isAvailableAsync())) throw new Error('Le partage de fichiers n’est pas disponible sur ce téléphone.');
      await Sharing.shareAsync(file.uri, { mimeType: 'application/json', dialogTitle: 'Enregistrer ou envoyer mes données' });
    } catch (e) {
      setExportError(errText(e));
    } finally {
      setExporting(false);
    }
  };

  const r = retention.data;

  return (
    <Screen edges={['bottom']}>
      {done && <Banner tone="success" title={done} />}

      <View style={{ gap: 8 }}>
        <SectionTitle>Mes informations</SectionTitle>
        <View style={box}>
          <Line
            first
            icon="person-outline"
            label="Nom"
            value={user.display_name}
            onPress={() => {
              setName(user.display_name);
              setError(null);
              setNameOpen(true);
            }}
          />
          <Line icon="call-outline" label="Téléphone" value={user.phone ?? 'Non renseigné'} onPress={() => openContact('sms')} />
          <Line icon="mail-outline" label="E-mail" value={user.email ?? 'Non renseigné'} onPress={() => openContact('email')} />
          <Line
            icon="key-outline"
            label="Mot de passe"
            value="••••••••"
            onPress={() => {
              setCurrent('');
              setNext('');
              setConfirmNext('');
              setError(null);
              setPwdOpen(true);
            }}
          />
          {store && <Line icon="storefront-outline" label="Rôle" value={`${ROLE_LABEL[store.role]} · ${store.name}`} />}
        </View>
      </View>

      <View style={{ gap: 8 }}>
        <SectionTitle>Mes données</SectionTitle>
        <T variant="small" muted>
          {me.is_owner
            ? 'Un fichier avec votre compte et tout le contenu de vos boutiques : produits, stock, ventes, équipe.'
            : 'Un fichier avec les informations de votre compte et votre activité.'}
        </T>
        {exportError && <Banner tone="danger" title="Export impossible" message={exportError} />}
        <Button title="Télécharger mes données" icon="download-outline" kind="secondary" loading={exporting} onPress={doExport} />
      </View>

      {r && (
        <View style={{ gap: 6, padding: 14, borderRadius: radius.lg, borderWidth: 1, borderColor: colors.border }}>
          <Row style={{ gap: 8 }}>
            <Ionicons name="time-outline" size={18} color={colors.textMuted} />
            <T variant="h3">Conservation de vos données</T>
          </Row>
          <T variant="small" muted>
            Journal des actions : {Math.round(r.audit_log_days / 30)} mois. Tentatives de connexion : {r.login_attempts_hours} h. Codes de
            vérification : {r.verification_codes_hours} h après expiration. Compte supprimé par le propriétaire : effacé{' '}
            {r.account_deletion_grace_days} jours après la demande.
          </T>
        </View>
      )}

      <View style={{ gap: 8 }}>
        <SectionTitle>Supprimer</SectionTitle>
        <Button title="Supprimer mon compte" icon="trash-outline" kind="ghost" onPress={() => router.push('/compte-suppression')} />
      </View>

      {/* Nom */}
      <Sheet visible={nameOpen} onClose={closeAll}>
        <T variant="h2">Modifier mon nom</T>
        <Field label="Nom" icon="person-outline" value={name} onChangeText={setName} autoCapitalize="words" autoFocus />
        {error && <Banner tone="danger" title="Non enregistré" message={error} />}
        <Button
          title="Enregistrer"
          loading={busy}
          disabled={name.trim().length < 2 || name.trim() === user.display_name}
          onPress={async () => {
            if (await run(async () => void (await updateProfile(name.trim())), 'Nom mis à jour')) setNameOpen(false);
          }}
        />
      </Sheet>

      {/* Téléphone / e-mail */}
      <Sheet visible={!!contact} onClose={closeAll}>
        <T variant="h2">{contact === 'sms' ? 'Changer de téléphone' : 'Changer d’e-mail'}</T>
        {!codeSent ? (
          <>
            <T variant="small" muted>
              Un code à 6 chiffres sera envoyé {contact === 'sms' ? 'par SMS au nouveau numéro' : 'à la nouvelle adresse'}. Rien ne change
              tant que le code n’est pas saisi.
            </T>
            <Field
              label={contact === 'sms' ? 'Nouveau numéro' : 'Nouvel e-mail'}
              icon={contact === 'sms' ? 'call-outline' : 'mail-outline'}
              value={value}
              onChangeText={setValue}
              placeholder={contact === 'sms' ? '07 00 00 00 00' : 'nom@exemple.ci'}
              keyboardType={contact === 'sms' ? 'phone-pad' : 'email-address'}
              autoCapitalize="none"
              autoCorrect={false}
              spellCheck={false}
              autoComplete={contact === 'sms' ? 'tel' : 'email'}
              autoFocus
            />
            {error && <Banner tone="danger" title="Code non envoyé" message={error} />}
            <Button title="Envoyer le code" loading={busy} disabled={value.trim().length < 5} onPress={sendCode} />
          </>
        ) : (
          <>
            <T variant="small" muted>
              Code envoyé à {value.trim()}. Il expire dans 10 minutes.
            </T>
            <TextInput
              value={code}
              onChangeText={(t) => setCode(t.replace(/\D/g, '').slice(0, 6))}
              keyboardType="number-pad"
              textContentType="oneTimeCode"
              autoComplete={Platform.OS === 'android' ? 'sms-otp' : 'one-time-code'}
              autoFocus
              maxLength={6}
              placeholder="000000"
              placeholderTextColor={colors.textDisabled}
              accessibilityLabel="Code à 6 chiffres"
              style={{
                height: 64,
                borderRadius: radius.lg,
                borderWidth: 2,
                borderColor: colors.primaryText,
                backgroundColor: colors.background,
                color: colors.text,
                fontFamily: fonts.displayBold,
                fontSize: 30,
                letterSpacing: 10,
                textAlign: 'center',
              }}
            />
            {error && <Banner tone="danger" title="Non modifié" message={error} />}
            <Button
              title="Confirmer"
              loading={busy}
              disabled={code.length !== 6}
              onPress={async () => {
                const ok = await run(
                  async () => void (await confirmContactChange(code)),
                  contact === 'sms' ? 'Téléphone mis à jour' : 'E-mail mis à jour',
                );
                if (ok) setContact(null);
              }}
            />
            <Button title="Renvoyer un code" kind="text" disabled={busy} onPress={sendCode} />
          </>
        )}
      </Sheet>

      {/* Mot de passe */}
      <Sheet visible={pwdOpen} onClose={closeAll}>
        <T variant="h2">Changer de mot de passe</T>
        <T variant="small" muted>
          Vos autres téléphones seront déconnectés. Celui-ci reste connecté.
        </T>
        <Field
          label="Mot de passe actuel"
          icon="lock-closed-outline"
          value={current}
          onChangeText={setCurrent}
          secureTextEntry={!showCurrent}
          autoCapitalize="none"
          autoComplete="current-password"
          textContentType="password"
          right={
            <IconButton
              icon={showCurrent ? 'eye-off-outline' : 'eye-outline'}
              label={showCurrent ? 'Masquer le mot de passe actuel' : 'Afficher le mot de passe actuel'}
              color={colors.textMuted}
              onPress={() => setShowCurrent(!showCurrent)}
            />
          }
        />
        <NewPasswordFields
          label="Nouveau mot de passe"
          password={next}
          onChangePassword={setNext}
          confirm={confirmNext}
          onChangeConfirm={setConfirmNext}
          personal={personal}
        />
        {sameAsCurrent && <Banner tone="warning" title="Mot de passe identique" message="Le nouveau mot de passe doit être différent de l’actuel." />}
        {error && <Banner tone="danger" title="Non modifié" message={error} />}
        <Button
          title="Changer le mot de passe"
          loading={busy}
          disabled={!current || sameAsCurrent || !newPasswordReady(nextEval, next, confirmNext)}
          onPress={async () => {
            const ok = await run(() => changePassword(current, next), 'Mot de passe changé');
            if (ok) setPwdOpen(false);
          }}
        />
      </Sheet>
    </Screen>
  );
}

