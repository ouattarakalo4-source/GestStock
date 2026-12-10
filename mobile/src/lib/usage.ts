import Constants from 'expo-constants';
import { Platform } from 'react-native';

import { sendUsage } from '@/api/client';
import { getDb, kvGet, kvSet } from '@/db/database';

/**
 * Statistiques d'utilisation anonymes (annoncées dans la politique de confidentialité).
 *
 * Ce qui est compté : ouvertures de l'app, écrans ouverts (nom de route, jamais d'identifiant),
 * quelques actions (vente enregistrée, annulée, réglée, scan, export) et les erreurs de l'app
 * (type d'erreur seulement, jamais le message). Un total par jour et par nom, rien d'autre.
 *
 * Désactivable dans Plus → Confidentialité : plus rien n'est compté ni envoyé, et les compteurs
 * en attente sont effacés.
 */

const ENABLED_KEY = 'usage_stats_enabled';
const NAME = /^[A-Za-z0-9_:/[\]().-]{1,80}$/;
const MAX_DAYS = 30; // au-delà, les compteurs non envoyés sont abandonnés
let enabled: boolean | null = null;
let lastScreen = 'inconnu';
let sending = false;

function today(): string {
  return new Date().toISOString().slice(0, 10);
}

export async function isUsageEnabled(): Promise<boolean> {
  if (enabled === null) enabled = (await kvGet(ENABLED_KEY)) !== '0';
  return enabled;
}

export async function setUsageEnabled(on: boolean) {
  enabled = on;
  await kvSet(ENABLED_KEY, on ? '1' : '0');
  if (!on) await (await getDb()).runAsync('DELETE FROM usage_counts');
}

/** Ajoute 1 au compteur `name` du jour. Ne lève jamais d'erreur. */
export async function track(name: string) {
  try {
    if (!NAME.test(name) || !(await isUsageEnabled())) return;
    const db = await getDb();
    await db.runAsync(
      'INSERT INTO usage_counts (day, name, count) VALUES (?, ?, 1) ON CONFLICT(day, name) DO UPDATE SET count = count + 1',
      today(),
      name,
    );
  } catch {
    // Les statistiques ne doivent jamais gêner l'utilisation de l'app.
  }
}

/** Écran ouvert, à partir des segments de route d'expo-router (ex. ["(tabs)", "caisse"], ["product", "[id]"]). */
export function trackScreen(segments: string[]) {
  const route = segments.join('/') || 'accueil';
  if (route === lastScreen) return;
  lastScreen = route;
  void track(`ecran:${route}`.slice(0, 80));
}

/** Compte une erreur de l'app : écran et type d'erreur (TypeError…), jamais le message. */
export function trackError(error: unknown) {
  const type = error instanceof Error && /^[A-Za-z]{1,40}$/.test(error.name) ? error.name : 'Erreur';
  void track(`erreur:${lastScreen}:${type}`.slice(0, 80));
}

let handlerInstalled = false;

/** Compte les erreurs JavaScript non rattrapées, puis laisse le comportement normal s'appliquer. */
export function installErrorCounter() {
  if (handlerInstalled) return;
  handlerInstalled = true;
  const g = globalThis as unknown as {
    ErrorUtils?: { getGlobalHandler: () => (e: unknown, fatal?: boolean) => void; setGlobalHandler: (h: (e: unknown, fatal?: boolean) => void) => void };
  };
  const eu = g.ErrorUtils;
  if (!eu) return;
  const previous = eu.getGlobalHandler();
  eu.setGlobalHandler((e, fatal) => {
    trackError(e);
    previous(e, fatal);
  });
}

/**
 * Envoie les compteurs des jours terminés (le jour en cours continue de compter) et les efface
 * après accord du serveur. Hors ligne ou en erreur : nouvel essai au prochain passage.
 */
export async function flushUsage() {
  if (sending || !(await isUsageEnabled())) return;
  sending = true;
  try {
    const db = await getDb();
    const oldest = new Date(Date.now() - MAX_DAYS * 86400000).toISOString().slice(0, 10);
    await db.runAsync('DELETE FROM usage_counts WHERE day < ?', oldest);
    const day = today();
    const rows = await db.getAllAsync<{ day: string; name: string; count: number }>(
      'SELECT day, name, count FROM usage_counts WHERE day < ? ORDER BY day',
      day,
    );
    if (rows.length === 0) return;
    const days: Record<string, Record<string, number>> = {};
    for (const r of rows) (days[r.day] ??= {})[r.name] = r.count;
    await sendUsage({ platform: Platform.OS, app_version: Constants.expoConfig?.version ?? '0.0.0', days });
    await db.runAsync('DELETE FROM usage_counts WHERE day < ?', day);
  } catch {
    // Nouvel essai plus tard.
  } finally {
    sending = false;
  }
}
