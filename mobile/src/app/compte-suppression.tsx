import { useQuery } from '@tanstack/react-query';
import { router } from 'expo-router';
import { useEffect, useState } from 'react';
import { View } from 'react-native';

import { deleteAccount, getRetention, NetworkError } from '@/api/client';
import { Banner, Button, Field, Screen, T } from '@/components/ui';
import { countUnsentOps, useSession } from '@/store/session';
import { SyncEngine } from '@/sync/SyncEngine';
import { colors } from '@/theme';

/**
 * Suppression du compte.
 * - Gérant / Caissier : données personnelles effacées tout de suite ; ses ventes restent dans la boutique.
 * - Propriétaire : toute l'organisation est effacée après le délai de grâce, annulable en se reconnectant.
 */
export default function SuppressionCompte() {
  const me = useSession((s) => s.me);
  const grace = useQuery({ queryKey: ['retention'], queryFn: getRetention, retry: false }).data?.account_deletion_grace_days ?? 30;
  const [unsent, setUnsent] = useState(0);
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [acceptLoss, setAcceptLoss] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [syncing, setSyncing] = useState(false);

  useEffect(() => {
    countUnsentOps().then(setUnsent);
  }, []);

  if (!me) return null;
  const owner = !!me.is_owner;
  const orgName = me.organization_name;
  const nameOk = !owner || confirm.trim().toLocaleLowerCase('fr') === orgName.trim().toLocaleLowerCase('fr');
  const ready = password.length > 0 && nameOk && (unsent === 0 || acceptLoss);

  const syncFirst = async () => {
    setSyncing(true);
    try {
      await SyncEngine.syncNow();
    } finally {
      setUnsent(await countUnsentOps());
      setSyncing(false);
    }
  };

  const submit = async () => {
    setError(null);
    setLoading(true);
    try {
      await deleteAccount(password, owner ? confirm.trim() : undefined);
      // Compte effacé ou suppression programmée : les sessions sont coupées côté serveur.
      await useSession.getState().signOut();
    } catch (e) {
      setError(e instanceof NetworkError ? 'Connexion Internet requise pour supprimer le compte.' : (e as Error).message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <Screen edges={['bottom']}>
      {owner ? (
        <>
          <T variant="h2">Supprimer le compte et la boutique</T>
          <T muted>
            Vous êtes propriétaire : la suppression concerne toute l’organisation « {orgName} » — boutiques, produits, stock, ventes et
            comptes de votre équipe.
          </T>
          <View style={{ gap: 6 }}>
            <T>• Tout le monde est déconnecté tout de suite et l’équipe ne peut plus se connecter.</T>
            <T>
              • Pendant {grace} jours, vous pouvez annuler : reconnectez-vous et touchez « Annuler la suppression ».
            </T>
            <T>• Après {grace} jours, tout est effacé définitivement.</T>
          </View>
          <Banner
            tone="info"
            title="Gardez une copie"
            message="Avant de continuer, téléchargez vos données depuis Mon compte : ventes et stock peuvent vous servir pour votre comptabilité."
          />
        </>
      ) : (
        <>
          <T variant="h2">Supprimer mon compte</T>
          <T muted>
            Votre nom, votre téléphone et votre e-mail sont effacés tout de suite et vous ne pourrez plus vous connecter. Les ventes que vous
            avez faites restent dans l’historique de la boutique, au nom « Ancien membre ».
          </T>
        </>
      )}

      {unsent > 0 && (
        <Banner
          tone="warning"
          title={`${unsent} opération${unsent > 1 ? 's' : ''} pas encore envoyée${unsent > 1 ? 's' : ''}`}
          message="Des ventes ou changements faits sur ce téléphone ne sont pas encore sur le serveur. Après la suppression, ils seront perdus."
          action={<Button title="Envoyer maintenant" kind="secondary" size="md" loading={syncing} onPress={syncFirst} />}
        />
      )}
      {unsent > 0 && (
        <Button
          title={acceptLoss ? '✓ J’accepte de les perdre' : 'J’accepte de les perdre'}
          kind={acceptLoss ? 'secondary' : 'ghost'}
          size="md"
          onPress={() => setAcceptLoss(!acceptLoss)}
        />
      )}

      {owner && (
        <Field
          label={`Pour confirmer, tapez « ${orgName} »`}
          icon="storefront-outline"
          value={confirm}
          onChangeText={setConfirm}
          autoCapitalize="none"
          autoCorrect={false}
          error={confirm && !nameOk ? 'Le nom ne correspond pas' : null}
        />
      )}
      <Field label="Mot de passe" icon="lock-closed-outline" value={password} onChangeText={setPassword} secureTextEntry autoCapitalize="none" />

      {error && <Banner tone="danger" title="Compte non supprimé" message={error} />}
      <Button
        title={owner ? `Supprimer dans ${grace} jours` : 'Supprimer mon compte'}
        kind="danger"
        icon="trash-outline"
        loading={loading}
        disabled={!ready}
        onPress={submit}
      />
      <Button title="Annuler" kind="ghost" onPress={() => router.back()} />
      <T variant="tiny" color={colors.textMuted} style={{ textAlign: 'center' }}>
        Loi n° 2013-450 relative à la protection des données à caractère personnel.
      </T>
    </Screen>
  );
}
