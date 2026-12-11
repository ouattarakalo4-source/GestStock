// Identité visuelle GestStock v3 — « Premium Business Dark » : bleu nuit + émeraude.
// Source : design/DESIGN.md. Contrastes WCAG AA vérifiés sur le fond #101A30.
// L'émeraude #087F78 ne sert jamais de texte sur le bleu nuit (3,6:1) :
// le texte et les icônes actifs utilisent la teinte dérivée #35BDB0 (7,5:1).
export const colors = {
  background: '#101A30', // 70 % de l'écran
  surface: '#172640', // cartes, listes, barres
  surfaceAlt: '#203451', // champs, pastilles, survol
  sunk: '#0C1427',
  border: '#24375A',
  borderStrong: '#2E4469',
  text: '#F4F6FA',
  textMuted: '#A9B5C8',
  textDisabled: '#66758D', // uniquement pour un élément inactif
  primary: '#087F78', // émeraude : bouton principal, indicateur actif (fond uniquement)
  primaryPressed: '#0A6863',
  primarySoft: '#14413F', // fond d'un élément sélectionné
  primaryText: '#35BDB0', // texte et icônes émeraude sur fond sombre
  onPrimary: '#FFFFFF',
  accent: '#203451', // compatibilité : bouton secondaire
  success: '#22C58B',
  warning: '#E5A84B',
  caution: '#F0884E', // orange : niveau « Faible » de la jauge de mot de passe (7:1 sur le fond)
  danger: '#EF6262',
  dangerText: '#F47C7C', // texte rouge sur fond teinté
  info: '#6CA8FF',
  grey: '#66758D',
} as const;

/** Teintes de fond pour les statuts (mélange 12 % de la couleur dans la carte). */
export const tints = {
  success: '#1A3D45',
  warning: '#313643',
  danger: '#312D44',
  info: '#243856',
  neutral: '#203451',
} as const;

export type Tone = keyof typeof tints;

export const toneColor: Record<Tone, string> = {
  success: colors.success,
  warning: colors.warning,
  danger: colors.dangerText,
  info: colors.info,
  neutral: colors.textMuted,
};

export const spacing = { xs: 4, sm: 8, md: 12, lg: 16, page: 20, xl: 24, xxl: 32 } as const;
export const radius = { sm: 10, md: 12, lg: 16, sheet: 28, pill: 999 } as const;

/** Familles chargées dans app/_layout.tsx (Manrope : titres et montants, Inter : le reste). */
export const fonts = {
  regular: 'Inter_400Regular',
  medium: 'Inter_500Medium',
  semibold: 'Inter_600SemiBold',
  bold: 'Inter_700Bold',
  display: 'Manrope_700Bold',
  displayBold: 'Manrope_800ExtraBold',
} as const;

export const font = {
  h1: { fontFamily: fonts.displayBold, fontSize: 24, lineHeight: 30, letterSpacing: -0.5 },
  h2: { fontFamily: fonts.display, fontSize: 20, lineHeight: 26, letterSpacing: -0.2 },
  h3: { fontFamily: fonts.semibold, fontSize: 15, lineHeight: 21 },
  section: { fontFamily: fonts.display, fontSize: 18, lineHeight: 24 },
  body: { fontFamily: fonts.medium, fontSize: 15, lineHeight: 21 },
  small: { fontFamily: fonts.medium, fontSize: 13, lineHeight: 18 },
  label: { fontFamily: fonts.semibold, fontSize: 13, lineHeight: 18 },
  tiny: { fontFamily: fonts.semibold, fontSize: 12, lineHeight: 16 },
  amount: { fontFamily: fonts.displayBold, fontSize: 22, lineHeight: 26, letterSpacing: -0.6, fontVariant: ['tabular-nums' as const] },
  amountXL: { fontFamily: fonts.displayBold, fontSize: 40, lineHeight: 46, letterSpacing: -1.2, fontVariant: ['tabular-nums' as const] },
};
