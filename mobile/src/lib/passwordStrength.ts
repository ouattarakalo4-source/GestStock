/**
 * Solidité d'un mot de passe, calculée sur le téléphone (rien n'est envoyé à un service extérieur).
 *
 * Même règle que le serveur (`backend/app/services/password_policy.py`), qui refait la
 * vérification : les deux sont comparées sur `shared/password-vectors.json`
 * (`npm run test:password`). Toute modification doit être faite des deux côtés.
 *
 * Principe : estimer l'imprévisibilité (en bits) en retirant ce qui se devine vite (mots
 * courants, suites, répétitions, années, informations personnelles). Un mot de passe long et
 * imprévisible n'a pas besoin de majuscules ni de symboles.
 */
import { COMMON_PASSWORDS } from './commonPasswords';

export const MIN_LENGTH = 12;
export const MAX_LENGTH = 128;
export const PASSPHRASE_LENGTH = 16;
const MIN_SCORE = 2;

export const LEVELS = ['Très faible', 'Faible', 'Moyen', 'Fort', 'Très fort'] as const;
export type Level = (typeof LEVELS)[number];
const THRESHOLDS = [30, 45, 60, 80];

const LEET: Record<string, string> = { '0': 'o', '1': 'i', '3': 'e', '4': 'a', '5': 's', '7': 't', '@': 'a', $: 's', '!': 'i' };
const SEQUENCES = ['abcdefghijklmnopqrstuvwxyz', '0123456789', 'azertyuiop', 'qsdfghjklm', 'wxcvbn', 'qwertyuiop', 'asdfghjkl', 'zxcvbnm'];
const ALL_SEQUENCES = [...SEQUENCES, ...SEQUENCES.map((s) => [...s].reverse().join(''))];
const WORD_MIN = 5;
const WORD_MAX = 20;
const DIGITS = '0123456789';

let common: Set<string> | null = null;
function commonBases(): Set<string> {
  if (!common) common = new Set(COMMON_PASSWORDS.split('\n'));
  return common;
}

/** Minuscules, accents retirés (é → e), autres caractères gardés. */
export function normalize(text: string): string {
  return text.toLowerCase().normalize('NFKD').replace(/[̀-ͯ]/g, '');
}

/** Lettres a-z seulement, chiffres de substitution remplacés (p4ssw0rd → password). */
export function lettersOf(text: string): string {
  return Array.from(normalize(text), (c) => LEET[c] ?? c)
    .join('')
    .replace(/[^a-z]/g, '');
}

/** Base d'un mot de passe : sans les chiffres et symboles ajoutés au début et à la fin. */
export function baseOf(text: string): string {
  return lettersOf(normalize(text).replace(/^[^a-z]+|[^a-z]+$/g, ''));
}

const isLetter = (c: string) => c.toLowerCase() !== c.toUpperCase();

function sequenceRuns(chars: string[]): number[] {
  const runs: number[] = [];
  const n = chars.length;
  let i = 0;
  while (i < n - 2) {
    let found = 0;
    for (let length = n - i; length > 2; length--) {
      const chunk = chars.slice(i, i + length).join('');
      if (ALL_SEQUENCES.some((s) => s.includes(chunk))) {
        found = length;
        break;
      }
    }
    if (found) {
      runs.push(found);
      i += found;
    } else i += 1;
  }
  return runs;
}

function repeatRuns(norm: string): number[] {
  return Array.from(norm.matchAll(/(.)\1{2,}/gu), (m) => Array.from(m[0]).length);
}

function commonWords(letters: string): string[] {
  const set = commonBases();
  const words: string[] = [];
  const n = letters.length;
  let i = 0;
  while (i <= n - WORD_MIN) {
    let found = '';
    for (let length = Math.min(WORD_MAX, n - i); length >= WORD_MIN; length--) {
      const chunk = letters.slice(i, i + length);
      if (set.has(chunk)) {
        found = chunk;
        break;
      }
    }
    if (found) {
      words.push(found);
      i += found.length;
    } else i += 1;
  }
  return words;
}

