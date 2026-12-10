import { Fragment, type ReactNode } from 'react';
import { Text, View } from 'react-native';

import { colors, font, fonts, radius } from '@/theme';

/**
 * Rendu Markdown minimal pour les textes juridiques servis par le serveur :
 * titres (#, ##), paragraphes, listes (- ), **gras**, tableaux à deux colonnes.
 * Volontairement simple : pas de dépendance, et un texte inconnu reste lisible tel quel.
 */
function inline(text: string, key: string): ReactNode[] {
  return text.split(/(\*\*[^*]+\*\*)/g).map((part, i) =>
    part.startsWith('**') && part.endsWith('**') ? (
      <Text key={`${key}-${i}`} style={{ fontFamily: fonts.semibold, color: colors.text }}>
        {part.slice(2, -2)}
      </Text>
    ) : (
      <Fragment key={`${key}-${i}`}>{part}</Fragment>
    ),
  );
}

const cells = (line: string) =>
  line
    .trim()
    .replace(/^\||\|$/g, '')
    .split('|')
    .map((c) => c.trim());

export function Markdown({ text }: { text: string }) {
  const blocks: ReactNode[] = [];
  const lines = text.split('\n');
  let i = 0;
  while (i < lines.length) {
    const line = lines[i];
    const k = `b${i}`;
    if (!line.trim()) {
      i++;
    } else if (line.startsWith('# ')) {
      blocks.push(<Text key={k} accessibilityRole="header" style={[font.h1, { color: colors.text }]}>{line.slice(2)}</Text>);
      i++;
    } else if (line.startsWith('## ')) {
      blocks.push(
        <Text key={k} accessibilityRole="header" style={[font.h2, { color: colors.text, marginTop: 12 }]}>
          {line.slice(3)}
        </Text>,
      );
      i++;
    } else if (line.trim().startsWith('|')) {
      const rows: string[][] = [];
      while (i < lines.length && lines[i].trim().startsWith('|')) {
        if (!/^\|?\s*-{3}/.test(lines[i].trim())) rows.push(cells(lines[i]));
        i++;
      }
      const [head, ...body] = rows;
      blocks.push(
        <View key={k} style={{ borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, overflow: 'hidden' }}>
          {body.map((r, j) => (
            <View key={j} style={{ padding: 12, gap: 2, borderTopWidth: j ? 1 : 0, borderTopColor: colors.border }}>
              <Text style={[font.small, { color: colors.textMuted }]}>{inline(r[0] ?? '', `${k}-${j}a`)}</Text>
              <Text style={[font.body, { color: colors.text }]}>{inline(r.slice(1).join(' · '), `${k}-${j}b`)}</Text>
            </View>
          ))}
          {head && body.length === 0 ? <Text style={[font.body, { color: colors.text, padding: 12 }]}>{head.join(' · ')}</Text> : null}
        </View>,
      );
    } else if (line.startsWith('- ')) {
      const items: string[] = [];
      while (i < lines.length && lines[i].startsWith('- ')) items.push(lines[i++].slice(2));
      blocks.push(
        <View key={k} style={{ gap: 6 }}>
          {items.map((it, j) => (
            <View key={j} style={{ flexDirection: 'row', gap: 8 }}>
              <Text style={[font.body, { color: colors.primaryText }]}>•</Text>
              <Text style={[font.body, { color: colors.text, flex: 1 }]}>{inline(it, `${k}-${j}`)}</Text>
            </View>
          ))}
        </View>,
      );
    } else {
      const para: string[] = [];
      while (i < lines.length && lines[i].trim() && !/^(#|- |\|)/.test(lines[i])) para.push(lines[i++]);
      blocks.push(
        <Text key={k} style={[font.body, { color: colors.text }]}>
          {inline(para.join('\n'), k)}
        </Text>,
      );
    }
  }
  return <View style={{ gap: 12 }}>{blocks}</View>;
}
