import { Ionicons } from '@expo/vector-icons';
import { useEffect, type ComponentProps, type ReactNode, type Ref } from 'react';
import {
  AccessibilityInfo,
  ActivityIndicator,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
  type StyleProp,
  type TextInputInstance,
  type TextInputProps,
  type ViewStyle,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { colors, font, fonts, radius, spacing, tints, toneColor, type Tone } from '@/theme';

export type IconName = ComponentProps<typeof Ionicons>['name'];

/* ------------------------------------------------------------------ écran */

export function Screen({
  children,
  scroll = true,
  padded = true,
  edges = ['top'],
  bottomInset = 48,
}: {
  children: ReactNode;
  scroll?: boolean;
  padded?: boolean;
  edges?: ('top' | 'bottom')[];
  bottomInset?: number;
}) {
  const inner = padded ? { paddingHorizontal: spacing.page, paddingTop: spacing.sm, gap: spacing.lg } : undefined;
  return (
    <SafeAreaView style={styles.screen} edges={edges}>
      {scroll ? (
        <ScrollView contentContainerStyle={[inner, { paddingBottom: bottomInset }]} keyboardShouldPersistTaps="handled">
          {children}
        </ScrollView>
      ) : (
        <View style={[{ flex: 1 }, inner]}>{children}</View>
      )}
    </SafeAreaView>
  );
}

export function Title({ children, right }: { children: ReactNode; right?: ReactNode }) {
  return (
    <View style={styles.titleRow}>
      <Text style={[font.h1, { color: colors.text, flex: 1 }]} accessibilityRole="header">
        {children}
      </Text>
      {right}
    </View>
  );
}

/** Titre de section (Manrope 18) avec une action à droite, par exemple « Tout voir ». */
export function SectionTitle({ children, right }: { children: ReactNode; right?: ReactNode }) {
  return (
    <View style={[styles.titleRow, { marginBottom: 0 }]}>
      <Text style={[font.section, { color: colors.text, flex: 1 }]} accessibilityRole="header">
        {children}
      </Text>
      {right}
    </View>
  );
}

export function T({
  children,
  variant = 'body',
  muted,
  color,
  style,
  numberOfLines,
  onPress,
  selectable,
}: {
  children: ReactNode;
  onPress?: () => void;
  /** Texte copiable (appui long). */
  selectable?: boolean;
  variant?: keyof typeof font;
  muted?: boolean;
  color?: string;
  style?: object;
  numberOfLines?: number;
}) {
  return (
    <Text
      numberOfLines={numberOfLines}
      onPress={onPress}
      selectable={selectable}
      suppressHighlighting
      style={[font[variant], { color: color ?? (muted ? colors.textMuted : colors.text) }, style]}
    >
      {children}
    </Text>
  );
}

/** Lien texte émeraude (cible tactile de 44 px). */
export function LinkText({ children, onPress }: { children: ReactNode; onPress: () => void }) {
  return (
    <Pressable accessibilityRole="link" onPress={onPress} hitSlop={12} style={{ minHeight: 44, justifyContent: 'center' }}>
      <Text style={[font.label, { color: colors.primaryText, fontSize: 14 }]}>{children}</Text>
    </Pressable>
  );
}

/** Montant en Manrope, chiffres tabulaires, « FCFA » en Inter plus petit. */
export function Amount({
  value,
  size = 'md',
  color = colors.text,
  strike,
}: {
  value: number;
  size?: 'sm' | 'md' | 'xl';
  color?: string;
  strike?: boolean;
}) {
  const base = size === 'xl' ? font.amountXL : size === 'sm' ? { ...font.amount, fontSize: 16, lineHeight: 20 } : font.amount;
  const unit = size === 'xl' ? 16 : size === 'sm' ? 11 : 12;
  const digits = new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 0 }).format(Math.round(value)).replace(/\s/g, ' ');
  return (
    <Text accessibilityLabel={`${digits} francs CFA`} style={{ flexShrink: 0 }}>
      <Text style={[base, { color }, strike && { textDecorationLine: 'line-through' }]}>{digits}</Text>
      <Text style={{ fontFamily: fonts.semibold, fontSize: unit, color: colors.textMuted }}> FCFA</Text>
    </Text>
  );
}

/* ------------------------------------------------------------------ conteneurs */

export function Card({ children, style, onPress }: { children: ReactNode; style?: StyleProp<ViewStyle>; onPress?: () => void }) {
  if (onPress) {
    return (
      <Pressable onPress={onPress} style={({ pressed }) => [styles.card, pressed && { backgroundColor: colors.surfaceAlt }, style]}>
        {children}
      </Pressable>
    );
  }
  return <View style={[styles.card, style]}>{children}</View>;
}

