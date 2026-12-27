import { Ionicons } from '@expo/vector-icons';
import { useState } from 'react';
import { Modal, Pressable, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { useCurrentStore, useSession } from '@/store/session';
import { colors, radius, spacing } from '@/theme';

import { T } from './ui';

/** Sélecteur de boutique (affiché seulement si l'utilisateur en a plusieurs). */
export function StoreSwitcher() {
  const me = useSession((s) => s.me);
  const setStore = useSession((s) => s.setStore);
  const current = useCurrentStore();
  const [open, setOpen] = useState(false);
  const insets = useSafeAreaInsets();
  if (!me || !current) return null;
  const many = me.stores.length > 1;

  return (
    <>
      <Pressable
        disabled={!many}
        onPress={() => setOpen(true)}
        accessibilityLabel={`Boutique : ${current.name}${many ? ', changer de boutique' : ''}`}
        style={{ flexDirection: 'row', alignItems: 'center', gap: 12, flexShrink: 1 }}
      >
        <View style={{ width: 40, height: 40, borderRadius: 12, backgroundColor: colors.surfaceAlt, alignItems: 'center', justifyContent: 'center' }}>
          <Ionicons name="storefront-outline" size={20} color={colors.text} />
        </View>
        <View style={{ flexShrink: 1 }}>
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: 4 }}>
            <T variant="h2" numberOfLines={1} style={{ fontSize: 16, lineHeight: 20, flexShrink: 1 }}>
              {current.name}
            </T>
            {many && <Ionicons name="chevron-down" size={16} color={colors.textMuted} />}
          </View>
          <T variant="tiny" muted>
            {{ OWNER: 'Propriétaire', MANAGER: 'Gérant', CASHIER: 'Caissier' }[current.role]}
          </T>
        </View>
      </Pressable>
      <Modal visible={open} transparent animationType="fade" onRequestClose={() => setOpen(false)}>
        <Pressable style={{ flex: 1, backgroundColor: 'rgba(4,8,18,0.62)', justifyContent: 'flex-end' }} onPress={() => setOpen(false)}>
          <View
            style={{
              backgroundColor: colors.surface,
              padding: spacing.lg,
              gap: spacing.sm,
              borderTopLeftRadius: radius.sheet,
              borderTopRightRadius: radius.sheet,
              paddingBottom: Math.max(insets.bottom, 24) + 16,
            }}
          >
            <T variant="h2">Changer de boutique</T>
            {me.stores.map((s) => (
              <Pressable
                key={s.id}
                onPress={async () => {
                  await setStore(s.id);
                  setOpen(false);
                }}
                style={{
                  padding: spacing.md,
                  borderRadius: radius.sm,
                  backgroundColor: s.id === current.id ? colors.primarySoft : colors.surfaceAlt,
                  minHeight: 52,
                  flexDirection: 'row',
                  alignItems: 'center',
                  gap: spacing.sm,
                }}
              >
                <Ionicons name="storefront" size={18} color={colors.text} />
                <T style={{ flex: 1 }}>{s.name}</T>
                {s.id === current.id && <Ionicons name="checkmark" size={18} color={colors.primaryText} />}
              </Pressable>
            ))}
          </View>
        </Pressable>
      </Modal>
    </>
  );
}
