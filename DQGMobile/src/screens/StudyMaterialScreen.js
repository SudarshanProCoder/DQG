import React, { useState, useCallback } from 'react';
import { View, Text, StyleSheet, ScrollView, RefreshControl, TouchableOpacity, ActivityIndicator } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { useFocusEffect } from '@react-navigation/native';
import GradientBackground from '../components/GradientBackground';
import GlassCard from '../components/GlassCard';
import { useTheme } from '../contexts/ThemeContext';
import { studentAPI } from '../services/api';

const OMAP = { A: 'option_a', B: 'option_b', C: 'option_c', D: 'option_d' };

export default function StudyMaterialScreen() {
  const { colors } = useTheme();
  const [cards, setCards] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [expandedId, setExpandedId] = useState(null);
  const [filter, setFilter] = useState('All');

  const load = async () => {
    try { const r = await studentAPI.getRevision(); setCards(r.data.data || []); }
    catch (e) { console.log(e.message); }
    finally { setLoading(false); setRefreshing(false); }
  };

  useFocusEffect(useCallback(() => { setLoading(true); load(); }, []));

  const topics = ['All', ...new Set(cards.map(c => c.topic))];
  const filtered = filter === 'All' ? cards : cards.filter(c => c.topic === filter);
  const diffColor = (d) => d === 'Easy' ? colors.green : d === 'Hard' ? colors.red : colors.yellow;

  return (
    <GradientBackground>
      <ScrollView style={s.scroll} contentContainerStyle={s.content}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); load(); }} tintColor={colors.cyan} colors={[colors.cyan]} />}>
        <Text style={[s.title, { color: colors.textPrimary }]}>Study Material</Text>
        <Text style={[s.subtitle, { color: colors.textSecondary }]}>Review incorrect answers</Text>

        {topics.length > 1 && (
          <ScrollView horizontal showsHorizontalScrollIndicator={false} style={s.filterScroll}>
            {topics.map(t => (
              <TouchableOpacity key={t} onPress={() => setFilter(t)}
                style={[s.chip, { borderColor: filter === t ? colors.purple : colors.border, backgroundColor: filter === t ? colors.purple + '20' : 'transparent' }]}>
                <Text style={[s.chipText, { color: filter === t ? colors.purple : colors.textMuted }]}>{t}</Text>
              </TouchableOpacity>
            ))}
          </ScrollView>
        )}

        {loading ? <ActivityIndicator size="large" color={colors.cyan} style={s.loader} />
        : filtered.length === 0 ? (
          <GlassCard><View style={s.empty}>
            <Ionicons name="sparkles" size={56} color={colors.green} />
            <Text style={[s.emptyTitle, { color: colors.textPrimary }]}>Perfect Score! 🎯</Text>
            <Text style={[s.emptyText, { color: colors.textMuted }]}>No incorrect answers to review</Text>
          </View></GlassCard>
        ) : filtered.map((c, i) => {
          const exp = expandedId === c.question_id;
          const dc = diffColor(c.difficulty);
          return (
            <TouchableOpacity key={c.question_id || i} activeOpacity={0.8} onPress={() => setExpandedId(exp ? null : c.question_id)}>
              <GlassCard style={s.revCard}>
                <View style={s.badges}>
                  <View style={[s.badge, { backgroundColor: dc + '18' }]}><Text style={[s.badgeText, { color: dc }]}>{c.difficulty}</Text></View>
                  <View style={[s.badge, { backgroundColor: colors.glassMid }]}><Text style={[s.badgeText, { color: colors.textSecondary }]}>{c.topic}</Text></View>
                  {c.bl_level && <View style={[s.badge, { backgroundColor: colors.glassMid }]}><Text style={[s.badgeText, { color: colors.textSecondary }]}>{c.bl_level}</Text></View>}
                </View>
                <Text style={[s.qText, { color: colors.textPrimary }]}>{c.question_text}</Text>
                <View style={s.ansRow}>
                  <View style={[s.ansBadge, { backgroundColor: colors.red + '12' }]}><Ionicons name="close-circle" size={12} color={colors.red} /><Text style={[s.ansText, { color: colors.red }]}>Your: {c.student_answer || '—'}</Text></View>
                  <View style={[s.ansBadge, { backgroundColor: colors.green + '12' }]}><Ionicons name="checkmark-circle" size={12} color={colors.green} /><Text style={[s.ansText, { color: colors.green }]}>Correct: {c.correct_answer}</Text></View>
                </View>
                {exp && <View style={[s.optBox, { backgroundColor: colors.glass }]}>
                  {['A','B','C','D'].map(l => {
                    const correct = c.correct_answer === l;
                    const wrong = c.student_answer === l && !correct;
                    return (
                      <View key={l} style={[s.optRow, correct && { backgroundColor: colors.green + '10' }, wrong && { backgroundColor: colors.red + '10' }]}>
                        <Text style={[s.optL, correct && { color: colors.green }, wrong && { color: colors.red }, !correct && !wrong && { color: colors.textMuted }]}>{l}.</Text>
                        <Text style={[s.optT, correct && { color: colors.green }, wrong && { color: colors.red }, !correct && !wrong && { color: colors.textSecondary }]}>{c[OMAP[l]]}</Text>
                      </View>
                    );
                  })}
                </View>}
                <View style={s.expandHint}><Ionicons name={exp ? 'chevron-up' : 'chevron-down'} size={16} color={colors.textMuted} /><Text style={[s.expandText, { color: colors.textMuted }]}>{exp ? 'Collapse' : 'Show options'}</Text></View>
              </GlassCard>
            </TouchableOpacity>
          );
        })}
        <View style={{ height: 100 }} />
      </ScrollView>
    </GradientBackground>
  );
}

const s = StyleSheet.create({
  scroll: { flex: 1 }, content: { paddingHorizontal: 16, paddingTop: 60 },
  title: { fontSize: 28, fontWeight: '800' },
  subtitle: { fontSize: 15, marginTop: 4, marginBottom: 14 },
  filterScroll: { marginBottom: 14 },
  chip: { paddingHorizontal: 14, paddingVertical: 6, borderRadius: 999, marginRight: 8, borderWidth: 1 },
  chipText: { fontSize: 12, fontWeight: '600' },
  loader: { marginTop: 48 },
  revCard: { marginBottom: 12 },
  badges: { flexDirection: 'row', flexWrap: 'wrap', gap: 6, marginBottom: 10 },
  badge: { paddingHorizontal: 8, paddingVertical: 2, borderRadius: 999 },
  badgeText: { fontSize: 10, fontWeight: '600' },
  qText: { fontSize: 14, lineHeight: 22, marginBottom: 10 },
  ansRow: { flexDirection: 'row', gap: 8, marginBottom: 8 },
  ansBadge: { flexDirection: 'row', alignItems: 'center', paddingHorizontal: 8, paddingVertical: 4, borderRadius: 8, gap: 4 },
  ansText: { fontSize: 12, fontWeight: '600' },
  optBox: { borderRadius: 8, padding: 8, marginTop: 4 },
  optRow: { flexDirection: 'row', alignItems: 'center', paddingVertical: 4, paddingHorizontal: 8, borderRadius: 6, marginBottom: 2 },
  optL: { fontSize: 12, fontWeight: '700', width: 20 },
  optT: { flex: 1, fontSize: 12 },
  expandHint: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', marginTop: 6 },
  expandText: { fontSize: 11, marginLeft: 4 },
  empty: { alignItems: 'center', paddingVertical: 32 },
  emptyTitle: { fontSize: 18, fontWeight: '700', marginTop: 14 },
  emptyText: { fontSize: 14, marginTop: 4 },
});
