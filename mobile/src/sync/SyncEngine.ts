import NetInfo from '@react-native-community/netinfo';
import { AppState, type AppStateStatus } from 'react-native';
import { create } from 'zustand';

import { api, ApiError, NetworkError } from '@/api/client';
import { kvGet, kvSet } from '@/db/database';
import {
  applyPull,
  applyPushResults,
  markOpsRetry,
  outboxCounts,
  recoverInterruptedOps,
  takeOpsToSend,
  type PullPayload,
  type PushResult,
} from '@/db/repo';
import { useSession } from '@/store/session';

export type SyncPhase = 'idle' | 'syncing' | 'offline' | 'error';

interface SyncState {
  phase: SyncPhase;
  online: boolean;
  pending: number;
  failed: number;
  conflicts: number;
  lastSyncAt: string | null;
  lastError: string | null;
}

export const useSync = create<SyncState>(() => ({
  phase: 'idle',
  online: true,
  pending: 0,
  failed: 0,
  conflicts: 0,
  lastSyncAt: null,
  lastError: null,
}));

const BATCH = 50;
const PERIODIC_MS = 60_000;

/**
 * Moteur de synchronisation.
 * Déclencheurs : démarrage, retour au premier plan, retour du réseau, écriture
 * locale (avec court délai), bouton « Synchroniser maintenant », minuterie 60 s.
 * Un seul cycle à la fois ; un cycle demandé pendant un autre est rejoué ensuite.
 */
class SyncEngineImpl {
  private running = false;
  private again = false;
  private started = false;
  private debounce: ReturnType<typeof setTimeout> | null = null;
  private timer: ReturnType<typeof setInterval> | null = null;
  private unsubscribers: (() => void)[] = [];

  async start() {
    if (this.started) return;
    this.started = true;
    await recoverInterruptedOps();
    await this.refreshCounts();

    this.unsubscribers.push(
      NetInfo.addEventListener((s) => {
        const online = !!s.isConnected && s.isInternetReachable !== false;
        const wasOffline = !useSync.getState().online;
        useSync.setState({ online, phase: online ? useSync.getState().phase : 'offline' });
        if (online && wasOffline) this.trigger('network');
      }),
    );
    const sub = AppState.addEventListener('change', (st: AppStateStatus) => {
      if (st === 'active') this.trigger('resume');
    });
    this.unsubscribers.push(() => sub.remove());
    this.timer = setInterval(() => this.trigger('timer'), PERIODIC_MS);
    this.trigger('startup');
  }

  stop() {
    this.unsubscribers.forEach((u) => u());
    this.unsubscribers = [];
    if (this.timer) clearInterval(this.timer);
    this.timer = null;
    this.started = false;
  }

  /** À appeler après chaque écriture locale. */
  notifyLocalChange() {
    useSession.getState().bump();
    this.refreshCounts();
    if (this.debounce) clearTimeout(this.debounce);
    this.debounce = setTimeout(() => this.trigger('local'), 1500);
  }

  async syncNow(): Promise<void> {
    await this.run();
  }

  trigger(_reason: string) {
    this.run().catch(() => undefined);
  }

  async refreshCounts() {
    const c = await outboxCounts();
    useSync.setState({ pending: c.PENDING + c.SYNCING + c.FAILED, failed: c.FAILED, conflicts: c.CONFLICT });
  }

  private async run() {
    if (this.running) {
      this.again = true;
      return;
    }
    const session = useSession.getState();
    if (session.phase !== 'signedIn' || !session.me) return;
    // Suppression programmée : le serveur refuse tout (423) ; les opérations locales restent en file.
    if (session.me.privacy?.deletion_scheduled_for) return;
    this.running = true;
    useSync.setState({ phase: 'syncing', lastError: null });
    try {
      do {
        this.again = false;
        await this.pushAll(session.deviceId);
        await this.pullAll();
      } while (this.again);
      useSync.setState({ phase: 'idle', online: true, lastSyncAt: new Date().toISOString() });
    } catch (e) {
      if (e instanceof NetworkError) {
        useSync.setState({ phase: 'offline', online: false, lastError: 'En attente de connexion' });
      } else {
        useSync.setState({ phase: 'error', lastError: e instanceof Error ? e.message : String(e) });
      }
    } finally {
      this.running = false;
      await this.refreshCounts();
      useSession.getState().bump();
    }
  }

  private async pushAll(deviceId: string) {
    for (;;) {
      const ops = await takeOpsToSend(BATCH);
      if (ops.length === 0) return;
      await this.refreshCounts();
      let results: PushResult[];
      try {
        const res = await api<{ results: PushResult[] }>('/sync/push', {
          method: 'POST',
          body: JSON.stringify({
            device_id: deviceId,
            operations: ops.map((o) => ({
              op_id: o.op_id,
              store_id: o.store_id,
              type: o.type,
              payload: JSON.parse(o.payload),
              client_created_at: o.created_at,
            })),
          }),
        });
        results = res.results;
      } catch (e) {
        // Réseau ou serveur indisponible : réessai progressif, rien n'est perdu
        await markOpsRetry(ops, e instanceof Error ? e.message : 'Erreur inconnue');
        throw e instanceof ApiError || e instanceof NetworkError ? e : new NetworkError('Serveur injoignable');
      }
      await applyPushResults(ops, results);
      if (ops.length < BATCH) return;
    }
  }

  private async pullAll() {
    const me = useSession.getState().me;
    if (!me) return;
    for (const store of me.stores) {
      const key = `cursor:${store.id}`;
      let cursor = parseInt((await kvGet(key)) ?? '0', 10);
      for (;;) {
        const data = await api<PullPayload>(`/stores/${store.id}/sync/pull?since=${cursor}`);
        await applyPull(data);
        cursor = data.cursor;
        await kvSet(key, String(cursor));
        if (!data.has_more) break;
      }
    }
  }
}

export const SyncEngine = new SyncEngineImpl();
