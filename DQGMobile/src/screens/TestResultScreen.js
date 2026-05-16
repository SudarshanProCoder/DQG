import React from 'react';
import { View, Text, StyleSheet, ScrollView } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import GradientBackground from '../components/GradientBackground';
import GlassCard from '../components/GlassCard';
import GradientButton from '../components/GradientButton';
import { useTheme } from '../contexts/ThemeContext';

export default function TestResultScreen({ route, navigation }) {
  const { resultData } = route.params;
  const { colors } = useTheme();
  const pct = resultData?.percentage || 0;
  const score = resultData?.score || 0;
  const total = resultData?.total_questions || 0;
  const time = resultData?.time_taken || 0;

  const grade = pct >= 90 ? { g: 'A+', e: '🏆', c: colors.green, m: 'Outstanding!' }
    : pct >= 80 ? { g: 'A', e: '🌟', c: colors.green, m: 'Excellent!' }
    : pct >= 70 ? { g: 'B', e: '👏', c: colors.cyan, m: 'Great Job!' }
    : pct >= 60 ? { g: 'C', e: '💪', c: colors.yellow, m: 'Good effort!' }
    : pct >= 40 ? { g: 'D', e: '📚', c: colors.orange, m: 'Keep studying!' }
    : { g: 'F', e: '💡', c: colors.red, m: 'Try again!' };

  const fmtTime = (s) => s ? `${Math.floor(s/60)}m ${s%60}s` : '--:--';

  return (
    <GradientBackground>
      <ScrollView style={s.scroll} contentContainerStyle={s.content}>
        <View style={s.scoreBox}>
          <Text style={s.emoji}>{grade.e}</Text>
          <Text style={[s.pct, { color: grade.c }]}>{pct}%</Text>
          <Text style={[s.msg, { color: colors.textSecondary }]}>{grade.m}</Text>
          <View style={[s.gradeBadge, { borderColor: colors.border }]}>
            <Text style={[s.gradeText, { color: grade.c }]}>Grade: {grade.g}</Text>
          </View>
        </View>

        <View style={s.statsRow}>
          <GlassCard style={s.stat}><Ionicons name="checkmark-circle" size={22} color={colors.green} /><Text style={[s.statVal, { color: colors.textPrimary }]}>{score}</Text><Text style={[s.statLabel, { color: colors.textMuted }]}>Correct</Text></GlassCard>
          <View style={{ width: 8 }} />
          <GlassCard style={s.stat}><Ionicons name="close-circle" size={22} color={colors.red} /><Text style={[s.statVal, { color: colors.textPrimary }]}>{total - score}</Text><Text style={[s.statLabel, { color: colors.textMuted }]}>Wrong</Text></GlassCard>
          <View style={{ width: 8 }} />
          <GlassCard style={s.stat}><Ionicons name="time" size={22} color={colors.cyan} /><Text style={[s.statVal, { color: colors.textPrimary }]}>{fmtTime(time)}</Text><Text style={[s.statLabel, { color: colors.textMuted }]}>Time</Text></GlassCard>
        </View>

        {(resultData?.tab_switch_count || 0) > 0 && (
          <GlassCard style={[s.tabSwitchCard, { borderColor: colors.red + '40' }]}>
            <Ionicons name="warning" size={20} color={colors.red} />
            <Text style={[s.tabSwitchText, { color: colors.red }]}>
              ⚠ {resultData.tab_switch_count} tab switch(es) detected
            </Text>
          </GlassCard>
        )}

        <GradientButton title="View Details" icon="📋" onPress={() => resultData?.result_id ? navigation.replace('ResultDetail', { resultId: resultData.result_id }) : navigation.goBack()} style={s.btn} />
        <GradientButton title="Back to Dashboard" variant="outline" onPress={() => navigation.navigate('DashboardTab')} style={s.btn} />
        <View style={{ height: 48 }} />
      </ScrollView>
    </GradientBackground>
  );
}

const s = StyleSheet.create({
  scroll: { flex: 1 }, content: { paddingHorizontal: 16, paddingTop: 80, alignItems: 'center' },
  scoreBox: { alignItems: 'center', marginBottom: 32 },
  emoji: { fontSize: 64, marginBottom: 14 },
  pct: { fontSize: 56, fontWeight: '900' },
  msg: { fontSize: 18, fontWeight: '600', marginTop: 4 },
  gradeBadge: { marginTop: 14, paddingVertical: 6, paddingHorizontal: 24, borderRadius: 999, borderWidth: 1 },
  gradeText: { fontSize: 15, fontWeight: '700' },
  statsRow: { flexDirection: 'row', width: '100%', marginBottom: 32 },
  stat: { flex: 1, alignItems: 'center', paddingVertical: 14 },
  statVal: { fontSize: 18, fontWeight: '800', marginTop: 6 },
  statLabel: { fontSize: 10, marginTop: 2 },
  btn: { marginBottom: 14, width: '100%' },
  tabSwitchCard: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', paddingVertical: 12, marginBottom: 20, borderWidth: 1, gap: 8 },
  tabSwitchText: { fontSize: 13, fontWeight: '700' },
});
