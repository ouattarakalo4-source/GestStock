// Import par graisse : seules les 6 graisses utilisées sont embarquées dans l'app.
import { Inter_400Regular } from '@expo-google-fonts/inter/400Regular';
import { Inter_500Medium } from '@expo-google-fonts/inter/500Medium';
import { Inter_600SemiBold } from '@expo-google-fonts/inter/600SemiBold';
import { Inter_700Bold } from '@expo-google-fonts/inter/700Bold';
import { Manrope_700Bold } from '@expo-google-fonts/manrope/700Bold';
import { Manrope_800ExtraBold } from '@expo-google-fonts/manrope/800ExtraBold';
import { useFonts } from 'expo-font';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Stack, useSegments } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { useEffect } from 'react';
import { ActivityIndicator, AppState, View } from 'react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import { setSessionExpiredHandler } from '@/api/client';
import { getDb } from '@/db/database';
import { flushUsage, installErrorCounter, track, trackScreen } from '@/lib/usage';
import { useSession } from '@/store/session';
import { SyncEngine } from '@/sync/SyncEngine';
import { colors, fonts } from '@/theme';

const queryClient = new QueryClient();

export default function RootLayout() {
  const phase = useSession((s) => s.phase);
  const [fontsLoaded, fontError] = useFonts({
    Inter_400Regular, Inter_500Medium, Inter_600SemiBold, Inter_700Bold, Manrope_700Bold, Manrope_800ExtraBold,
  });
  const ready = phase !== 'loading' && (fontsLoaded || !!fontError);
  const segments = useSegments();

  // Statistiques anonymes : écran ouvert (nom de route seulement, jamais d'identifiant).
  useEffect(() => {
    if (ready) trackScreen(segments as string[]);
  }, [ready, segments]);

  useEffect(() => {
    installErrorCounter();
    void getDb().then(() => track('app:ouverture'));
    const sub = AppState.addEventListener('change', (st) => {
      if (st === 'active') void track('app:ouverture');
    });
    return () => sub.remove();
  }, []);

  useEffect(() => {
    getDb().then(() => useSession.getState().bootstrap());
    setSessionExpiredHandler(() => void useSession.getState().sessionExpired());
  }, []);

  useEffect(() => {
    if (phase === 'signedIn') SyncEngine.start();
    else SyncEngine.stop();
  }, [phase]);

  // Retour au premier plan : profil à jour (rôle changé par le propriétaire, boutiques, offre).
  useEffect(() => {
    if (phase !== 'signedIn') return;
    void flushUsage();
    const sub = AppState.addEventListener('change', (st) => {
      if (st !== 'active') return;
      useSession.getState().refreshMe().catch(() => undefined);
      void flushUsage();
    });
    return () => sub.remove();
  }, [phase]);

  return (
    <SafeAreaProvider>
      <QueryClientProvider client={queryClient}>
        <StatusBar style="light" />
        {!ready ? (
          <View style={{ flex: 1, backgroundColor: colors.background, alignItems: 'center', justifyContent: 'center' }}>
            <ActivityIndicator color={colors.primaryText} size="large" />
          </View>
        ) : (
          <Stack
            screenOptions={{
              headerStyle: { backgroundColor: colors.background },
              headerTintColor: colors.text,
              headerTitleStyle: { fontFamily: fonts.display, fontSize: 20 },
              headerShadowVisible: false,
              // Bouton retour sans texte : évite « (tabs) » affiché à côté de la flèche sur iPhone.
              headerBackButtonDisplayMode: 'minimal',
              contentStyle: { backgroundColor: colors.background },
            }}
          >
            <Stack.Protected guard={phase === 'signedIn'}>
              <Stack.Screen name="(tabs)" options={{ headerShown: false }} />
              <Stack.Screen name="product/[id]" options={{ title: 'Produit' }} />
              <Stack.Screen name="stock/[id]" options={{ title: 'Mouvement de stock' }} />
              <Stack.Screen name="sale/[id]" options={{ title: 'Détail de la vente' }} />
              <Stack.Screen name="sync" options={{ title: 'Synchronisation' }} />
              <Stack.Screen name="conflict/[opId]" options={{ title: 'Conflit à résoudre' }} />
              <Stack.Screen name="abonnement" options={{ title: 'Abonnement' }} />
              <Stack.Screen name="top-products" options={{ title: 'Meilleures ventes' }} />
              <Stack.Screen name="store-new" options={{ title: 'Nouvelle boutique' }} />
              <Stack.Screen name="equipe" options={{ title: 'Équipe' }} />
              <Stack.Screen name="equipe-ajout" options={{ title: 'Ajouter un membre' }} />
              <Stack.Screen name="compte" options={{ title: 'Mon compte' }} />
              <Stack.Screen name="rapports" options={{ title: 'Rapports' }} />
              <Stack.Screen name="journal" options={{ title: 'Journal des actions' }} />
              <Stack.Screen name="compte-suppression" options={{ title: 'Supprimer mon compte' }} />
              <Stack.Screen name="panier" options={{ title: 'Panier' }} />
              <Stack.Screen name="vente-enregistree" options={{ headerShown: false, gestureEnabled: false }} />
              <Stack.Screen name="scanner" options={{ title: 'Scanner', presentation: 'fullScreenModal', headerShown: false }} />
              <Stack.Screen name="scan-vente" options={{ title: 'Scan en continu', presentation: 'fullScreenModal', headerShown: false }} />
            </Stack.Protected>
            {/* Accessible connecté ou non (lien depuis l'inscription). */}
            <Stack.Screen name="confidentialite" options={{ title: 'Confidentialité' }} />
            <Stack.Protected guard={phase === 'signedOut'}>
              <Stack.Screen name="welcome" options={{ headerShown: false }} />
              <Stack.Screen name="login" options={{ headerShown: false }} />
              <Stack.Screen name="register" options={{ headerShown: false }} />
              <Stack.Screen name="mot-de-passe-oublie" options={{ headerShown: false }} />
              <Stack.Screen name="code-verification" options={{ headerShown: false }} />
              <Stack.Screen name="nouveau-mot-de-passe" options={{ headerShown: false }} />
            </Stack.Protected>
          </Stack>
        )}
      </QueryClientProvider>
    </SafeAreaProvider>
  );
}
