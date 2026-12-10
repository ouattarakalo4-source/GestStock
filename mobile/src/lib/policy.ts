import { useQuery } from '@tanstack/react-query';

import { getPrivacyPolicy, type PrivacyPolicy } from '@/api/client';
import { kvGet, kvSet } from '@/db/database';

const KEY = 'privacy_policy';

/** Politique de confidentialité : version du serveur, sinon dernière copie gardée sur le téléphone. */
export function usePrivacyPolicy() {
  return useQuery<PrivacyPolicy & { offline?: boolean }>({
    queryKey: ['privacy-policy'],
    retry: false,
    staleTime: 60 * 60 * 1000,
    queryFn: async () => {
      try {
        const policy = await getPrivacyPolicy();
        await kvSet(KEY, JSON.stringify(policy));
        return policy;
      } catch (e) {
        const cached = await kvGet(KEY);
        if (cached) return { ...(JSON.parse(cached) as PrivacyPolicy), offline: true };
        throw e;
      }
    },
  });
}
