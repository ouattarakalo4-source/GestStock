import { Ionicons } from '@expo/vector-icons';
import { router } from 'expo-router';
import { ActivityIndicator, Pressable, Text } from 'react-native';

import { useSync } from '@/sync/SyncEngine';
import { colors, font, radius } from '@/theme';

import type { IconName } from './ui';

/**
 * Indicateur discret mais toujours visible : l'utilisateur sait si ses
 * données sont seulement enregistrées sur le téléphone ou déjà synchronisées.
 */
export function SyncIndicator() {
  const { phase, online, pending, conflicts, failed } = useSync();

  let icon: IconName = 'cloud-done-outline';
  let label = 'Synchronisé';
  let color: string = colors.success;

  if (conflicts > 0) {
    icon = 'alert-circle-outline';
    label = `${conflicts} conflit${conflicts > 1 ? 's' : ''}`;
    color = colors.danger;
  } else if (phase === 'syncing') {
    label = 'Synchronisation…';
    color = colors.info;
  } else if (!online || phase === 'offline') {
    icon = 'cloud-offline-outline';
    label = pending ? `Hors ligne · ${pending} en attente` : 'Hors ligne';
    color = colors.warning;
  } else if (failed > 0 || phase === 'error') {
    icon = 'warning-outline';
    label = 'Échec de synchronisation';
    color = colors.danger;
  } else if (pending > 0) {
    icon = 'cloud-upload-outline';
    label = `${pending} en attente`;
    color = colors.warning;
  }

  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={`État de synchronisation : ${label}`}
      onPress={() => router.push('/sync')}
      style={{
        flexDirection: 'row',
        alignItems: 'center',
        gap: 6,
        paddingHorizontal: 10,
        paddingVertical: 5,
        borderRadius: radius.pill,
        backgroundColor: `${color}1F`,
        borderWidth: 1,
        borderColor: `${color}55`,
      }}
    >
      {phase === 'syncing' ? <ActivityIndicator size="small" color={color} /> : <Ionicons name={icon} size={15} color={color} />}
      <Text style={[font.small, { color, fontWeight: '600' }]}>{label}</Text>
    </Pressable>
  );
}

/** Petite pastille d'état pour une ligne (vente, produit). */
export function SyncDot({ status }: { status: string }) {
  if (status === 'SYNCED') return null;
  const color = status === 'CONFLICT' || status === 'FAILED' ? colors.danger : colors.warning;
  const icon: IconName = status === 'CONFLICT' ? 'alert-circle' : status === 'FAILED' ? 'warning' : 'time-outline';
  return <Ionicons name={icon} size={14} color={color} accessibilityLabel="Non synchronisé" />;
}
