import { Ionicons } from '@expo/vector-icons';
import Constants from 'expo-constants';
import { router } from 'expo-router';
import { useState } from 'react';
import { Pressable, Text, View } from 'react-native';

import { Sheet } from '@/components/Sheet';
import { SyncIndicator } from '@/components/SyncIndicator';
import { Banner, Button, Card, LinkText, Pill, Row, Screen, T, type IconName } from '@/components/ui';
import { outboxCounts } from '@/db/repo';
import { ROLE_LABEL } from '@/lib/roles';
import { useCan, useCurrentStore, useSession } from '@/store/session';
import { useSync } from '@/sync/SyncEngine';
import { colors, fonts, radius, spacing } from '@/theme';


type Item = {
  icon: IconName;
  label: string;
  sub?: string;
  onPress?: () => void;
  /** Fonction prévue mais pas encore disponible. */
  soon?: boolean;
  /** Fonction exclue par l'offre actuelle. */
  locked?: string;
  end?: React.ReactNode;
};

function Group({ title, items }: { title: string; items: Item[] }) {
  return (
    <View style={{ gap: 8 }}>
      <T variant="small" muted>
        {title}
      </T>
      <View style={{ backgroundColor: colors.surface, borderRadius: radius.lg, overflow: 'hidden' }}>
        {items.map((it, i) => {
          const disabled = it.soon || !!it.locked || !it.onPress;
          return (
            <Pressable
              key={it.label}
              disabled={disabled}
              onPress={it.onPress}
              accessibilityRole="button"
              accessibilityState={{ disabled }}
              accessibilityLabel={`${it.label}${it.soon ? ', bientôt' : it.locked ? `, ${it.locked}` : ''}`}
              style={({ pressed }) => [
                { flexDirection: 'row', alignItems: 'center', gap: 16, paddingVertical: 12, paddingHorizontal: 16, minHeight: 56 },
                i > 0 && { borderTopWidth: 1, borderTopColor: colors.border },
                pressed && { backgroundColor: colors.surfaceAlt },
              ]}
            >
              <Ionicons name={it.icon} size={22} color={disabled ? colors.textDisabled : colors.textMuted} />
              <View style={{ flex: 1, gap: 2 }}>
                <Text style={{ fontFamily: fonts.medium, fontSize: 15, color: disabled ? colors.textMuted : colors.text }}>{it.label}</Text>
                {it.sub ? <T variant="tiny" muted>{it.sub}</T> : null}
              </View>
              {it.end ??
                (it.soon ? (
                  <Pill label="Bientôt" dot={false} />
                ) : it.locked ? (
                  <Row style={{ gap: 6 }}>
                    <Pill label={it.locked} dot={false} />
                    <Ionicons name="lock-closed" size={16} color={colors.textMuted} />
                  </Row>
                ) : (
                  <Ionicons name="chevron-forward" size={20} color={colors.textMuted} />
                ))}
            </Pressable>
          );
        })}
      </View>
    </View>
  );
}

