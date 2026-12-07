import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { useEffect } from 'react';
import { ActivityIndicator, View } from 'react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import { setSessionExpiredHandler } from '@/api/client';
import { getDb } from '@/db/database';
import { useSession } from '@/store/session';
import { SyncEngine } from '@/sync/SyncEngine';
import { colors } from '@/theme';

const queryClient = new QueryClient();

export default function RootLayout() {
  const phase = useSession((s) => s.phase);

  useEffect(() => {
    getDb().then(() => useSession.getState().bootstrap());
    setSessionExpiredHandler(() => useSession.getState().signOut());
  }, []);

  useEffect(() => {
    if (phase === 'signedIn') SyncEngine.start();
    else SyncEngine.stop();
  }, [phase]);

  return (
    <SafeAreaProvider>
      <QueryClientProvider client={queryClient}>
        <StatusBar style="light" />
        {phase === 'loading' ? (
          <View style={{ flex: 1, backgroundColor: colors.background, alignItems: 'center', justifyContent: 'center' }}>
            <ActivityIndicator color={colors.primary} size="large" />
          </View>
        ) : (
          <Stack
            screenOptions={{
              headerStyle: { backgroundColor: colors.background },
              headerTintColor: colors.text,
              headerShadowVisible: false,
              contentStyle: { backgroundColor: colors.background },
            }}
          >
            <Stack.Protected guard={phase === 'signedIn'}>
              <Stack.Screen name="(tabs)" options={{ headerShown: false }} />
              <Stack.Screen name="product/[id]" options={{ title: 'Produit' }} />
              <Stack.Screen name="stock/[id]" options={{ title: 'Mouvement de stock' }} />
              <Stack.Screen name="sale/[id]" options={{ title: 'Détail de la vente' }} />
              <Stack.Screen name="sync" options={{ title: 'Synchronisation' }} />
              <Stack.Screen name="top-products" options={{ title: 'Meilleures ventes' }} />
              <Stack.Screen name="store-new" options={{ title: 'Nouvelle boutique' }} />
              <Stack.Screen name="scanner" options={{ title: 'Scanner', presentation: 'fullScreenModal', headerShown: false }} />
            </Stack.Protected>
            <Stack.Protected guard={phase === 'signedOut'}>
              <Stack.Screen name="welcome" options={{ headerShown: false }} />
              <Stack.Screen name="login" options={{ title: 'Connexion' }} />
              <Stack.Screen name="register" options={{ title: 'Créer un compte' }} />
            </Stack.Protected>
          </Stack>
        )}
      </QueryClientProvider>
    </SafeAreaProvider>
  );
}
