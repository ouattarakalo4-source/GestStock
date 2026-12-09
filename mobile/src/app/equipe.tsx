import { Ionicons } from '@expo/vector-icons';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { router, useFocusEffect } from 'expo-router';
import { useCallback, useState } from 'react';
import { ActivityIndicator, Pressable, Text, View } from 'react-native';

import { ApiError, listMembers, NetworkError, updateMember, type Member } from '@/api/client';
import { Sheet } from '@/components/Sheet';
import { Banner, Button, Empty, Pill, Row, Screen, SectionTitle, T } from '@/components/ui';
import { RoleChoice } from '@/components/RoleChoice';
import { ROLE_LABEL, type StaffRole } from '@/lib/roles';
import { useCurrentStore, useSession } from '@/store/session';
import { colors, fonts, radius, spacing } from '@/theme';

const initials = (name: string) =>
  name
    .split(/\s+/)
    .map((w) => w[0])
    .slice(0, 2)
    .join('')
    .toUpperCase();

const errorText = (e: unknown) =>
  e instanceof NetworkError ? 'Connexion Internet requise pour gérer l’équipe.' : e instanceof Error ? e.message : 'Erreur inconnue';

function Avatar({ name, muted }: { name: string; muted?: boolean }) {
  return (
    <View
      style={{
        width: 44,
        height: 44,
        borderRadius: 22,
        alignItems: 'center',
        justifyContent: 'center',
        backgroundColor: muted ? colors.surfaceAlt : colors.primarySoft,
      }}
    >
      <Text style={{ fontFamily: fonts.displayBold, fontSize: 15, color: muted ? colors.textMuted : colors.primaryText }}>{initials(name)}</Text>
    </View>
  );
}

function MemberRow({ m, me, first, onPress }: { m: Member; me: boolean; first: boolean; onPress?: () => void }) {
  return (
    <Pressable
      disabled={!onPress}
      onPress={onPress}
      accessibilityRole={onPress ? 'button' : undefined}
      accessibilityLabel={`${m.display_name}, ${ROLE_LABEL[m.role]}${m.is_active ? '' : ', désactivé'}`}
      style={({ pressed }) => [
        { flexDirection: 'row', alignItems: 'center', gap: 12, paddingVertical: 12, paddingHorizontal: 16, minHeight: 68 },
        !first && { borderTopWidth: 1, borderTopColor: colors.border },
        pressed && { backgroundColor: colors.surfaceAlt },
      ]}
    >
      <Avatar name={m.display_name} muted={!m.is_active} />
      <View style={{ flex: 1, gap: 2 }}>
        <T variant="h3" numberOfLines={1} color={m.is_active ? colors.text : colors.textMuted}>
          {m.display_name}
          {me ? ' (vous)' : ''}
        </T>
        <T variant="small" muted numberOfLines={1}>
          {m.phone ?? m.email ?? '—'}
        </T>
      </View>
      {m.is_active ? <Pill label={ROLE_LABEL[m.role]} tone={m.role === 'OWNER' ? 'info' : 'neutral'} dot={false} /> : <Pill label="Désactivé" tone="danger" dot={false} />}
      {onPress && <Ionicons name="chevron-forward" size={20} color={colors.textMuted} />}
    </Pressable>
  );
}