/** Liste groupée : lignes dans une seule carte, séparées par un filet. */
export function Group({ children, style }: { children: ReactNode[]; style?: StyleProp<ViewStyle> }) {
  const items = children.filter(Boolean);
  return (
    <View style={[styles.group, style]}>
      {items.map((c, i) => (
        <View key={i} style={i ? { borderTopWidth: 1, borderTopColor: colors.border } : undefined}>
          {c}
        </View>
      ))}
    </View>
  );
}

export function Row({ children, style }: { children: ReactNode; style?: StyleProp<ViewStyle> }) {
  return <View style={[{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm }, style]}>{children}</View>;
}

/** Vignette carrée avec icône (image produit absente). */
export function Thumb({ icon = 'cube-outline', size = 48, tone }: { icon?: IconName; size?: number; tone?: Tone | 'brand' }) {
  const bg = tone === 'brand' ? colors.primarySoft : tone ? tints[tone] : colors.surfaceAlt;
  const fg = tone === 'brand' ? colors.primaryText : tone ? toneColor[tone] : colors.textMuted;
  return (
    <View style={{ width: size, height: size, borderRadius: size >= 48 ? 12 : 10, backgroundColor: bg, alignItems: 'center', justifyContent: 'center' }}>
      <Ionicons name={icon} size={Math.round(size * 0.46)} color={fg} />
    </View>
  );
}

/* ------------------------------------------------------------------ actions */

type ButtonKind = 'primary' | 'secondary' | 'danger' | 'ghost' | 'text';

export function Button({
  title,
  onPress,
  kind = 'primary',
  icon,
  loading,
  disabled,
  size = 'lg',
  style,
}: {
  title: string;
  onPress: () => void;
  kind?: ButtonKind;
  icon?: IconName;
  loading?: boolean;
  disabled?: boolean;
  size?: 'lg' | 'md';
  style?: StyleProp<ViewStyle>;
}) {
  const v = {
    primary: { bg: colors.primary, pressed: colors.primaryPressed, fg: colors.onPrimary, border: undefined },
    secondary: { bg: colors.surfaceAlt, pressed: '#2A4266', fg: colors.text, border: undefined },
    danger: { bg: tints.danger, pressed: '#3B3047', fg: colors.dangerText, border: '#6A3E54' },
    ghost: { bg: 'transparent', pressed: colors.surfaceAlt, fg: colors.text, border: colors.borderStrong },
    text: { bg: 'transparent', pressed: colors.surface, fg: colors.primaryText, border: undefined },
  }[kind];
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={title}
      accessibilityState={{ disabled: !!(disabled || loading), busy: !!loading }}
      disabled={disabled || loading}
      onPress={onPress}
      style={({ pressed }) => [
        styles.button,
        { minHeight: size === 'lg' ? 52 : 44, backgroundColor: pressed ? v.pressed : v.bg, opacity: disabled ? 0.38 : 1 },
        v.border && { borderWidth: 1, borderColor: v.border },
        style,
      ]}
    >
      {loading ? (
        <ActivityIndicator color={v.fg} />
      ) : (
        <>
          {icon && <Ionicons name={icon} size={20} color={v.fg} />}
          <Text style={{ fontFamily: fonts.semibold, fontSize: 15, color: v.fg }}>{title}</Text>
        </>
      )}
    </Pressable>
  );
}

export function IconButton({ icon, onPress, label, color = colors.text, filled }: {
  icon: IconName; onPress: () => void; label: string; color?: string; filled?: boolean;
}) {
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={label}
      onPress={onPress}
      hitSlop={4}
      style={({ pressed }) => [styles.iconButton, (filled || pressed) && { backgroundColor: colors.surfaceAlt }]}
    >
      <Ionicons name={icon} size={22} color={color} />
    </Pressable>
  );
}

/** Pastille de filtre : la sélection ajoute une coche, jamais la couleur seule. */
export function Chip({ label, active, onPress, count }: { label: string; active: boolean; onPress: () => void; count?: number }) {
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityState={{ selected: active }}
      onPress={onPress}
      style={[styles.chip, active && { backgroundColor: colors.primarySoft, borderColor: colors.primary }]}
    >
      {active && <Ionicons name="checkmark" size={16} color={colors.primaryText} />}
      <Text style={{ fontFamily: fonts.semibold, fontSize: 14, color: active ? colors.primaryText : colors.text }}>{label}</Text>
      {count !== undefined && (
        <Text style={{ fontFamily: fonts.medium, fontSize: 14, color: active ? colors.primaryText : colors.textMuted }}>{count}</Text>
      )}
    </Pressable>
  );
}

