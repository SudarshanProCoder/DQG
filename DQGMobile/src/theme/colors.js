// DQG Mobile – Liquid Glass Design System
export const COLORS = {
  // Base backgrounds
  bgDark: '#050510',
  bgMid: '#0a0a20',
  bgLight: '#10102a',

  // Liquid Glass
  glass: 'rgba(255, 255, 255, 0.06)',
  glassMid: 'rgba(255, 255, 255, 0.10)',
  glassHigh: 'rgba(255, 255, 255, 0.14)',
  glassBorder: 'rgba(255, 255, 255, 0.12)',
  glassBorderLight: 'rgba(255, 255, 255, 0.20)',
  glassInner: 'rgba(255, 255, 255, 0.03)',

  // Accent colors – vibrant neon
  accentCyan: '#00e5ff',
  accentPurple: '#aa66ff',
  accentPink: '#ff6ec7',
  accentGreen: '#00e676',
  accentOrange: '#ff9100',
  accentRed: '#ff5252',
  accentYellow: '#ffea00',
  accentBlue: '#448aff',

  // Text
  textPrimary: '#f0f0ff',
  textSecondary: 'rgba(240, 240, 255, 0.65)',
  textMuted: 'rgba(240, 240, 255, 0.35)',

  // Functional
  success: '#00e676',
  error: '#ff5252',
  warning: '#ffea00',
  info: '#448aff',

  // Tab bar
  tabBarBg: 'rgba(8, 8, 24, 0.85)',
  tabBarActive: '#00e5ff',
  tabBarInactive: 'rgba(240, 240, 255, 0.30)',
};

export const GRADIENTS = {
  background: ['#050510', '#080820', '#0c0c28', '#080820', '#050510'],
  card: ['rgba(170, 102, 255, 0.12)', 'rgba(0, 229, 255, 0.06)'],
  cardCyan: ['rgba(0, 229, 255, 0.12)', 'rgba(0, 229, 255, 0.04)'],
  cardGreen: ['rgba(0, 230, 118, 0.12)', 'rgba(0, 230, 118, 0.04)'],
  cardYellow: ['rgba(255, 234, 0, 0.10)', 'rgba(255, 234, 0, 0.03)'],
  cardRed: ['rgba(255, 82, 82, 0.10)', 'rgba(255, 82, 82, 0.03)'],
  accent: ['#00e5ff', '#aa66ff'],
  button: ['#aa66ff', '#7c4dff', '#651fff'],
  buttonCyan: ['#00e5ff', '#00b8d4'],
  success: ['#00c853', '#00e676'],
  danger: ['#d50000', '#ff5252'],
  warm: ['#ff6d00', '#ff9100'],
  tabBar: ['rgba(8, 8, 24, 0.92)', 'rgba(12, 12, 36, 0.88)'],
};

export const SPACING = {
  xs: 4,
  sm: 8,
  md: 16,
  lg: 24,
  xl: 32,
  xxl: 48,
};

export const FONT_SIZES = {
  xs: 11,
  sm: 13,
  md: 15,
  lg: 18,
  xl: 22,
  xxl: 28,
  hero: 36,
};

export const BORDER_RADIUS = {
  sm: 10,
  md: 14,
  lg: 18,
  xl: 22,
  xxl: 30,
  full: 999,
};

export const SHADOWS = {
  card: {
    shadowColor: '#aa66ff',
    shadowOffset: { width: 0, height: 8 },
    shadowOpacity: 0.12,
    shadowRadius: 16,
    elevation: 10,
  },
  glow: {
    shadowColor: '#00e5ff',
    shadowOffset: { width: 0, height: 0 },
    shadowOpacity: 0.25,
    shadowRadius: 24,
    elevation: 15,
  },
  soft: {
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.3,
    shadowRadius: 12,
    elevation: 6,
  },
};