/** Équipe de la boutique (propriétaire) : voir, ajouter, changer de rôle, désactiver. */
export default function Equipe() {
  const store = useCurrentStore();
  const me = useSession((s) => s.me);
  const qc = useQueryClient();
  const key = ['members', store?.id];
  const { data, error, isLoading, refetch, isRefetching } = useQuery({
    queryKey: key,
    queryFn: () => listMembers(store!.id),
    enabled: !!store && store.role === 'OWNER',
    retry: false,
  });
  useFocusEffect(
    useCallback(() => {
      void refetch();
    }, [refetch]),
  );

  const [selected, setSelected] = useState<Member | null>(null);
  const [role, setRole] = useState<StaffRole>('CASHIER');
  const [confirmOff, setConfirmOff] = useState(false);
  const [saving, setSaving] = useState<'role' | 'state' | null>(null);
  const [sheetError, setSheetError] = useState<string | null>(null);

  if (store?.role !== 'OWNER') {
    return (
      <Screen edges={['bottom']}>
        <Empty icon="lock-closed-outline" title="Réservé au propriétaire" hint="Seul le propriétaire de la boutique gère l’équipe." />
      </Screen>
    );
  }

  const members = data ?? [];
  const active = members.filter((m) => m.is_active);
  const inactive = members.filter((m) => !m.is_active);
  const max = me?.plan.max_users_per_store ?? 0;
  const full = active.length >= max;

  const open = (m: Member) => {
    setSelected(m);
    setRole(m.role === 'OWNER' ? 'CASHIER' : m.role);
    setConfirmOff(false);
    setSheetError(null);
  };

  const apply = async (patch: { role?: StaffRole; is_active?: boolean }, kind: 'role' | 'state') => {
    if (!selected) return;
    setSaving(kind);
    setSheetError(null);
    try {
      const updated = await updateMember(store.id, selected.user_id, patch);
      qc.setQueryData<Member[]>(key, (old) => old?.map((m) => (m.user_id === updated.user_id ? updated : m)));
      setSelected(null);
    } catch (e) {
      setSheetError(e instanceof ApiError && e.status === 402 ? `${e.message}. Désactivez un autre compte ou passez à une offre supérieure.` : errorText(e));
    } finally {
      setSaving(null);
    }
  };

  return (
    <Screen edges={['bottom']}>
      <T muted>
        {store.name} · {active.length} sur {max} compte{max > 1 ? 's' : ''} actif{max > 1 ? 's' : ''} avec votre offre
      </T>

      {isLoading ? (
        <ActivityIndicator color={colors.primaryText} style={{ marginTop: spacing.xl }} />
      ) : error ? (
        <Banner
          tone="danger"
          title="Équipe indisponible"
          message={errorText(error)}
          action={<Button title="Réessayer" kind="secondary" size="md" loading={isRefetching} onPress={() => void refetch()} />}
        />
      ) : (
        <>
          <View style={{ gap: 8 }}>
            <SectionTitle>Actifs</SectionTitle>
            <View style={{ backgroundColor: colors.surface, borderRadius: radius.lg, overflow: 'hidden' }}>
              {active.map((m, i) => {
                const isMe = m.user_id === me?.user.id;
                return <MemberRow key={m.user_id} m={m} me={isMe} first={i === 0} onPress={isMe || m.role === 'OWNER' ? undefined : () => open(m)} />;
              })}
            </View>
          </View>

          {full ? (
            <Banner
              tone="info"
              title="Limite de l’offre atteinte"
              message={`Votre offre permet ${max} compte${max > 1 ? 's' : ''} actif${max > 1 ? 's' : ''} par boutique, propriétaire compris. Désactivez un compte pour en ajouter un autre.`}
            />
          ) : (
            <Button title="Ajouter un membre" icon="person-add-outline" onPress={() => router.push('/equipe-ajout')} />
          )}

          {inactive.length > 0 && (
            <View style={{ gap: 8 }}>
              <SectionTitle>Désactivés</SectionTitle>
              <View style={{ backgroundColor: colors.surface, borderRadius: radius.lg, overflow: 'hidden' }}>
                {inactive.map((m, i) => (
                  <MemberRow key={m.user_id} m={m} me={false} first={i === 0} onPress={() => open(m)} />
                ))}
              </View>
            </View>
          )}
        </>
      )}

      <Sheet visible={!!selected} onClose={() => setSelected(null)}>
        {selected && (
          <>
            <Row style={{ gap: 12 }}>
              <Avatar name={selected.display_name} muted={!selected.is_active} />
              <View style={{ flex: 1 }}>
                <T variant="h2" numberOfLines={1}>
                  {selected.display_name}
                </T>
                <T variant="small" muted>
                  {selected.phone ?? selected.email}
                  {selected.joined_at ? ` · depuis le ${new Date(selected.joined_at).toLocaleDateString('fr-FR')}` : ''}
                </T>
              </View>
            </Row>

            {selected.is_active ? (
              confirmOff ? (
                <>
                  <Banner
                    tone="danger"
                    title={`Désactiver ${selected.display_name} ?`}
                    message="Ses sessions sont coupées tout de suite et il ne pourra plus se connecter. Ses ventes passées restent dans l’historique. Les ventes enregistrées sur son téléphone et pas encore envoyées ne pourront plus l’être : demandez-lui de synchroniser avant."
                  />
                  {sheetError && <Banner tone="danger" title="Échec" message={sheetError} />}
                  <Button title="Désactiver le compte" kind="danger" loading={saving === 'state'} onPress={() => apply({ is_active: false }, 'state')} />
                  <Button title="Annuler" kind="ghost" onPress={() => setConfirmOff(false)} />
                </>
              ) : (
                <>
                  <View style={{ gap: 10 }}>
                    <SectionTitle>Rôle</SectionTitle>
                    <RoleChoice value="MANAGER" current={role} onPress={() => setRole('MANAGER')} />
                    <RoleChoice value="CASHIER" current={role} onPress={() => setRole('CASHIER')} />
                  </View>
                  {sheetError && <Banner tone="danger" title="Échec" message={sheetError} />}
                  <Button
                    title={role === selected.role ? 'Rôle actuel' : `Nommer ${ROLE_LABEL[role].toLowerCase()}`}
                    disabled={role === selected.role}
                    loading={saving === 'role'}
                    onPress={() => apply({ role }, 'role')}
                  />
                  <Button title="Désactiver le compte" icon="person-remove-outline" kind="ghost" onPress={() => setConfirmOff(true)} />
                </>
              )
            ) : (
              <>
                <T muted>
                  Compte désactivé : {selected.display_name} ne peut plus se connecter. Rôle à la réactivation : {ROLE_LABEL[selected.role].toLowerCase()}.
                </T>
                {sheetError && <Banner tone="danger" title="Échec" message={sheetError} />}
                <Button title="Réactiver le compte" icon="person-add-outline" loading={saving === 'state'} onPress={() => apply({ is_active: true }, 'state')} />
              </>
            )}
          </>
        )}
      </Sheet>
    </Screen>
  );
}