/** Sélecteur segmenté (Material 3). */
export function Segmented<V extends string>({
  options,
  value,
  onChange,
}: {
  options: { value: V; label: string }[];
  value: V;
  onChange: (v: V) => void;
}) {
  return (
    <View style={styles.segmented} accessibilityRole="tablist">
      {options.map((o, i) => {
        const on = o.value === value;
        return (
          <Pressable
            key={o.value}
            accessibilityRole="tab"
            accessibilityState={{ selected: on }}
            onPress={() => onChange(o.value)}
            style={[styles.segment, i > 0 && { borderLeftWidth: 1, borderLeftColor: colors.borderStrong }, on && { backgroundColor: colors.primarySoft }]}
          >
            {on && <Ionicons name="checkmark" size={16} color={colors.primaryText} />}
            <Text numberOfLines={1} style={{ fontFamily: fonts.semibold, fontSize: 14, color: on ? colors.primaryText : colors.text }}>
              {o.label}
            </Text>
          </Pressable>
        );
      })}
    </View>
  );
}

/** Quantité : moins (surface) et plus (émeraude). */
export function Stepper({
  value,
  onMinus,
  onPlus,
  onPressValue,
  label,
}: {
  value: number;
  onMinus: () => void;
  onPlus: () => void;
  /** Toucher le chiffre ouvre la saisie directe de la quantité. */
  onPressValue?: () => void;
  label: string;
}) {
  const valueText = (
    <Text style={[font.amount, { fontSize: 17, minWidth: 30, textAlign: 'center', color: colors.text }]}>{value}</Text>
  );
  return (
    <Row style={{ gap: 2 }}>
      <Pressable accessibilityRole="button" accessibilityLabel={`Retirer un ${label}`} onPress={onMinus} style={[styles.step, { backgroundColor: colors.surfaceAlt }]}>
        <Ionicons name="remove" size={18} color={colors.text} />
      </Pressable>
      {onPressValue ? (
        <Pressable
          accessibilityRole="button"
          accessibilityLabel={`${value} ${label}. Saisir la quantité`}
          onPress={onPressValue}
          hitSlop={8}
          style={{ minHeight: 44, paddingHorizontal: 4, justifyContent: 'center', borderBottomWidth: 1.5, borderBottomColor: colors.borderStrong }}
        >
          {valueText}
        </Pressable>
      ) : (
        valueText
      )}
      <Pressable accessibilityRole="button" accessibilityLabel={`Ajouter un ${label}`} onPress={onPlus} style={[styles.step, { backgroundColor: colors.primary }]}>
        <Ionicons name="add" size={18} color={colors.onPrimary} />
      </Pressable>
    </Row>
  );
}

/* ------------------------------------------------------------------ saisie */

export function Field({
  label,
  error,
  helper,
  icon,
  right,
  onFocus,
  onBlur,
  ref,
  ...props
}: TextInputProps & {
  label: string;
  error?: string | null;
  helper?: string;
  icon?: IconName;
  right?: ReactNode;
  /** Pour passer au champ suivant (touche « Suivant » du clavier). */
  ref?: Ref<TextInputInstance>;
}) {
  // Erreur annoncée une fois quand elle apparaît ou change (équivalent d'une région « polite »),
  // avec le nom du champ ; rien n'est annoncé quand elle disparaît.
  useEffect(() => {
    if (error) AccessibilityInfo.announceForAccessibilityWithOptions(`${label} : ${error}`, { queue: true });
  }, [error, label]);
  return (
    <View style={{ gap: 6 }}>
      <Text style={[font.label, { color: error ? colors.danger : colors.textMuted }]}>{label}</Text>
      <View style={[styles.inputWrap, error ? { borderColor: colors.danger, borderWidth: 2 } : null]}>
        {icon && <Ionicons name={icon} size={20} color={colors.textMuted} />}
        <TextInput
          ref={ref}
          placeholderTextColor={colors.textMuted}
          selectionColor={colors.primaryText}
          style={styles.input}
          accessibilityLabel={label}
          accessibilityHint={error ?? undefined}
          onFocus={onFocus}
          onBlur={onBlur}
          {...props}
        />
        {right}
      </View>
      {error ? (
        <Row style={{ gap: 6 }}>
          <Ionicons name="alert-circle" size={14} color={colors.danger} />
          <T variant="small" color={colors.danger}>
            {error}
          </T>
        </Row>
      ) : helper ? (
        <T variant="small" muted>
          {helper}
        </T>
      ) : null}
    </View>
  );
}

/* ------------------------------------------------------------------ statuts */

/** Pastille de statut : point + mot, teinte selon le ton. */
export function Pill({ label, tone = 'neutral', dot = true }: { label: string; tone?: Tone; dot?: boolean }) {
  const fg = toneColor[tone];
  return (
    <View style={[styles.pill, { backgroundColor: tints[tone] }]}>
      {dot && <View style={{ width: 6, height: 6, borderRadius: 3, backgroundColor: fg }} />}
      <Text style={[font.tiny, { color: fg }]}>{label}</Text>
    </View>
  );
}

