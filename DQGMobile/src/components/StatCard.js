import React from 'react';
import { View, Text, StyleSheet } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { useTheme } from '../contexts/ThemeContext';

export default function StatCard({ icon, iconColor, value, label }) {
  const { colors } = useTheme();
  const color = iconColor || colors.cyan;

  return (
    <View style={[s.card, { backgroundColor: colors.glassMid, borderColor: colors.border }]}>
      <View style={[s.iconCircle, { backgroundColor: color + '15' }]}>
        <Ionicons name={icon || 'stats-chart'} size={20} color={color} />
      </View>
      <Text style={[s.value, { color: colors.textPrimary }]} numberOfLines={1}>{value}</Text>
      <Text style={[s.label, { color: colors.textMuted }]} numberOfLines={1}>{label}</Text>
    </View>
  );
}

const s = StyleSheet.create({
  card: {
    flex: 1,
    borderRadius: 16,
    borderWidth: 1,
    alignItems: 'center',
    paddingVertical: 14,
    paddingHorizontal: 8,
  },
  iconCircle: {
    width: 40, height: 40, borderRadius: 12,
    alignItems: 'center', justifyContent: 'center', marginBottom: 6,
  },
  value: { fontSize: 22, fontWeight: '800', letterSpacing: -0.5 },
  label: { fontSize: 10, marginTop: 2, textTransform: 'uppercase', letterSpacing: 0.8, fontWeight: '600' },
});
