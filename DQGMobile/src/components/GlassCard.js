import React from 'react';
import { View, StyleSheet, Platform } from 'react-native';
import { BlurView } from 'expo-blur';
import { useTheme } from '../contexts/ThemeContext';

export default function GlassCard({ children, style, noPadding }) {
  const { isDark, colors } = useTheme();

  return (
    <View style={[
      styles.outer,
      {
        borderColor: colors.border,
        backgroundColor: Platform.OS === 'android' ? colors.glass : 'transparent',
      },
      style,
    ]}>
      {Platform.OS === 'ios' ? (
        <BlurView
          intensity={isDark ? 30 : 50}
          tint={isDark ? 'dark' : 'light'}
          style={[styles.inner, noPadding ? null : styles.padded]}
        >
          <View style={[styles.fill, { backgroundColor: colors.glass }]}>
            {children}
          </View>
        </BlurView>
      ) : (
        <View style={[
          styles.inner,
          noPadding ? null : styles.padded,
          { backgroundColor: colors.glassMid },
        ]}>
          {children}
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  outer: {
    borderRadius: 16,
    overflow: 'hidden',
    borderWidth: 1,
  },
  inner: {
    borderRadius: 16,
    overflow: 'hidden',
  },
  fill: {
    borderRadius: 16,
  },
  padded: {
    padding: 16,
  },
});
