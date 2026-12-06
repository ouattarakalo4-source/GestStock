// Identité visuelle GestStock : bleu nuit dominant + orange du logo pour les actions.
// Palette à valider dans Figma (contrastes WCAG AA vérifiés sur fond #101B33).
export const colors = {
  background: '#101B33',
  surface: '#172743',
  surfaceAlt: '#1E3253',
  accent: '#24436C',
  border: '#2A4268',
  text: '#E8EFF8',
  textMuted: '#9DB0CC',
  primary: '#F7801E', // orange du logo : boutons d'action principaux
  onPrimary: '#101B33',
  success: '#34C77B',
  warning: '#F5A524',
  danger: '#F2555A',
  info: '#5AA9F6',
  grey: '#7F8FA9',
} as const;

export const spacing = { xs: 4, sm: 8, md: 12, lg: 16, xl: 24, xxl: 32 } as const;
export const radius = { sm: 8, md: 12, lg: 16, pill: 999 } as const;
export const font = {
  h1: { fontSize: 26, fontWeight: '700' as const },
  h2: { fontSize: 20, fontWeight: '700' as const },
  h3: { fontSize: 16, fontWeight: '600' as const },
  body: { fontSize: 15, fontWeight: '400' as const },
  small: { fontSize: 13, fontWeight: '400' as const },
  amount: { fontSize: 22, fontWeight: '700' as const },
};