export default function More() {
  const me = useSession((s) => s.me);
  const store = useCurrentStore();
  const pending = useSync((s) => s.pending);
  const problems = useSync((s) => s.conflicts + s.failed);
  const canReports = useCan('reports.read');
  const [leaving, setLeaving] = useState<number | null>(null);
  const isOwner = store?.role === 'OWNER';
  const maxStores = me?.plan.max_stores ?? 1;
  const storeCount = me?.stores.length ?? 1;
  const initials = (me?.user.display_name ?? '?').split(/\s+/).map((w) => w[0]).slice(0, 2).join('').toUpperCase();

  const askSignOut = async () => {
    const c = await outboxCounts();
    setLeaving(c.PENDING + c.SYNCING + c.FAILED + c.CONFLICT);
  };

  // Boutiques : jamais présentées comme accessibles si l'offre l'exclut.
  const storesItem: Item =
    storeCount > 1
      ? { icon: 'storefront-outline', label: 'Boutiques', sub: `${storeCount} boutiques · ${store?.name ?? ''}`, end: <T variant="tiny" muted>en haut de l’Accueil</T> }
      : isOwner && storeCount < maxStores
        ? { icon: 'storefront-outline', label: 'Ajouter une boutique', sub: `${storeCount} sur ${maxStores} avec votre offre`, onPress: () => router.push('/store-new') }
        : { icon: 'storefront-outline', label: 'Boutiques', sub: '1 boutique incluse dans votre offre', locked: 'Offre supérieure' };

  return (
    <Screen>
      <Row style={{ justifyContent: 'space-between' }}>
        <T variant="h1">Plus</T>
        <SyncIndicator />
      </Row>

      <Card style={{ flexDirection: 'row', alignItems: 'center', gap: 14 }}>
        <View style={{ width: 52, height: 52, borderRadius: 26, backgroundColor: colors.primarySoft, alignItems: 'center', justifyContent: 'center' }}>
          <Text style={{ fontFamily: fonts.displayBold, fontSize: 18, color: colors.primaryText }}>{initials}</Text>
        </View>
        <View style={{ flex: 1 }}>
          <T variant="h3" style={{ fontSize: 16 }}>
            {me?.user.display_name}
          </T>
          <T variant="small" muted>
            {store ? ROLE_LABEL[store.role] : ''} · {store?.name}
          </T>
        </View>
      </Card>

      <Card style={{ gap: 6, backgroundColor: colors.primarySoft }}>
        <Row style={{ justifyContent: 'space-between' }}>
          <View>
            <T variant="tiny" muted>
              Votre offre
            </T>
            <T variant="h3" style={{ fontSize: 16 }}>
              {me?.plan.name}
            </T>
          </View>
          <Pill label="Active" tone="success" />
        </Row>
        <T variant="small" muted>
          {maxStores} boutique{maxStores > 1 ? 's' : ''}, {me?.plan.max_users_per_store} utilisateur{(me?.plan.max_users_per_store ?? 1) > 1 ? 's' : ''} par boutique, ventes et stock illimités.
        </T>
        <LinkText onPress={() => router.push('/abonnement')}>Voir les offres</LinkText>
      </Card>

      <Group
        title="Compte"
        items={[
          { icon: 'person-outline', label: 'Mon compte', sub: me?.user.display_name, onPress: () => router.push('/compte') },
          { icon: 'card-outline', label: 'Abonnement', sub: me?.plan.name, onPress: () => router.push('/abonnement') },
          { icon: 'settings-outline', label: 'Paramètres', soon: true },
        ]}
      />
      <Group
        title="Gestion"
        items={[
          storesItem,
          ...(isOwner
            ? [{ icon: 'people-outline' as IconName, label: 'Équipe', sub: 'Membres, rôles et accès', onPress: () => router.push('/equipe') }]
            : []),
          { icon: 'pricetags-outline', label: 'Catégories', sub: 'Se créent depuis la fiche produit', soon: true },
          { icon: 'clipboard-outline', label: 'Inventaire', sub: 'Par produit : Ajuster le stock', soon: true },
          { icon: 'bus-outline', label: 'Fournisseurs', soon: true },
        ]}
      />
      <Group
        title="Analyse"
        items={[
          ...(canReports
            ? [{ icon: 'document-text-outline' as IconName, label: 'Rapports', sub: 'Semaine, mois, export PDF et Excel', onPress: () => router.push('/rapports') }]
            : []),
          { icon: 'bar-chart-outline', label: 'Statistiques', sub: 'Chiffres clés sur l’Accueil', onPress: () => router.push('/') },
          ...(canReports ? [{ icon: 'trophy-outline' as IconName, label: 'Produits les plus vendus', onPress: () => router.push('/top-products') }] : []),
        ]}
      />
      <Group
        title="Application"
        items={[
          {
            icon: 'sync-outline',
            label: 'Synchronisation',
            onPress: () => router.push('/sync'),
            end: (
              <Row style={{ gap: 6 }}>
                {problems > 0 ? <Pill label={`${problems} à vérifier`} tone="danger" /> : pending > 0 ? <Pill label={`${pending} en attente`} tone="warning" /> : <Pill label="À jour" tone="success" />}
                <Ionicons name="chevron-forward" size={20} color={colors.textMuted} />
              </Row>
            ),
          },
          { icon: 'help-buoy-outline', label: 'Assistance', soon: true },
          { icon: 'shield-checkmark-outline', label: 'Confidentialité', sub: 'Vos données et vos droits', onPress: () => router.push('/confidentialite') },
          { icon: 'information-circle-outline', label: 'À propos', sub: `Version ${Constants.expoConfig?.version ?? '—'}`, end: <View /> },
        ]}
      />

      <Button title="Se déconnecter" icon="log-out-outline" kind="danger" onPress={askSignOut} />

      <Sheet visible={leaving !== null} onClose={() => setLeaving(null)}>
        <T variant="h2">Se déconnecter ?</T>
        {leaving ? (
          <Banner
            tone="danger"
            title={`${leaving} opération${leaving > 1 ? 's' : ''} pas encore envoyée${leaving > 1 ? 's' : ''}`}
            message="Se déconnecter efface les données de ce téléphone : elles seraient perdues. Synchronisez d’abord."
          />
        ) : (
          <T muted>Tout est envoyé. Les données locales seront effacées de ce téléphone ; elles restent sur le serveur.</T>
        )}
        {leaving ? <Button title="Voir la synchronisation" icon="sync" onPress={() => { setLeaving(null); router.push('/sync'); }} /> : null}
        <Button
          title={leaving ? 'Se déconnecter quand même' : 'Se déconnecter'}
          kind="danger"
          onPress={() => {
            setLeaving(null);
            useSession.getState().signOut();
          }}
        />
        <Button title="Annuler" kind="ghost" onPress={() => setLeaving(null)} />
      </Sheet>
      <View style={{ height: spacing.sm }} />
    </Screen>
  );
}