/** Morceaux d'informations personnelles à ne pas retrouver dans le mot de passe. */
export function personalTokens(...values: (string | null | undefined)[]): string[] {
  const tokens = new Set<string>();
  for (const raw of values) {
    if (!raw) continue;
    const value = raw.trim();
    const digits = value.replace(/[^0-9]/g, '');
    if (digits.length >= 8 && digits.length >= value.replace(/[\s+().-]/g, '').length - 1) {
      tokens.add('#' + digits.slice(-8)); // téléphone : 8 derniers chiffres
      continue;
    }
    const local = value.includes('@') ? value.split('@', 1)[0] : value;
    for (const part of local.split(/[^0-9a-zA-ZÀ-ÿ]+/)) {
      const letters = lettersOf(part);
      if (letters.length >= 4) tokens.add(letters);
    }
    const whole = lettersOf(local);
    if (value.includes('@') && whole.length >= 4) tokens.add(whole);
  }
  return [...tokens].sort();
}

function containsPersonal(password: string, letters: string, tokens: string[]): boolean {
  const digits = password.replace(/[^0-9]/g, '');
  return tokens.some((t) => {
    if (t.startsWith('#')) {
      const phone = t.slice(1);
      for (let i = 0; i + 6 <= phone.length; i++) if (digits.includes(phone.slice(i, i + 6))) return true;
      return false;
    }
    return letters.includes(t);
  });
}

export interface PasswordChecks {
  length: boolean;
  upper: boolean;
  lower: boolean;
  digit: boolean;
  special: boolean;
  notCommon: boolean;
  notPersonal: boolean;
}

export interface PasswordEvaluation {
  length: number;
  /** 0 (Très faible) à 4 (Très fort) ; -1 quand le champ est vide. */
  score: number;
  level: Level | '';
  bits: number;
  checks: PasswordChecks;
  meetsMinimum: boolean;
  suggestions: string[];
  /** Première raison de refus (même texte que le serveur), ou null. */
  problem: string | null;
}

