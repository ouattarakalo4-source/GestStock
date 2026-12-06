import { Ionicons } from '@expo/vector-icons';
import { useState } from 'react';
import { Modal, Pressable, View } from 'react-native';

import { useCurrentStore, useSession } from '@/store/session';
import { colors, radius, spacing } from '@/theme';

import { T } from './ui';

/** Sélecteur de boutique (affiché seulement si l'utilisateur en a plusieurs). */
export function StoreSwitcher() {
  const me = useSession((s) => s.me);
  const setStore = useSession((s) => s.setStore);
  const current = useCurrentStore();
  const [open, setOpen] = useState(false);
  if (!me || !current) return null;
  const many = me.stores.length > 1;

  return (
    <>
      <Pressable
        disabled={!many}
        onPress={() => setOpen(true)}
        accessibilityLabel={`Boutique : ${current.name}${many ? ', changer de boutique' : ''}`}
        style={{ flexDirection: 'row', alignItems: 'center', gap: 6 }}
      >
        <Ionicons name="storefront-outline" size={18} color={colors.textMuted} />
        <T variant="h3" numberOfLines={1}>
          {current.name}
        </T>
        {many && <Ionicons name="chevron-down" size={16} color={colors.textMuted} />}
      </Pressable>
      <Modal visible={open} transparent animationType="fade" onRequestClose={() => setOpen(false)}>
        <Pressable style={{ flex: 1, backgroundColor: '#000A', justifyContent: 'flex-end' }} onPress={() => setOpen(false)}>
          <View
            style={{
              backgroundColor: colors.surface,
              padding: spacing.lg,
              gap: spacing.sm,
              borderTopLeftRadius: radius.lg,
              borderTopRightRadius: radius.lg,
              paddingBottom: 40,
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
                  backgroundColor: s.id === current.id ? colors.accent : colors.surfaceAlt,
                  flexDirection: 'row',
                  alignItems: 'center',
                  gap: spacing.sm,
                }}
              >
                <Ionicons name="storefront" size={18} color={colors.text} />
                <T style={{ flex: 1 }}>{s.name}</T>
                {s.id === current.id && <Ionicons name="checkmark" size={18} color={colors.primary} />}
              </Pressable>
            ))}
          </View>
        </Pressable>
      </Modal>
    </>
  );
}
