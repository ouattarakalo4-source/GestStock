import { Ionicons } from '@expo/vector-icons';
import { Tabs } from 'expo-router/js-tabs';
import { View } from 'react-native';

import { DeletionPending } from '@/components/DeletionPending';
import { useSession } from '@/store/session';
import { colors, fonts } from '@/theme';

type IconName = React.ComponentProps<typeof Ionicons>['name'];

/** Icône Material 3 : indicateur émeraude derrière l'icône de l'onglet actif uniquement. */
const tab = (title: string, icon: IconName, iconActive: IconName) => ({
  title,
  tabBarAccessibilityLabel: title,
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
  const pendingDeletion = useSession((s) => s.me?.privacy?.deletion_scheduled_for);
  if (pendingDeletion) return <DeletionPending date={pendingDeletion} />;
  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarStyle: { backgroundColor: colors.surface, borderTopWidth: 0, height: 80, paddingTop: 10, paddingBottom: 12 },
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
