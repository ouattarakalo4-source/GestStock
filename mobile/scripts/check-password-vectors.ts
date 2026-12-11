/**
 * Vérifie que la règle de l'app donne les mêmes résultats que celle du serveur.
 *   npm run test:password
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

import { evaluatePassword, generatePassword, personalTokens } from '../src/lib/passwordStrength';

type Case = { password: string; personal: string[]; tokens: string[]; score: number; meetsMinimum: boolean; bits: number; problem: string | null; checks: Record<string, boolean> };
const { cases } = JSON.parse(readFileSync(join(__dirname, '../../shared/password-vectors.json'), 'utf8')) as { cases: Case[] };

let failures = 0;
for (const c of cases) {
  const tokens = personalTokens(...c.personal);
  const e = evaluatePassword(c.password, tokens);
  const diffs: string[] = [];
  if (JSON.stringify(tokens) !== JSON.stringify(c.tokens)) diffs.push(`tokens ${JSON.stringify(tokens)} ≠ ${JSON.stringify(c.tokens)}`);
  if (e.score !== c.score) diffs.push(`score ${e.score} ≠ ${c.score}`);
  if (e.meetsMinimum !== c.meetsMinimum) diffs.push(`meetsMinimum ${e.meetsMinimum} ≠ ${c.meetsMinimum}`);
  if (Math.abs(e.bits - c.bits) > 0.11) diffs.push(`bits ${e.bits} ≠ ${c.bits}`);
  if (e.problem !== c.problem) diffs.push(`problème « ${e.problem} » ≠ « ${c.problem} »`);
  if (JSON.stringify(e.checks) !== JSON.stringify(c.checks)) diffs.push(`checks ${JSON.stringify(e.checks)} ≠ ${JSON.stringify(c.checks)}`);
  if (diffs.length) {
    failures++;
    console.error(`✗ ${JSON.stringify(c.password)} : ${diffs.join(' ; ')}`);
  }
}

// Le générateur produit toujours un mot de passe accepté.
const rnd = (n: number) => Uint8Array.from({ length: n }, () => Math.floor(Math.random() * 256));
for (let i = 0; i < 500; i++) {
  const pw = generatePassword(rnd);
  const e = evaluatePassword(pw);
  if (pw.length !== 16 || !e.meetsMinimum || e.score < 3) {
    failures++;
    console.error(`✗ mot de passe généré refusé : ${pw}`);
    break;
  }
}

if (failures) {
  console.error(`${failures} écart(s) entre l'app et le serveur`);
  process.exit(1);
}
console.log(`✓ ${cases.length} cas identiques au serveur, générateur conforme`);
