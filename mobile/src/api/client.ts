import * as SecureStore from 'expo-secure-store';

import { getApiUrl, IS_TEST_BUILD } from '@/lib/util';

// Les jetons ne sont jamais stockés en clair dans SQLite : uniquement dans SecureStore.
const ACCESS = 'geststock.access_token';
const REFRESH = 'geststock.refresh_token';

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

/** Erreur réseau (pas de connexion, serveur injoignable) : l'opération sera retentée. */
export class NetworkError extends Error {}

export interface Tokens {
  access_token: string;
  refresh_token: string;
}

export interface MeStore {
  id: string;
  name: string;
  address: string | null;
  activity_category: string | null;
  role: 'OWNER' | 'MANAGER' | 'CASHIER';
}

export interface Me {
  user: { id: string; display_name: string; email: string | null; phone: string | null };
  organization_id: string;
  organization_name: string;
  plan: { code: string; name: string; max_stores: number; max_users_per_store: number; features?: Record<string, unknown> };
  stores: MeStore[];
  permissions: Record<string, string[]>;
  is_owner?: boolean;
  /** Absent sur un serveur plus ancien : l'app reste compatible. */
  privacy?: { policy_version: string; accepted_policy_version: string | null; deletion_scheduled_for: string | null };
}

export async function saveTokens(t: Tokens) {
  await SecureStore.setItemAsync(ACCESS, t.access_token);
  await SecureStore.setItemAsync(REFRESH, t.refresh_token);
}

export async function clearTokens() {
  await SecureStore.deleteItemAsync(ACCESS);
  await SecureStore.deleteItemAsync(REFRESH);
}

export async function hasSession(): Promise<boolean> {
  return !!(await SecureStore.getItemAsync(REFRESH));
}

let onSessionExpired: (() => void) | null = null;
export function setSessionExpiredHandler(fn: () => void) {
  onSessionExpired = fn;
}

async function rawFetch(path: string, init: RequestInit, timeoutMs = 15000): Promise<Response> {
  // Version publiée : jamais d'échange en clair (mots de passe, jetons). Le HTTP n'est permis que
  // dans les versions de test, pour joindre le serveur du PC sur le Wi-Fi.
  if (!IS_TEST_BUILD && !getApiUrl().startsWith('https://')) {
    throw new Error('Connexion non sécurisée refusée : l’adresse du serveur doit commencer par https://');
  }
  try {
    return await fetch(`${getApiUrl()}/api/v1${path}`, {
      ...init,
      // Délai maximal sans minuterie à gérer : rejette avec TimeoutError (pas AbortError).
      signal: AbortSignal.timeout(timeoutMs),
      headers: { 'Content-Type': 'application/json', ...(init.headers ?? {}) },
    });
  } catch (err) {
    // Message simple pour l'écran ; la cause d'origine (délai, réseau coupé…) reste attachée pour le diagnostic.
    throw new NetworkError('Serveur injoignable', { cause: err });
  }
}

async function parse<T>(res: Response): Promise<T> {
  if (res.ok) return (res.status === 204 ? undefined : await res.json()) as T;
  let message = `Erreur ${res.status}`;
  try {
    const body = await res.json();
    if (typeof body.detail === 'string') message = body.detail;
    else if (Array.isArray(body.detail) && body.detail[0]?.msg) message = String(body.detail[0].msg).replace(/^Value error, /, '');
  } catch {
    /* corps non JSON */
  }
  throw new ApiError(res.status, message);
}

let refreshing: Promise<boolean> | null = null;

async function refreshTokens(): Promise<boolean> {
  if (!refreshing) {
    refreshing = (async () => {
      const refresh = await SecureStore.getItemAsync(REFRESH);
      if (!refresh) return false;
      const res = await rawFetch('/auth/refresh', { method: 'POST', body: JSON.stringify({ refresh_token: refresh }) });
      if (res.status === 401) return false;
      await saveTokens(await parse<Tokens>(res));
      return true;
    })().finally(() => {
      refreshing = null;
    });
  }
  return refreshing;
}

/** Requête authentifiée, avec renouvellement automatique du jeton d'accès. */
export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const send = async () => {
    const token = await SecureStore.getItemAsync(ACCESS);
    return rawFetch(path, { ...init, headers: { ...(init.headers ?? {}), Authorization: `Bearer ${token}` } });
  };
  let res = await send();
  if (res.status === 401) {
    const ok = await refreshTokens();
    if (!ok) {
      onSessionExpired?.();
      throw new ApiError(401, 'Session expirée, reconnectez-vous');
    }
    res = await send();
  }
  return parse<T>(res);
}

