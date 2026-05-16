import React, { useEffect, useRef, useState, createContext, useContext, useCallback } from 'react';
import { View, Text, StyleSheet, Animated, TouchableOpacity } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { useTheme } from '../contexts/ThemeContext';

const ToastContext = createContext(null);

export function useToast() {
  const ctx = useContext(ToastContext);
  if (!ctx) throw new Error('useToast must be used within ToastProvider');
  return ctx;
}

export function ToastProvider({ children }) {
  const [toast, setToast] = useState(null);
  const showToast = useCallback(({ type = 'success', title, message, duration = 3000 }) => {
    setToast({ type, title, message, duration });
  }, []);
  const hideToast = useCallback(() => setToast(null), []);

  return (
    <ToastContext.Provider value={{ showToast, hideToast }}>
      {children}
      {toast && <ToastNotification {...toast} onHide={hideToast} />}
    </ToastContext.Provider>
  );
}

function ToastNotification({ type, title, message, duration, onHide }) {
  const { colors } = useTheme();
  const slideAnim = useRef(new Animated.Value(-100)).current;
  const opacityAnim = useRef(new Animated.Value(0)).current;

  const cfg = {
    success: { icon: 'checkmark-circle', color: colors.green },
    error: { icon: 'alert-circle', color: colors.red },
    warning: { icon: 'warning', color: colors.orange },
    info: { icon: 'information-circle', color: colors.cyan },
  }[type] || { icon: 'information-circle', color: colors.cyan };

  useEffect(() => {
    Animated.parallel([
      Animated.spring(slideAnim, { toValue: 0, friction: 7, useNativeDriver: true }),
      Animated.timing(opacityAnim, { toValue: 1, duration: 200, useNativeDriver: true }),
    ]).start();
    const timer = setTimeout(() => {
      Animated.parallel([
        Animated.timing(slideAnim, { toValue: -100, duration: 250, useNativeDriver: true }),
        Animated.timing(opacityAnim, { toValue: 0, duration: 250, useNativeDriver: true }),
      ]).start(() => onHide());
    }, duration);
    return () => clearTimeout(timer);
  }, []);

  return (
    <Animated.View style={[
      s.toast,
      {
        backgroundColor: colors.cardSolid,
        borderColor: cfg.color + '30',
        transform: [{ translateY: slideAnim }],
        opacity: opacityAnim,
      },
    ]}>
      <TouchableOpacity activeOpacity={0.9} onPress={onHide} style={s.toastInner}>
        <View style={[s.toastIcon, { backgroundColor: cfg.color + '18' }]}>
          <Ionicons name={cfg.icon} size={20} color={cfg.color} />
        </View>
        <View style={s.toastText}>
          {title && <Text style={[s.toastTitle, { color: colors.textPrimary }]}>{title}</Text>}
          {message && <Text style={[s.toastMsg, { color: colors.textSecondary }]}>{message}</Text>}
        </View>
        <Ionicons name="close" size={16} color={colors.textMuted} />
      </TouchableOpacity>
    </Animated.View>
  );
}

const s = StyleSheet.create({
  toast: { position: 'absolute', top: 55, left: 16, right: 16, zIndex: 9999, borderRadius: 14, borderWidth: 1 },
  toastInner: { flexDirection: 'row', alignItems: 'center', padding: 14 },
  toastIcon: { width: 36, height: 36, borderRadius: 10, alignItems: 'center', justifyContent: 'center', marginRight: 12 },
  toastText: { flex: 1 },
  toastTitle: { fontSize: 14, fontWeight: '700' },
  toastMsg: { fontSize: 12, marginTop: 1 },
});
