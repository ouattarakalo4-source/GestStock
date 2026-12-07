import { Ionicons } from '@expo/vector-icons';
import { Text, View } from 'react-native';

import type { SyncStatus } from '@/db/repo';
import { colors, fonts, tints } from '@/theme';

import type { IconName } from './ui';

/**
 * Signature GestStock : la piste Téléphone → En attente → Serveur.
 * Montre où se trouve un enregistrement tant que le serveur ne l'a pas confirmé.
 */
const STEPS: { icon: IconName; label: string }[] = [
  { icon: 'phone-portrait-outline', label: 'Téléphone' },
  { icon: 'cloud-upload-outline', label: 'En attente' },
  { icon: 'server-outline', label: 'Serveur' },
];

export function stageOf(status: SyncStatus): 1 | 2 | 3 {
  return status === 'SYNCED' ? 3 : 2;
}

export function SyncTrack({ status, compact }: { status: SyncStatus; compact?: boolean }) {
  const stage = stageOf(status);
  const problem = status === 'FAILED' || status === 'CONFLICT';
  const color = problem ? colors.dangerText : stage === 3 ? colors.success : colors.warning;
  const tint = problem ? tints.danger : stage === 3 ? tints.success : tints.warning;
  const label = problem
    ? status === 'CONFLICT' ? 'Conflit à résoudre' : 'Échec d’envoi'
    : stage === 3 ? 'Confirmé par le serveur' : 'En attente d’envoi';

  if (compact) {
    return (
      <View accessibilityLabel={label} style={{ flexDirection: 'row', alignItems: 'center', gap: 3 }}>
        {[1, 2, 3].map((i) => (
          <View key={i} style={{ flexDirection: 'row', alignItems: 'center', gap: 3 }}>
            <View style={{ width: 7, height: 7, borderRadius: 4, borderWidth: 1.5, borderColor: i <= stage ? color : colors.textDisabled, backgroundColor: i <= stage ? color : 'transparent' }} />
            {i < 3 && <View style={{ width: 8, height: 1.5, backgroundColor: i < stage ? color : colors.textDisabled }} />}
          </View>
        ))}
        <Text style={{ marginLeft: 6, fontFamily: fonts.semibold, fontSize: 12, color }}>{label}</Text>
      </View>
    );
  }

  return (
    <View accessibilityLabel={label} style={{ flexDirection: 'row', alignItems: 'flex-start' }}>
      {STEPS.map((s, i) => {
        const on = i < stage;
        const c = on ? color : colors.textDisabled;
        return (
          <View key={s.label} style={{ flexDirection: 'row', alignItems: 'flex-start', flex: i < 2 ? 1 : 0 }}>
            <View style={{ alignItems: 'center', gap: 6, width: 76 }}>
              <View style={{ width: 44, height: 44, borderRadius: 22, borderWidth: 1.5, borderColor: c, backgroundColor: on ? tint : colors.surfaceAlt, alignItems: 'center', justifyContent: 'center' }}>
                <Ionicons name={s.icon} size={20} color={c} />
              </View>
              <Text style={{ fontFamily: fonts.semibold, fontSize: 12, color: on ? colors.text : colors.textMuted }}>{s.label}</Text>
            </View>
            {i < 2 && <View style={{ flex: 1, height: 2, marginTop: 21, backgroundColor: i + 1 < stage ? color : colors.borderStrong }} />}
          </View>
        );
      })}
    </View>
  );
}
