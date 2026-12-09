import { Ionicons } from '@expo/vector-icons';
import { Pressable, View } from 'react-native';

import { T } from '@/components/ui';
import { ROLE_INFO, ROLE_LABEL, type StaffRole } from '@/lib/roles';
import { colors, radius } from '@/theme';

/** Choix d'un rôle (Gérant / Caissier) avec ce qu'il permet. */
export function RoleChoice({ value, current, onPress }: { value: StaffRole; current: StaffRole; onPress: () => void }) {
  const on = value === current;
  return (
    <Pressable
      accessibilityRole="radio"
      accessibilityState={{ checked: on }}
      onPress={onPress}
      style={{
        flexDirection: 'row',
        gap: 12,
        padding: 14,
        borderRadius: radius.lg,
        borderWidth: on ? 2 : 1,
        borderColor: on ? colors.primaryText : colors.border,
        backgroundColor: on ? colors.primarySoft : colors.background,
      }}
    >
      <Ionicons name={ROLE_INFO[value].icon} size={22} color={on ? colors.primaryText : colors.textMuted} />
      <View style={{ flex: 1, gap: 2 }}>
        <T variant="h3">{ROLE_LABEL[value]}</T>
        <T variant="small" muted>
          {ROLE_INFO[value].can}
        </T>
      </View>
      <Ionicons name={on ? 'radio-button-on' : 'radio-button-off'} size={22} color={on ? colors.primaryText : colors.textMuted} />
    </Pressable>
  );
}

