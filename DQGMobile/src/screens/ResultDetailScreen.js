import React, { useState, useEffect } from 'react';
import { View, Text, StyleSheet, ScrollView, ActivityIndicator } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import GradientBackground from '../components/GradientBackground';
import GlassCard from '../components/GlassCard';
import { useTheme } from '../contexts/ThemeContext';
import { studentAPI } from '../services/api';

const OMAP = { A: 'option_a', B: 'option_b', C: 'option_c', D: 'option_d' };

export default function ResultDetailScreen({ route }) {
  const { resultId } = route.params;
  const { colors } = useTheme();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => { try { const r = await studentAPI.getResult(resultId); setData(r.data.data); } catch (e) { console.log(e.message); } finally { setLoading(false); } })();
  }, []);

  if (loading) return <GradientBackground><View style={s.center}><ActivityIndicator size="large" color={colors.cyan} /></View></GradientBackground>;
  if (!data) return null;

  const result = data.result;
  const answers = data.answers || [];
  const pct = result?.percentage || 0;

  return (
    <GradientBackground>
      <ScrollView style={s.scroll} contentContainerStyle={s.content}>
        <GlassCard style={s.summary}>
          <Text style={[s.testTitle, { color: colors.textPrimary }]}>{data.test?.title || 'Test'}</Text>
          <View style={s.summaryRow}>
            <View style={s.summaryItem}><Text style={[s.sumVal, { color: colors.green }]}>{result?.score || 0}</Text><Text style={[s.sumLabel, { color: colors.textMuted }]}>Correct</Text></View>
            <View style={[s.divider, { backgroundColor: colors.border }]} />
            <View style={s.summaryItem}><Text style={[s.sumVal, { color: colors.red }]}>{(result?.total_questions || 0) - (result?.score || 0)}</Text><Text style={[s.sumLabel, { color: colors.textMuted }]}>Wrong</Text></View>
            <View style={[s.divider, { backgroundColor: colors.border }]} />
            <View style={s.summaryItem}><Text style={[s.sumVal, { color: pct >= 60 ? colors.green : colors.orange }]}>{pct}%</Text><Text style={[s.sumLabel, { color: colors.textMuted }]}>Score</Text></View>
          </View>
          {(result?.tab_switch_count || 0) > 0 && (
            <View style={[s.tabSwitchRow, { borderTopColor: colors.border }]}>
              <Text style={[s.tabSwitchLabel, { color: colors.red }]}>⚠ {result.tab_switch_count} tab switch(es) detected</Text>
            </View>
          )}
        </GlassCard>

        <Text style={[s.section, { color: colors.textPrimary }]}>Question Review</Text>
        {answers.map((ans, i) => {
          const q = ans.question;
          if (!q) return null;
          return (
            <GlassCard key={ans.question_id || i} style={s.qCard}>
              <View style={s.qHeader}>
                <View style={[s.qBadge, { backgroundColor: (ans.is_correct ? colors.green : colors.red) + '18' }]}>
                  <Ionicons name={ans.is_correct ? 'checkmark-circle' : 'close-circle'} size={16} color={ans.is_correct ? colors.green : colors.red} />
                </View>
                <Text style={[s.qNum, { color: colors.textSecondary }]}>Q{i + 1}</Text>
                {q.topic && <Text style={[s.qTopic, { color: colors.purple, backgroundColor: colors.purple + '15' }]}>{q.topic}</Text>}
              </View>
              <Text style={[s.qText, { color: colors.textPrimary }]}>{q.question_text}</Text>
              {['A', 'B', 'C', 'D'].map(l => {
                const correct = q.correct_answer === l;
                const student = ans.student_answer === l;
                const wrong = student && !ans.is_correct;
                return (
                  <View key={l} style={[s.optRow, correct && { backgroundColor: colors.green + '12' }, wrong && { backgroundColor: colors.red + '12' }]}>
                    <Text style={[s.optL, correct && { color: colors.green }, wrong && { color: colors.red }, !correct && !wrong && { color: colors.textMuted }]}>{l}.</Text>
                    <Text style={[s.optT, correct && { color: colors.green }, wrong && { color: colors.red }, !correct && !wrong && { color: colors.textSecondary }]}>{q[OMAP[l]]}</Text>
                    {correct && <Ionicons name="checkmark" size={14} color={colors.green} />}
                    {wrong && <Ionicons name="close" size={14} color={colors.red} />}
                  </View>
                );
              })}
            </GlassCard>
          );
        })}
        <View style={{ height: 100 }} />
      </ScrollView>
    </GradientBackground>
  );
}

const s = StyleSheet.create({
  scroll: { flex: 1 }, content: { paddingHorizontal: 16, paddingTop: 60 },
  center: { flex: 1, alignItems: 'center', justifyContent: 'center' },
  summary: { marginBottom: 20 },
  testTitle: { fontSize: 22, fontWeight: '800', textAlign: 'center', marginBottom: 14 },
  summaryRow: { flexDirection: 'row', justifyContent: 'space-around', alignItems: 'center' },
  summaryItem: { alignItems: 'center' },
  sumVal: { fontSize: 28, fontWeight: '900' },
  sumLabel: { fontSize: 10, marginTop: 2 },
  divider: { width: 1, height: 36 },
  section: { fontSize: 18, fontWeight: '700', marginBottom: 14 },
  qCard: { marginBottom: 12 },
  qHeader: { flexDirection: 'row', alignItems: 'center', marginBottom: 10 },
  qBadge: { width: 26, height: 26, borderRadius: 13, alignItems: 'center', justifyContent: 'center', marginRight: 8 },
  qNum: { fontSize: 12, fontWeight: '700', marginRight: 8 },
  qTopic: { fontSize: 10, fontWeight: '600', paddingHorizontal: 8, paddingVertical: 2, borderRadius: 999 },
  qText: { fontSize: 14, lineHeight: 22, marginBottom: 10 },
  optRow: { flexDirection: 'row', alignItems: 'center', paddingVertical: 5, paddingHorizontal: 8, borderRadius: 8, marginBottom: 2 },
  optL: { fontSize: 12, fontWeight: '700', width: 22 },
  optT: { flex: 1, fontSize: 12 },
  tabSwitchRow: { borderTopWidth: 1, marginTop: 14, paddingTop: 12, alignItems: 'center' },
  tabSwitchLabel: { fontSize: 12, fontWeight: '700' },
});
