import React, { useState, useCallback } from 'react';
import { View, Text, StyleSheet, ScrollView, RefreshControl, TouchableOpacity, ActivityIndicator } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { useFocusEffect } from '@react-navigation/native';
import GradientBackground from '../components/GradientBackground';
import GlassCard from '../components/GlassCard';
import { useTheme } from '../contexts/ThemeContext';
import { studentAPI } from '../services/api';

export default function ResultsScreen({ navigation }) {
  const { colors } = useTheme();
  const [results, setResults] = useState([]);
  const [refreshing, setRefreshing] = useState(false);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    try { const r = await studentAPI.getResults(); setResults(r.data.data || []); }
    catch (e) { console.log(e.message); }
    finally { setLoading(false); setRefreshing(false); }
  };

  useFocusEffect(useCallback(() => { setLoading(true); load(); }, []));

  const scoreColor = (p) => p >= 80 ? colors.green : p >= 60 ? colors.cyan : p >= 40 ? colors.orange : colors.red;
  const scoreEmoji = (p) => p >= 90 ? '🏆' : p >= 80 ? '🌟' : p >= 70 ? '👏' : p >= 60 ? '💪' : '📚';

  return (
    <GradientBackground>
      <ScrollView style={s.scroll} contentContainerStyle={s.content}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); load(); }} tintColor={colors.cyan} colors={[colors.cyan]} />}>
        <Text style={[s.title, { color: colors.textPrimary }]}>Results</Text>
        <Text style={[s.subtitle, { color: colors.textSecondary }]}>{results.length} test(s) completed</Text>

        {loading ? <ActivityIndicator size="large" color={colors.cyan} style={s.loader} />
        : results.length === 0 ? (
          <GlassCard><View style={s.empty}>
            <Ionicons name="trophy-outline" size={56} color={colors.textMuted} />
            <Text style={[s.emptyTitle, { color: colors.textSecondary }]}>No results yet</Text>
            <Text style={[s.emptyText, { color: colors.textMuted }]}>Complete a test to see results</Text>
          </View></GlassCard>
        ) : results.map((r, i) => {
          const p = r.percentage || 0;
          return (
            <TouchableOpacity key={r._id || i} activeOpacity={0.7}
              onPress={() => navigation.navigate('ResultDetail', { resultId: r._id })}>
              <GlassCard style={s.resultCard}>
                <View style={s.row}>
                  <Text style={s.emoji}>{scoreEmoji(p)}</Text>
                  <View style={s.info}>
                    <Text style={[s.testTitle, { color: colors.textPrimary }]} numberOfLines={1}>{r.test?.title || 'Test'}</Text>
                    <Text style={[s.date, { color: colors.textMuted }]}>{r.completed_at ? new Date(r.completed_at).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : 'N/A'}</Text>
                  </View>
                  <View style={s.scoreCol}>
                    <Text style={[s.scorePct, { color: scoreColor(p) }]}>{p}%</Text>
                    <Text style={[s.scoreDetail, { color: colors.textMuted }]}>{r.score}/{r.total_questions}</Text>
                  </View>
                  <Ionicons name="chevron-forward" size={16} color={colors.textMuted} />
                </View>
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
  subtitle: { fontSize: 15, marginBottom: 20, marginTop: 4 },
  loader: { marginTop: 48 },
  resultCard: { marginBottom: 8 },
  row: { flexDirection: 'row', alignItems: 'center' },
  emoji: { fontSize: 26, marginRight: 14 },
  info: { flex: 1 },
  testTitle: { fontSize: 15, fontWeight: '600' },
  date: { fontSize: 11, marginTop: 2 },
  scoreCol: { alignItems: 'flex-end', marginRight: 8 },
  scorePct: { fontSize: 18, fontWeight: '800' },
  scoreDetail: { fontSize: 11 },
  empty: { alignItems: 'center', paddingVertical: 32 },
  emptyTitle: { fontSize: 18, fontWeight: '700', marginTop: 14 },
  emptyText: { fontSize: 14, marginTop: 4 },
});
