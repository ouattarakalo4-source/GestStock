import { create } from 'zustand';

import { clearTokens, fetchMe, hasSession, type Me, type MeStore } from '@/api/client';
import { kvGet, kvSet, resetLocalData } from '@/db/database';
import { uuid } from '@/lib/util';

type Phase = 'loading' | 'signedOut' | 'signedIn';

interface SessionState {
  phase: Phase;
  me: Me | null;
  storeId: string | null;
  deviceId: string;
  /** Incrémenté après chaque écriture locale ou synchro : les écrans se rafraîchissent. */
  dataVersion: number;
  bootstrap: () => Promise<void>;
  refreshMe: () => Promise<void>;
  setStore: (id: string) => Promise<void>;
  signOut: () => Promise<void>;
  bump: () => void;
}

export const useSession = create<SessionState>((set, get) => ({
  phase: 'loading',
  me: null,
  storeId: null,
  deviceId: '',
  dataVersion: 0,

  bootstrap: async () => {
    let deviceId = await kvGet('device_id');
    if (!deviceId) {
      deviceId = uuid().replace(/-/g, '').slice(0, 12);
      await kvSet('device_id', deviceId);
    }
    set({ deviceId });
    if (!(await hasSession())) {
      set({ phase: 'signedOut' });
      return;
    }
    // Profil en cache : l'application démarre même sans connexion
    const cached = await kvGet('me');
    const storeId = await kvGet('current_store');
    if (cached) {
      const me = JSON.parse(cached) as Me;
      set({ me, storeId: storeId ?? me.stores[0]?.id ?? null, phase: 'signedIn' });
      get().refreshMe().catch(() => undefined);
    } else {
      try {
        await get().refreshMe();
        set({ phase: 'signedIn' });
      } catch {
        set({ phase: 'signedOut' });
      }
    }
  },

  refreshMe: async () => {
    const me = await fetchMe();
    await kvSet('me', JSON.stringify(me));
    const current = get().storeId;
    const storeId = me.stores.some((s) => s.id === current) ? current : me.stores[0]?.id ?? null;
    if (storeId) await kvSet('current_store', storeId);
    set({ me, storeId });
  },

  setStore: async (id) => {
    await kvSet('current_store', id);
    set((s) => ({ storeId: id, dataVersion: s.dataVersion + 1 }));
  },

  signOut: async () => {
    await clearTokens();
    await resetLocalData();
    set({ me: null, storeId: null, phase: 'signedOut' });
  },

  bump: () => set((s) => ({ dataVersion: s.dataVersion + 1 })),
}));

export function useCurrentStore(): MeStore | null {
  return useSession((s) => s.me?.stores.find((st) => st.id === s.storeId) ?? null);
}

/** Permission côté interface (le serveur reste l'autorité). */
export function useCan(permission: string): boolean {
  return useSession((s) => {
    const store = s.me?.stores.find((st) => st.id === s.storeId);
    return !!store && !!s.me?.permissions[permission]?.includes(store.role);
  });
}
