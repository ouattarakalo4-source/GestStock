import * as SecureStore from 'expo-secure-store';

import { getApiUrl } from '@/lib/util';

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
  plan: { code: string; name: string; max_stores: number; max_users_per_store: number };
  stores: MeStore[];
  permissions: Record<string, string[]>;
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
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(`${getApiUrl()}/api/v1${path}`, {
      ...init,
      signal: controller.signal,
      headers: { 'Content-Type': 'application/json', ...(init.headers ?? {}) },
    });
  } catch {
    throw new NetworkError('Serveur injoignable');
  } finally {
    clearTimeout(timer);
  }
}

async function parse<T>(res: Response): Promise<T> {
  if (res.ok) return (await res.json()) as T;
  let message = `Erreur ${res.status}`;
  try {
    const body = await res.json();
    if (typeof body.detail === 'string') message = body.detail;
    else if (Array.isArray(body.detail) && body.detail[0]?.msg) message = body.detail[0].msg;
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
