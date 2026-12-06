import * as Crypto from 'expo-crypto';
import Constants from 'expo-constants';

export const uuid = (): string => Crypto.randomUUID();

export const nowIso = (): string => new Date().toISOString();

export const API_URL: string =
  process.env.EXPO_PUBLIC_API_URL ??
  ((Constants.expoConfig?.extra as { apiUrl?: string } | undefined)?.apiUrl ?? 'http://10.0.2.2:8000');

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
