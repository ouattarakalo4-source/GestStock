import * as Crypto from 'expo-crypto';
import Constants from 'expo-constants';
import * as SecureStore from 'expo-secure-store';

export const uuid = (): string => Crypto.randomUUID();

export const nowIso = (): string => new Date().toISOString();

const extra = (Constants.expoConfig?.extra ?? {}) as { apiUrl?: string; variant?: string };

/** Adresse du serveur fixée au moment de la construction de l'app. */
export const DEFAULT_API_URL: string = process.env.EXPO_PUBLIC_API_URL ?? extra.apiUrl ?? 'http://10.0.2.2:8000';

/** Version de développement ou APK de test : l'adresse du serveur peut être changée depuis l'app. */
export const IS_TEST_BUILD: boolean = __DEV__ || extra.variant === 'preview';

const API_URL_KEY = 'api_url_override';
let apiUrl = DEFAULT_API_URL;
if (IS_TEST_BUILD) {
  try {
    apiUrl = SecureStore.getItem(API_URL_KEY) ?? DEFAULT_API_URL;
  } catch {
    apiUrl = DEFAULT_API_URL;
  }
}

export const getApiUrl = (): string => apiUrl;

/** Enregistre une autre adresse (APK de test seulement) ; null revient à l'adresse d'origine. */
export async function setApiUrl(url: string | null): Promise<void> {
  if (!IS_TEST_BUILD) return;
  if (url && url !== DEFAULT_API_URL) {
    await SecureStore.setItemAsync(API_URL_KEY, url);
    apiUrl = url;
  } else {
    await SecureStore.deleteItemAsync(API_URL_KEY);
    apiUrl = DEFAULT_API_URL;
  }
}

/** "192.168.1.76" -> "http://192.168.1.76:8000" ; renvoie null si la saisie n'est pas une adresse. */
export function normalizeApiUrl(input: string): string | null {
  let v = input.trim().replace(/\/+$/, '');
  if (!v) return null;
  if (!/^https?:\/\//i.test(v)) v = `http://${v}`;
  const m = v.match(/^(https?):\/\/([^/:\s]+)(:\d{1,5})?$/i);
  if (!m) return null;
  const port = m[3] ?? (m[1].toLowerCase() === 'http' && /^[\d.]+$/.test(m[2]) ? ':8000' : '');
  return `${m[1].toLowerCase()}://${m[2]}${port}`;
}

const fcfa = new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 0 });

/** 12500 -> "12 500 FCFA" */
export function formatFCFA(amount: number): string {
  return `${fcfa.format(Math.round(amount)).replace(/ | /g, ' ')} FCFA`;
}

export function formatDateTime(iso: string): string {
  const d = new Date(iso);
  const p = (n: number) => String(n).padStart(2, '0');
  return `${p(d.getDate())}/${p(d.getMonth() + 1)}/${d.getFullYear()} ${p(d.getHours())}:${p(d.getMinutes())}`;
}

/** Début du jour local en ISO (UTC), pour filtrer les ventes du jour. */
export function startOfDayIso(offsetDays = 0): string {
  const d = new Date();
  d.setHours(0, 0, 0, 0);
  d.setDate(d.getDate() + offsetDays);
  return d.toISOString();
}

/** Convertit une saisie utilisateur ("12 500") en entier FCFA. */
export function parseAmount(input: string): number {
  const n = parseInt(input.replace(/[^\d]/g, ''), 10);
  return Number.isFinite(n) ? n : 0;
}

export const PAYMENT_METHODS = [
  { value: 'CASH', label: 'Espèces' },
  { value: 'WAVE', label: 'Wave' },
  { value: 'ORANGE_MONEY', label: 'Orange Money' },
  { value: 'MTN_MOMO', label: 'MTN MoMo' },
  { value: 'MOOV_MONEY', label: 'Moov Money' },
  { value: 'TRANSFER', label: 'Virement' },
  { value: 'OTHER', label: 'Autre' },
] as const;

export type PaymentMethod = (typeof PAYMENT_METHODS)[number]['value'];

export const paymentLabel = (m: string | null): string =>
  PAYMENT_METHODS.find((p) => p.value === m)?.label ?? '—';
