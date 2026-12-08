import { router, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { Pressable, View } from 'react-native';

import { Banner, Button, Empty, Row, Screen, T, Thumb } from '@/components/ui';
import { getOp, listCategories, resolveKeepMine, resolveKeepServer } from '@/db/repo';
import { useLocal } from '@/lib/hooks';
import { describeOp } from '@/lib/ops';
import { formatDateTime, formatFCFA } from '@/lib/util';
import { useSession } from '@/store/session';
import { SyncEngine } from '@/sync/SyncEngine';
import { colors, radius } from '@/theme';

type Fields = Record<string, unknown>;

const FIELDS: { key: string; label: string; money?: boolean }[] = [
  { key: 'name', label: 'Nom' },
  { key: 'sale_price', label: 'Prix de vente', money: true },
  { key: 'purchase_price', label: 'Prix d’achat', money: true },
  { key: 'sku', label: 'Référence (SKU)' },
  { key: 'barcode', label: 'Code-barres' },
  { key: 'category_id', label: 'Catégorie' },
  { key: 'alert_threshold', label: 'Seuil d’alerte' },
  { key: 'description', label: 'Description' },
  { key: 'is_archived', label: 'Archivé' },
];

/**
 * Conflit de synchronisation : la même fiche a été modifiée ici et sur un autre appareil.
 * Rien n'est écrasé sans un choix explicite ; « Décider plus tard » garde la modification sur ce téléphone.
 */
export default function ConflictScreen() {
  const { opId } = useLocalSearchParams<{ opId: string }>();
  const storeId = useSession((s) => s.storeId)!;
  const { data: op, isFetched } = useLocal(['op', opId], () => getOp(opId));
  const { data: categories = [] } = useLocal(['categories'], () => listCategories(storeId));
  const [choice, setChoice] = useState<'mine' | 'server'>('mine');
  const [busy, setBusy] = useState(false);

  if (isFetched && (!op || op.status !== 'CONFLICT')) {
    return (
      <Screen edges={['bottom']}>
        <Empty icon="checkmark-done-outline" title="Conflit déjà résolu" action={<Button title="Retour" kind="ghost" onPress={() => router.back()} />} />
      </Screen>
    );
  }
  if (!op) return null;

  const mine: Fields = JSON.parse(op.payload);
  const server: Fields | null = op.server_entity ? JSON.parse(op.server_entity) : null;
  const show = (k: string, v: unknown, money?: boolean) => {
    if (v === null || v === undefined || v === '') return '—';
    if (k === 'category_id') return categories.find((c) => c.id === v)?.name ?? 'Autre catégorie';
    if (k === 'is_archived') return v ? 'Oui' : 'Non';
    return money ? formatFCFA(Number(v)) : String(v);
  };
  const diffs = server ? FIELDS.filter((f) => f.key in mine && String(mine[f.key] ?? '') !== String(server[f.key] ?? '')) : [];
  const title = describeOp(op).title;

  const apply = async () => {
    setBusy(true);
    try {
      if (choice === 'server') await resolveKeepServer(op);
      else await resolveKeepMine(op);
      SyncEngine.notifyLocalChange();
      router.back();
    } finally {
      setBusy(false);
    }
  };

  const Option = ({ value, label, who, values }: { value: 'mine' | 'server'; label: string; who: string; values: Fields | null }) => {
    const on = choice === value;
    return (
      <Pressable
        accessibilityRole="radio"
        accessibilityState={{ checked: on }}
        onPress={() => setChoice(value)}
        style={{ gap: 10, padding: 16, borderRadius: radius.lg, backgroundColor: on ? colors.primarySoft : colors.surface, borderWidth: on ? 2 : 1, borderColor: on ? colors.primaryText : colors.borderStrong }}
      >
        <Row style={{ gap: 12 }}>
          <View style={{ width: 22, height: 22, borderRadius: 11, borderWidth: 2, borderColor: on ? colors.primaryText : colors.textMuted, alignItems: 'center', justifyContent: 'center' }}>
            {on && <View style={{ width: 12, height: 12, borderRadius: 6, backgroundColor: colors.primaryText }} />}
          </View>
          <T variant="h3" style={{ flex: 1 }}>
            {label}
          </T>
        </Row>
        <T variant="small" muted>
          {who}
        </T>
        {values &&
          diffs.map((f) => (
            <Row key={f.key} style={{ justifyContent: 'space-between' }}>
              <T variant="small" muted>
                {f.label}
              </T>
              <T variant="h3" style={{ fontSize: 15 }}>
                {show(f.key, values[f.key], f.money)}
              </T>
            </Row>
          ))}
      </Pressable>
    );
  };

  return (
    <Screen edges={['bottom']}>
      <Row style={{ gap: 14, alignItems: 'flex-start' }}>
        <Thumb size={56} icon="git-compare-outline" tone="danger" />
        <View style={{ flex: 1, gap: 4 }}>
          <T variant="h2">{title}</T>
          <T variant="small" muted>
            Modifié ici et sur un autre appareil avant l’envoi. Choisissez la version à garder.
          </T>
        </View>
      </Row>
      {server ? (
        diffs.length === 0 && <T muted>Les deux versions sont identiques sur les champs affichés.</T>
      ) : (
        <Banner tone="info" title="Version du serveur non transmise" message="Garder la version du serveur annule votre modification ; garder ce téléphone la renvoie." />
      )}
      <Option value="server" label="Garder la version du serveur" who={server?.updated_at ? `Enregistrée sur le serveur le ${formatDateTime(String(server.updated_at))}` : 'Celle déjà enregistrée sur le serveur'} values={server} />
      <Option value="mine" label="Garder la version de ce téléphone" who={`Votre modification du ${formatDateTime(op.created_at)}`} values={mine} />
      <Banner
        tone="warning"
        title="Conséquence de ce choix"
        message={
          choice === 'mine'
            ? 'Votre version remplacera celle du serveur sur tous les appareils. Les ventes déjà faites gardent le prix auquel elles ont été conclues.'
            : 'Votre modification est abandonnée : ce téléphone reprend la version du serveur. Les ventes déjà faites ne changent pas.'
        }
      />
      <Button title={choice === 'mine' ? 'Appliquer : garder ce téléphone' : 'Appliquer : garder le serveur'} loading={busy} onPress={apply} />
      <Button title="Décider plus tard" kind="text" onPress={() => router.back()} />
      <T variant="tiny" muted style={{ textAlign: 'center' }}>
        Tant que le conflit n’est pas résolu, la modification reste sur ce téléphone et n’est pas envoyée.
      </T>
    </Screen>
  );
}
