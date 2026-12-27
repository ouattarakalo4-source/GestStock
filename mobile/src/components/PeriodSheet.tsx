import { Ionicons } from '@expo/vector-icons';
import { useEffect, useState } from 'react';
import { Modal, Pressable, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { colors, fonts, radius, spacing } from '@/theme';

import { Button, IconButton, Row, T } from './ui';

const MONTHS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre'];
const WEEK = ['L', 'M', 'M', 'J', 'V', 'S', 'D'];

const startOfDay = (d: Date) => new Date(d.getFullYear(), d.getMonth(), d.getDate());
const same = (a: Date | null, b: Date | null) => !!a && !!b && a.getTime() === b.getTime();
export const formatDay = (d: Date) => `${String(d.getDate()).padStart(2, '0')}/${String(d.getMonth() + 1).padStart(2, '0')}/${d.getFullYear()}`;

/**
 * Feuille « Période personnalisée » : on touche le premier jour, puis le dernier.
 * Rend `from` (inclus) et `to` (inclus) à minuit, heure locale.
 */
export function PeriodSheet({
  visible,
  initial,
  onClose,
  onApply,
}: {
  visible: boolean;
  initial?: { from: Date; to: Date } | null;
  onClose: () => void;
  onApply: (from: Date, to: Date) => void;
}) {
  const insets = useSafeAreaInsets();
  const today = startOfDay(new Date());
  const [month, setMonth] = useState(new Date(today.getFullYear(), today.getMonth(), 1));
  const [from, setFrom] = useState<Date | null>(initial?.from ?? null);
  const [to, setTo] = useState<Date | null>(initial?.to ?? null);

  useEffect(() => {
    if (visible) {
      setFrom(initial?.from ?? null);
      setTo(initial?.to ?? null);
      const ref = initial?.to ?? today;
      setMonth(new Date(ref.getFullYear(), ref.getMonth(), 1));
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [visible]);

  const pick = (d: Date) => {
    if (!from || to) {
      setFrom(d);
      setTo(null);
    } else if (d < from) {
      setTo(from);
      setFrom(d);
    } else setTo(d);
  };

  const first = month.getDay() === 0 ? 6 : month.getDay() - 1; // lundi en premier
  const count = new Date(month.getFullYear(), month.getMonth() + 1, 0).getDate();
  const cells: (Date | null)[] = [...Array(first).fill(null), ...Array.from({ length: count }, (_, i) => new Date(month.getFullYear(), month.getMonth(), i + 1))];
  while (cells.length % 7) cells.push(null);
  const end = to ?? from;

  return (
    <Modal visible={visible} transparent animationType="slide" onRequestClose={onClose}>
      <Pressable style={{ flex: 1, backgroundColor: 'rgba(4,8,18,0.62)' }} onPress={onClose} accessibilityLabel="Fermer" />
      <View style={{ backgroundColor: colors.surface, borderTopLeftRadius: radius.sheet, borderTopRightRadius: radius.sheet, padding: spacing.page, paddingTop: 10, paddingBottom: Math.max(insets.bottom, 16) + 16, gap: spacing.lg }}>
        <View style={{ alignSelf: 'center', width: 32, height: 4, borderRadius: 2, backgroundColor: colors.textDisabled }} />
        <Row style={{ justifyContent: 'space-between' }}>
          <T variant="h2">Période personnalisée</T>
          <IconButton icon="close" label="Fermer" onPress={onClose} />
        </Row>
        <Row style={{ gap: spacing.md }}>
          {[['Du', from], ['Au', end]].map(([label, d]) => (
            <View key={label as string} style={{ flex: 1, gap: 6 }}>
              <T variant="label" muted>
                {label as string}
              </T>
              <View style={{ height: 52, borderRadius: radius.md, borderWidth: 1, borderColor: colors.borderStrong, paddingHorizontal: 14, flexDirection: 'row', alignItems: 'center', gap: 10 }}>
                <Ionicons name="calendar-outline" size={20} color={colors.textMuted} />
                <T color={d ? colors.text : colors.textMuted}>{d ? formatDay(d as Date) : 'jj/mm/aaaa'}</T>
              </View>
            </View>
          ))}
        </Row>
        <Row style={{ justifyContent: 'space-between' }}>
          <IconButton icon="chevron-back" label="Mois précédent" onPress={() => setMonth(new Date(month.getFullYear(), month.getMonth() - 1, 1))} />
          <T variant="section">
            {MONTHS[month.getMonth()]} {month.getFullYear()}
          </T>
          <IconButton icon="chevron-forward" label="Mois suivant" onPress={() => setMonth(new Date(month.getFullYear(), month.getMonth() + 1, 1))} />
        </Row>
        <View style={{ flexDirection: 'row', flexWrap: 'wrap' }}>
          {WEEK.map((w, i) => (
            <Text key={i} style={{ width: `${100 / 7}%`, textAlign: 'center', fontFamily: fonts.semibold, fontSize: 12, color: colors.textMuted, marginBottom: 6 }}>
              {w}
            </Text>
          ))}
          {cells.map((d, i) => {
            if (!d) return <View key={i} style={{ width: `${100 / 7}%`, height: 40 }} />;
            const future = d > today;
            const edge = same(d, from) || same(d, end);
            const inside = !!from && !!end && d > from && d < end;
            return (
              <Pressable
                key={i}
                disabled={future}
                onPress={() => pick(d)}
                accessibilityLabel={formatDay(d)}
                accessibilityState={{ selected: edge || inside, disabled: future }}
                style={{ width: `${100 / 7}%`, height: 40, padding: 2 }}
              >
                <View style={{ flex: 1, borderRadius: edge ? 20 : 8, alignItems: 'center', justifyContent: 'center', backgroundColor: edge ? colors.primary : inside ? colors.primarySoft : 'transparent' }}>
                  <Text style={{ fontFamily: edge || inside ? fonts.bold : fonts.medium, fontSize: 14, color: future ? colors.textDisabled : edge ? colors.onPrimary : inside ? colors.primaryText : colors.text }}>
                    {d.getDate()}
                  </Text>
                </View>
              </Pressable>
            );
          })}
        </View>
        <Row style={{ gap: spacing.md }}>
          <Button title="Effacer" kind="ghost" style={{ flex: 1 }} onPress={() => { setFrom(null); setTo(null); }} />
          <Button title="Appliquer" style={{ flex: 1 }} disabled={!from} onPress={() => from && onApply(from, end ?? from)} />
        </Row>
      </View>
    </Modal>
  );
}
