import { useQuery } from '@tanstack/react-query';
import { create } from 'zustand';

import { useSession } from '@/store/session';

/**
 * Lecture de la base locale via TanStack Query. La clé inclut `dataVersion`,
 * incrémenté après chaque écriture ou synchronisation : les écrans se mettent
 * à jour automatiquement, en ligne comme hors ligne.
 */
export function useLocal<T>(key: unknown[], fn: () => Promise<T>, enabled = true) {
  const dataVersion = useSession((s) => s.dataVersion);
  const storeId = useSession((s) => s.storeId);
  return useQuery({
    queryKey: ['local', storeId, dataVersion, ...key],
    queryFn: fn,
    enabled: enabled && !!storeId,
    networkMode: 'always',
    staleTime: Infinity,
    placeholderData: (prev) => prev,
  });
}

/** Passage du résultat de l'écran scanner à l'écran appelant. */
interface ScannerState {
  onScan: ((code: string) => void) | null;
  request: (cb: (code: string) => void) => void;
}

export const useScanner = create<ScannerState>((set) => ({
  onScan: null,
  request: (cb) => set({ onScan: cb }),
}));