export async function login(identifier: string, password: string): Promise<void> {
  const res = await rawFetch('/auth/login', { method: 'POST', body: JSON.stringify({ identifier, password }) });
  await saveTokens(await parse<Tokens>(res));
}

export interface RegisterInput {
  display_name: string;
  email?: string;
  phone?: string;
  password: string;
  organization_name: string;
  store_name: string;
  store_activity?: string;
  /** Version de la politique de confidentialité acceptée (case cochée à l'inscription). */
  accept_policy_version?: string;
}

export async function register(input: RegisterInput): Promise<void> {
  const res = await rawFetch('/auth/register', { method: 'POST', body: JSON.stringify(input) });
  await saveTokens(await parse<Tokens>(res));
}

export const fetchMe = () => api<Me>('/auth/me');

export const createStore = (data: { name: string; address?: string; activity_category?: string }) =>
  api<MeStore>('/stores', { method: 'POST', body: JSON.stringify(data) });

// --------------------------------------------------------------------------- //
// Mot de passe oublié : code à 6 chiffres par SMS ou e-mail (en ligne uniquement)
// --------------------------------------------------------------------------- //

export type ResetChannel = 'sms' | 'email';

/** Demande un code. Réponse identique que le compte existe ou non. */
export async function requestResetCode(identifier: string, channel: ResetChannel): Promise<string> {
  const res = await rawFetch('/auth/password/forgot', { method: 'POST', body: JSON.stringify({ identifier, channel }) });
  return (await parse<{ message: string }>(res)).message;
}

/** Vérifie le code ; rend un jeton à usage unique pour choisir le nouveau mot de passe. */
export async function verifyResetCode(identifier: string, code: string): Promise<string> {
  const res = await rawFetch('/auth/password/verify', { method: 'POST', body: JSON.stringify({ identifier, code }) });
  return (await parse<{ reset_token: string }>(res)).reset_token;
}

/** Enregistre le nouveau mot de passe et ouvre une session (les autres sessions sont fermées). */
export async function resetPassword(resetToken: string, newPassword: string): Promise<void> {
  const res = await rawFetch('/auth/password/reset', {
    method: 'POST',
    body: JSON.stringify({ reset_token: resetToken, new_password: newPassword }),
  });
  await saveTokens(await parse<Tokens>(res));
}

/* ------------------------------------------------------------------ équipe */

export interface Member {
  user_id: string;
  display_name: string;
  role: 'OWNER' | 'MANAGER' | 'CASHIER';
  email: string | null;
  phone: string | null;
  is_active: boolean;
  joined_at: string | null;
}

export interface MemberInput {
  display_name: string;
  email?: string;
  phone?: string;
  password: string;
  role: 'MANAGER' | 'CASHIER';
}

/** Gestion de l'équipe : en ligne uniquement (le serveur contrôle le forfait et coupe les sessions). */
export const listMembers = (storeId: string) => api<Member[]>(`/stores/${storeId}/members`);

export const addMember = (storeId: string, input: MemberInput) =>
  api<Member>(`/stores/${storeId}/members`, { method: 'POST', body: JSON.stringify(input) });

export const updateMember = (storeId: string, userId: string, patch: { role?: 'MANAGER' | 'CASHIER'; is_active?: boolean }) =>
  api<Member>(`/stores/${storeId}/members/${userId}`, { method: 'PATCH', body: JSON.stringify(patch) });

/* ------------------------------------------------------------------ mon compte (T28) */

export interface Retention {
  policy_version: string;
  account_deletion_grace_days: number;
  audit_log_days: number;
  login_attempts_hours: number;
  verification_codes_hours: number;
}

export type ContactChannel = 'sms' | 'email';

export const getRetention = () => api<Retention>('/legal/retention');

export const updateProfile = (display_name: string) =>
  api<Me['user']>('/account', { method: 'PATCH', body: JSON.stringify({ display_name }) });

/** Envoie un code à la nouvelle adresse ; rien ne change avant confirmContactChange. */
export const requestContactChange = (channel: ContactChannel, value: string) =>
  api<{ message: string }>('/account/contact', { method: 'POST', body: JSON.stringify({ channel, value }) });

