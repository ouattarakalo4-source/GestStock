import { Ionicons } from '@expo/vector-icons';
import { Tabs } from 'expo-router/js-tabs';
import { View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { useState } from 'react';

import { DeletionPending } from '@/components/DeletionPending';
import { PolicyGate } from '@/components/PolicyGate';
import { useSession } from '@/store/session';
import { colors, fonts } from '@/theme';

type IconName = React.ComponentProps<typeof Ionicons>['name'];

/** Icône Material 3 : indicateur émeraude derrière l'icône de l'onglet actif uniquement. */
const tab = (title: string, icon: IconName, iconActive: IconName) => ({
  title,
  tabBarAccessibilityLabel: title,
  // Repère des tests automatiques (mobile/.maestro) : onglet-accueil, onglet-vente…
  tabBarButtonTestID: `onglet-${title.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '')}`,
  tabBarIcon: ({ focused }: { focused: boolean }) => (
    <View
      style={{
        width: 64,
        height: 32,
        borderRadius: 16,
        alignItems: 'center',
        justifyContent: 'center',
        backgroundColor: focused ? colors.primarySoft : 'transparent',
      }}
    >
      <Ionicons name={focused ? iconActive : icon} size={22} color={focused ? colors.primaryText : colors.textMuted} />
    </View>
  ),
});

export default function TabsLayout() {
  const privacy = useSession((s) => s.me?.privacy);
  const [later, setLater] = useState(false);
  // Zone des boutons Android (ou du trait iPhone) : la barre s'agrandit d'autant pour rester au-dessus.
  const bottom = Math.max(useSafeAreaInsets().bottom, 12);
  if (privacy?.deletion_scheduled_for) return <DeletionPending date={privacy.deletion_scheduled_for} />;
  if (privacy && !later && privacy.accepted_policy_version !== privacy.policy_version) {
    return <PolicyGate version={privacy.policy_version} isUpdate={!!privacy.accepted_policy_version} onLater={() => setLater(true)} />;
  }
  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarStyle: { backgroundColor: colors.surface, borderTopWidth: 0, height: 68 + bottom, paddingTop: 10, paddingBottom: bottom },
        tabBarActiveTintColor: colors.text,
        tabBarInactiveTintColor: colors.textMuted,
        tabBarLabelStyle: { fontSize: 12, fontFamily: fonts.semibold, marginTop: 4 },
      }}
    >
      <Tabs.Screen name="index" options={tab('Accueil', 'home-outline', 'home')} />
      <Tabs.Screen name="caisse" options={tab('Vente', 'cart-outline', 'cart')} />
      <Tabs.Screen name="products" options={tab('Produits', 'cube-outline', 'cube')} />
      <Tabs.Screen name="sales" options={tab('Ventes', 'receipt-outline', 'receipt')} />
      <Tabs.Screen name="more" options={tab('Plus', 'grid-outline', 'grid')} />
    </Tabs>
  );
}