export function evaluatePassword(password: string, personal: string[] = []): PasswordEvaluation {
  const chars = Array.from(password);
  const length = chars.length;
  if (length === 0) {
    return {
      length: 0,
      score: -1,
      level: '',
      bits: 0,
      checks: { length: false, upper: false, lower: false, digit: false, special: false, notCommon: true, notPersonal: true },
      meetsMinimum: false,
      suggestions: [],
      problem: null,
    };
  }
  const lower = chars.some((c) => isLetter(c) && c === c.toLowerCase());
  const upper = chars.some((c) => isLetter(c) && c === c.toUpperCase());
  const digit = chars.some((c) => DIGITS.includes(c));
  const special = chars.some((c) => !isLetter(c) && !DIGITS.includes(c));
  const classes = [lower, upper, digit, special].filter(Boolean).length;

  const norm = normalize(password);
  const letters = lettersOf(password);
  const base = baseOf(password);
  const isCommon = base.length >= 4 && commonBases().has(base);
  const wholeRepeat = /^(.+?)\1+$/u.exec(norm);
  const personalHit = containsPersonal(password, letters, personal);

  const seq = sequenceRuns(Array.from(norm));
  const rep = repeatRuns(norm);
  const words = commonWords(letters);
  const years = (norm.match(/(19|20)[0-9][0-9]/g) ?? []).length;

  const penalty =
    seq.reduce((a, r) => a + r - 2, 0) + rep.reduce((a, r) => a + r - 2, 0) + words.reduce((a, w) => a + w.length - 2, 0) + 2 * years;
  let effective = length - penalty;
  if (wholeRepeat) effective = Math.min(effective, Array.from(wholeRepeat[1]).length + 1);
  const pool = (lower ? 26 : 0) + (upper ? 26 : 0) + (digit ? 10 : 0) + (special ? 33 : 0);
  const bits = Math.max(0, effective) * Math.log2(Math.max(pool, 2));

  const rawScore = THRESHOLDS.filter((t) => bits >= t).length;
  let score = rawScore;
  if (isCommon || personalHit) score = 0;
  else if (length < MIN_LENGTH || (classes < 3 && length < PASSPHRASE_LENGTH)) score = Math.min(score, 1);

  const checks: PasswordChecks = {
    length: length >= MIN_LENGTH,
    upper,
    lower,
    digit,
    special,
    notCommon: !isCommon,
    notPersonal: !personalHit,
  };

  let problem: string | null = null;
  if (length < MIN_LENGTH) problem = `Mot de passe trop court : ${MIN_LENGTH} caractères minimum.`;
  else if (length > MAX_LENGTH) problem = `Mot de passe trop long : ${MAX_LENGTH} caractères maximum.`;
  else if (isCommon) problem = 'Ce mot de passe est trop courant. Choisissez-en un autre.';
  else if (personalHit)
    problem = 'Le mot de passe ne doit pas contenir votre nom, votre téléphone, votre e-mail ou le nom de votre boutique.';
  else if (rawScore < MIN_SCORE)
    problem = 'Mot de passe trop facile à deviner. Allongez-le ou évitez les suites, répétitions et mots courants.';
  else if (classes < 3 && length < PASSPHRASE_LENGTH)
    problem = 'Ajoutez des majuscules, des chiffres ou des symboles, ou allongez le mot de passe à 16 caractères.';

  const suggestions: string[] = [];
  if (isCommon) suggestions.push('Ce mot de passe fait partie des plus utilisés : choisissez autre chose.');
  if (personalHit) suggestions.push('N’utilisez pas votre nom, votre téléphone, votre e-mail ou le nom de votre boutique.');
  if (length < MIN_LENGTH) suggestions.push(`Ajoutez des caractères : ${MIN_LENGTH} au minimum, 16 ou plus c’est mieux.`);
  if (seq.length) suggestions.push('Évitez les suites comme « 1234 », « abcd » ou « azerty ».');
  if (rep.length || wholeRepeat) suggestions.push('Évitez les répétitions comme « aaa » ou « abcabc ».');
  if (years) suggestions.push('Évitez les années et les dates : elles se devinent vite.');
  if (words.length && !isCommon) suggestions.push('Un mot courant se devine vite : associez plusieurs mots sans rapport entre eux.');
  if (classes < 3 && length < PASSPHRASE_LENGTH && length >= MIN_LENGTH)
    suggestions.push('Ajoutez majuscules, chiffres ou symboles, ou allongez-le à 16 caractères.');
  if (!suggestions.length && score === 2) suggestions.push('Correct. Quelques caractères de plus le rendront plus solide.');

  return {
    length,
    score,
    level: LEVELS[score],
    bits: Math.round(bits * 10) / 10,
    checks,
    meetsMinimum: problem === null,
    suggestions: suggestions.slice(0, 3),
    problem,
  };
}

/**
 * Mot de passe aléatoire de 16 caractères (générateur sûr du système) : majuscules, minuscules,
 * chiffres et symboles, sans caractères faciles à confondre (O/0, l/1/I) ni guillemets.
 * `randomBytes` vient d'expo-crypto dans l'app (injecté pour rester testable hors de l'app).
 */
export function generatePassword(randomBytes: (n: number) => Uint8Array, length = 16): string {
  const sets = ['ABCDEFGHJKLMNPQRSTUVWXYZ', 'abcdefghijkmnopqrstuvwxyz', '23456789', '!#$%&*+-=?@'];
  const all = sets.join('');
  // Tirage sans biais : on rejette les octets au-delà du plus grand multiple de la taille de l'alphabet.
  const pick = (alphabet: string): string => {
    const limit = 256 - (256 % alphabet.length);
    for (;;) {
      const b = randomBytes(1)[0];
      if (b < limit) return alphabet[b % alphabet.length];
    }
  };
  const index = (n: number): number => {
    const limit = 256 - (256 % n);
    for (;;) {
      const b = randomBytes(1)[0];
      if (b < limit) return b % n;
    }
  };
  for (;;) {
    const chars = [...sets.map(pick), ...Array.from({ length: length - sets.length }, () => pick(all))];
    for (let i = chars.length - 1; i > 0; i--) {
      const j = index(i + 1);
      [chars[i], chars[j]] = [chars[j], chars[i]];
    }
    const pw = chars.join('');
    if (evaluatePassword(pw).score >= 3) return pw;
  }
}