export const confirmContactChange = (code: string) =>
  api<Me['user']>('/account/contact/confirm', { method: 'POST', body: JSON.stringify({ code }) });

/** Change le mot de passe : les autres téléphones sont déconnectés, celui-ci garde sa session. */
export async function changePassword(current_password: string, new_password: string): Promise<void> {
  const tokens = await api<Tokens>('/account/password', { method: 'POST', body: JSON.stringify({ current_password, new_password }) });
  await saveTokens(tokens);
}

/** Export JSON de toutes les données (texte brut, à enregistrer dans un fichier). */
export async function exportAccountData(): Promise<string> {
  const data = await api<unknown>('/account/export');
  return JSON.stringify(data, null, 2);
}

export const deleteAccount = (password: string, confirm_name?: string) =>
  api<{ status: 'deleted' | 'scheduled'; deletion_scheduled_for: string | null }>('/account/delete', {
    method: 'POST',
    body: JSON.stringify({ password, confirm_name }),
  });

export const cancelAccountDeletion = () => api<void>('/account/delete/cancel', { method: 'POST' });

/* ------------------------------------------------------------------ politique de confidentialité (T44) */

export interface PrivacyPolicy {
  version: string;
  effective_date: string;
  markdown: string;
}

/** Sans authentification : lisible avant l'inscription. */
export async function getPrivacyPolicy(): Promise<PrivacyPolicy> {
  return parse<PrivacyPolicy>(await rawFetch('/legal/privacy', { method: 'GET' }));
}

/** Compteurs anonymes d'utilisation : {"2026-12-10": {"ecran:caisse": 4}} (aucun identifiant). */
export const sendUsage = (body: { platform: string; app_version: string; days: Record<string, Record<string, number>> }) =>
  api<void>('/usage', { method: 'POST', body: JSON.stringify(body) });

export const acceptPrivacyPolicy = (version: string) =>
  api<void>('/account/policy', { method: 'POST', body: JSON.stringify({ version }) });

/* ------------------------------------------------------------------ rapports (T24, T25, T35) */

export type ReportPeriod = 'week' | 'month';

export interface PeriodReport {
  store_name: string;
  period: ReportPeriod;
  label: string;
  period_from: string;
  period_to: string;
  generated_at: string;
  sales_count: number;
  sales_amount: number;
  paid_amount: number;
  unpaid_amount: number;
  average_basket: number;
  items_sold: number;
  cancelled_count: number;
  cancelled_amount: number;
  previous_sales_count: number;
  previous_sales_amount: number;
  evolution_amount_pct: number | null;
  evolution_count_pct: number | null;
  days: { day: string; label: string; count: number; amount: number }[];
  payment_methods: { method: string | null; label: string; count: number; amount: number }[];
  sellers: { name: string; count: number; amount: number }[];
  top_products: { rank: number; name: string; quantity: number; amount: number; share: number }[];
  movements: { type: string; label: string; count: number; quantity: number }[];
  products_count: number;
  out_of_stock_count: number;
  low_stock_count: number;
  stock_value_purchase: number;
  stock_value_sale: number;
}

export const fetchPeriodReport = (storeId: string, period: ReportPeriod, date: string) =>
  api<PeriodReport>(`/stores/${storeId}/reports/period?period=${period}&date=${date}`);

export interface AuditEntry {
  id: string;
  created_at: string;
  actor: string;
  action: string;
  label: string;
  detail: string;
}

export type AuditCategory = 'ventes' | 'stock' | 'equipe' | 'compte';

export const fetchAuditPage = (storeId: string, category: AuditCategory | null, before: string | null) => {
  const q = new URLSearchParams({ limit: '40' });
  if (category) q.set('category', category);
  if (before) q.set('before', before);
  return api<{ items: AuditEntry[]; next_before: string | null }>(`/stores/${storeId}/audit?${q.toString()}`);
};

/** URL et en-tête d'authentification à jour pour télécharger un fichier (export PDF / Excel). */
export async function authorizedDownload(path: string): Promise<{ url: string; headers: Record<string, string> }> {
  // Un appel léger renouvelle le jeton d'accès s'il a expiré.
  await api<Me>('/auth/me');
  const token = await SecureStore.getItemAsync(ACCESS);
  return { url: `${getApiUrl()}/api/v1${path}`, headers: { Authorization: `Bearer ${token}` } };
}