/** Compatibilité avec l'ancien badge coloré : choisit le ton le plus proche. */
export function Badge({ label, color }: { label: string; color: string }) {
  const tone: Tone =
    color === colors.success ? 'success' : color === colors.warning ? 'warning' : color === colors.danger ? 'danger' : color === colors.info ? 'info' : 'neutral';
  return <Pill label={label} tone={tone} />;
}

export function Banner({ tone, title, message, action }: { tone: Tone; title: string; message?: string; action?: ReactNode }) {
  const icon: IconName = { success: 'checkmark-circle', warning: 'warning', danger: 'alert-circle', info: 'information-circle', neutral: 'information-circle' }[tone] as IconName;
  return (
    <View accessibilityRole="alert" style={[styles.banner, { backgroundColor: tints[tone] }]}>
      <Ionicons name={icon} size={20} color={toneColor[tone]} />
      <View style={{ flex: 1, gap: 2 }}>
        <T variant="h3" style={{ fontSize: 14 }}>
          {title}
        </T>
        {message ? (
          <T variant="small" muted>
            {message}
          </T>
        ) : null}
        {action}
      </View>
    </View>
  );
}

export function Empty({ icon, title, hint, action }: { icon: IconName; title: string; hint?: string; action?: ReactNode }) {
  return (
    <View style={styles.empty}>
      <Thumb icon={icon} size={64} tone="brand" />
      <T variant="section">{title}</T>
      {hint ? (
        <T muted style={{ textAlign: 'center', maxWidth: 280 }}>
          {hint}
        </T>
      ) : null}
      {action ? <View style={{ alignSelf: 'stretch', paddingHorizontal: spacing.xl }}>{action}</View> : null}
    </View>
  );
}

export function Stat({ label, value, color, icon, tone, sub, onPress }: {
  label: string; value: string; color?: string; icon: IconName; tone?: Tone; sub?: string; onPress?: () => void;
}) {
  return (
    <Card onPress={onPress} style={{ flex: 1, minWidth: '45%', gap: 10 }}>
      <Row style={{ gap: 10 }}>
        <View style={{ width: 32, height: 32, borderRadius: 10, backgroundColor: tone ? tints[tone] : colors.surfaceAlt, alignItems: 'center', justifyContent: 'center' }}>
          <Ionicons name={icon} size={16} color={tone ? toneColor[tone] : color ?? colors.text} />
        </View>
        <T variant="small" muted>
          {label}
        </T>
      </Row>
      <T variant="amount" color={color} style={{ fontSize: 24, lineHeight: 28 }}>
        {value}
      </T>
      {sub ? (
        <T variant="tiny" muted>
          {sub}
        </T>
      ) : null}
    </Card>
  );
}

export const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background },
  titleRow: { flexDirection: 'row', alignItems: 'center', gap: spacing.md, marginBottom: spacing.xs },
  card: { backgroundColor: colors.surface, borderRadius: radius.lg, padding: spacing.lg },
  group: { backgroundColor: colors.surface, borderRadius: radius.lg, overflow: 'hidden' },
  button: {
    borderRadius: 26,
    paddingHorizontal: 20,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: spacing.sm,
  },
  iconButton: { width: 44, height: 44, borderRadius: 22, alignItems: 'center', justifyContent: 'center' },
  inputWrap: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    backgroundColor: colors.surface,
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: colors.borderStrong,
    paddingHorizontal: 14,
    minHeight: 52,
  },
  input: { flex: 1, color: colors.text, fontSize: 16, fontFamily: fonts.medium, minHeight: 50 },
  pill: { flexDirection: 'row', alignItems: 'center', gap: 6, height: 26, paddingHorizontal: 10, borderRadius: 13, alignSelf: 'flex-start' },
  chip: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    height: 36,
    paddingHorizontal: 14,
    borderRadius: 10,
    borderWidth: 1,
    borderColor: colors.borderStrong,
  },
  segmented: { flexDirection: 'row', borderWidth: 1, borderColor: colors.borderStrong, borderRadius: 22, overflow: 'hidden' },
  segment: { flex: 1, height: 44, flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 6, paddingHorizontal: 6 },
  step: { width: 36, height: 36, borderRadius: 18, alignItems: 'center', justifyContent: 'center' },
  banner: { flexDirection: 'row', alignItems: 'flex-start', gap: 12, padding: 14, borderRadius: radius.lg },
  empty: { alignItems: 'center', gap: spacing.md, paddingVertical: spacing.xxl },
});
