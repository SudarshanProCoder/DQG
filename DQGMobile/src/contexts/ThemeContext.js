import React, { createContext, useContext } from 'react';
import { useColorScheme } from 'react-native';

// Theme tokens for dark and light mode
const themes = {
  dark: {
    bg: '#050510',
    card: 'rgba(255,255,255,0.06)',
    cardSolid: '#0d0d1f',
    surface: '#12122a',
    border: 'rgba(255,255,255,0.10)',
    borderLight: 'rgba(255,255,255,0.18)',
    textPrimary: '#f0f0ff',
    textSecondary: 'rgba(240,240,255,0.65)',
    textMuted: 'rgba(240,240,255,0.35)',
    glass: 'rgba(255,255,255,0.05)',
    glassMid: 'rgba(255,255,255,0.08)',
    overlay: 'rgba(0,0,0,0.3)',
    tabBar: 'rgba(8,8,24,0.90)',
    inputBg: 'rgba(255,255,255,0.04)',
    // Accents stay the same across themes
    cyan: '#00e5ff',
    purple: '#aa66ff',
    green: '#00e676',
    red: '#ff5252',
    orange: '#ff9100',
    yellow: '#ffea00',
    pink: '#ff6ec7',
    blue: '#448aff',
  },
  light: {
    bg: '#f5f5f8',
    card: 'rgba(255,255,255,0.85)',
    cardSolid: '#ffffff',
    surface: '#eeeef2',
    border: 'rgba(0,0,0,0.08)',
    borderLight: 'rgba(0,0,0,0.12)',
    textPrimary: '#1a1a2e',
    textSecondary: 'rgba(26,26,46,0.65)',
    textMuted: 'rgba(26,26,46,0.40)',
    glass: 'rgba(255,255,255,0.70)',
    glassMid: 'rgba(255,255,255,0.85)',
    overlay: 'rgba(255,255,255,0.3)',
    tabBar: 'rgba(255,255,255,0.92)',
    inputBg: 'rgba(0,0,0,0.04)',
    cyan: '#0097a7',
    purple: '#7c4dff',
    green: '#00c853',
    red: '#d32f2f',
    orange: '#e65100',
    yellow: '#f9a825',
    pink: '#c2185b',
    blue: '#1565c0',
  },
};

const ThemeContext = createContext(null);

export function ThemeProvider({ children }) {
  const systemScheme = useColorScheme();
  const isDark = systemScheme !== 'light';
  const colors = isDark ? themes.dark : themes.light;

  return (
    <ThemeContext.Provider value={{ isDark, colors, scheme: isDark ? 'dark' : 'light' }}>
      {children}
    </ThemeContext.Provider>
  );
}

export function useTheme() {
  const ctx = useContext(ThemeContext);
  if (!ctx) throw new Error('useTheme must be inside ThemeProvider');
  return ctx;
}
