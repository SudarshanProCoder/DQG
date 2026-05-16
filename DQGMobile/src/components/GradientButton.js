import React, { useRef } from 'react';
import { TouchableOpacity, Text, StyleSheet, ActivityIndicator, Animated } from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { useTheme } from '../contexts/ThemeContext';

export default function GradientButton({
  title, onPress, loading, disabled, variant = 'primary', style, textStyle, icon
}) {
  const { colors } = useTheme();
  const scaleAnim = useRef(new Animated.Value(1)).current;

  const onPressIn = () => {
    Animated.spring(scaleAnim, { toValue: 0.96, friction: 8, useNativeDriver: true }).start();
  };
  const onPressOut = () => {
    Animated.spring(scaleAnim, { toValue: 1, friction: 5, useNativeDriver: true }).start();
  };

  const gradients = {
    primary: [colors.purple, '#7c4dff'],
    accent: [colors.cyan, '#00b8d4'],
    success: ['#00c853', colors.green],
    danger: ['#d50000', colors.red],
  };

  if (variant === 'outline') {
    return (
      <Animated.View style={[{ transform: [{ scale: scaleAnim }] }, style]}>
        <TouchableOpacity
          onPress={onPress} onPressIn={onPressIn} onPressOut={onPressOut}
          disabled={disabled || loading} activeOpacity={0.8}
          style={[s.outline, { borderColor: colors.border }, disabled && s.disabled]}
        >
          {loading ? <ActivityIndicator color={colors.cyan} /> : (
            <Text style={[s.outlineText, { color: colors.cyan }, textStyle]}>
              {icon ? `${icon} ` : ''}{title}
            </Text>
          )}
        </TouchableOpacity>
      </Animated.View>
    );
  }

  return (
    <Animated.View style={[{ transform: [{ scale: scaleAnim }] }, style]}>
      <TouchableOpacity
        onPress={onPress} onPressIn={onPressIn} onPressOut={onPressOut}
        disabled={disabled || loading} activeOpacity={0.85}
        style={disabled ? s.disabled : null}
      >
        <LinearGradient
          colors={gradients[variant] || gradients.primary}
          start={{ x: 0, y: 0 }} end={{ x: 1, y: 0 }}
          style={s.gradient}
        >
          {loading ? <ActivityIndicator color="#fff" /> : (
            <Text style={[s.text, textStyle]}>{icon ? `${icon} ` : ''}{title}</Text>
          )}
        </LinearGradient>
      </TouchableOpacity>
    </Animated.View>
  );
}

const s = StyleSheet.create({
  gradient: {
    paddingVertical: 14,
    paddingHorizontal: 28,
    borderRadius: 16,
    alignItems: 'center',
  },
  text: { color: '#fff', fontSize: 15, fontWeight: '700', letterSpacing: 0.4 },
  outline: {
    paddingVertical: 14, paddingHorizontal: 28, borderRadius: 16,
    alignItems: 'center', borderWidth: 1.5,
  },
  outlineText: { fontSize: 15, fontWeight: '600' },
  disabled: { opacity: 0.4 },
});
