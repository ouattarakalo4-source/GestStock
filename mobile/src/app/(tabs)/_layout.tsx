import { Ionicons } from '@expo/vector-icons';
import type { ColorValue } from 'react-native';
import { Tabs } from 'expo-router/js-tabs';

import { colors } from '@/theme';

type IconName = React.ComponentProps<typeof Ionicons>['name'];

const tab = (title: string, icon: IconName) => ({
  title,
  tabBarIcon: ({ color, size }: { color: ColorValue; size: number }) => (
    <Ionicons name={icon} color={typeof color === 'string' ? color : undefined} size={size} />
  ),
});

export default function TabsLayout() {
  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarStyle: { backgroundColor: colors.surface, borderTopColor: colors.border, height: 64, paddingBottom: 8 },
        tabBarActiveTintColor: colors.primary,
        tabBarInactiveTintColor: colors.textMuted,
        tabBarLabelStyle: { fontSize: 12, fontWeight: '600' },
      }}
    >
      <Tabs.Screen name="index" options={tab('Accueil', 'home-outline')} />
      <Tabs.Screen name="caisse" options={tab('Caisse', 'cart-outline')} />
      <Tabs.Screen name="products" options={tab('Produits', 'cube-outline')} />
      <Tabs.Screen name="sales" options={tab('Ventes', 'receipt-outline')} />
      <Tabs.Screen name="more" options={tab('Plus', 'menu-outline')} />
    </Tabs>
  );
}
