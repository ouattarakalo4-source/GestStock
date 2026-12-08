import type { ReactNode } from 'react';
import { Modal, Pressable, ScrollView, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { colors, radius, spacing } from '@/theme';

/** Feuille du bas (Material 3) : fond assombri, poignée, contenu défilant si besoin. */
export function Sheet({ visible, onClose, children }: { visible: boolean; onClose: () => void; children: ReactNode }) {
  const insets = useSafeAreaInsets();
  return (
    <Modal visible={visible} transparent animationType="slide" onRequestClose={onClose} statusBarTranslucent>
      <Pressable style={{ flex: 1, backgroundColor: 'rgba(4,8,18,0.62)' }} onPress={onClose} accessibilityLabel="Fermer" />
      <View
        accessibilityViewIsModal
        style={{
          maxHeight: '88%',
          backgroundColor: colors.surface,
          borderTopLeftRadius: radius.sheet,
          borderTopRightRadius: radius.sheet,
          paddingTop: 10,
        }}
      >
        <View style={{ alignSelf: 'center', width: 32, height: 4, borderRadius: 2, backgroundColor: colors.textDisabled, marginBottom: 10 }} />
        <ScrollView
          keyboardShouldPersistTaps="handled"
          contentContainerStyle={{ paddingHorizontal: spacing.page, paddingBottom: Math.max(insets.bottom, 16) + 16, gap: 14 }}
        >
          {children}
        </ScrollView>
      </View>
    </Modal>
  );
}
