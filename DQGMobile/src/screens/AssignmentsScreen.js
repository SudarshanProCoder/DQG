import React, { useState, useCallback } from 'react';
import { View, Text, StyleSheet, ScrollView, RefreshControl, TouchableOpacity } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { useFocusEffect } from '@react-navigation/native';
import GradientBackground from '../components/GradientBackground';
import GlassCard from '../components/GlassCard';
import GradientButton from '../components/GradientButton';
import { useTheme } from '../contexts/ThemeContext';
import { studentAPI } from '../services/api';

export default function AssignmentsScreen({ navigation }) {
  const { colors } = useTheme();
  const [assignments, setAssignments] = useState([]);
  const [refreshing, setRefreshing] = useState(false);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    try { const r = await studentAPI.getAssignments(); setAssignments(r.data.data || []); }
    catch (e) { console.log('Assignments error:', e.message); }
    finally { setLoading(false); setRefreshing(false); }
  };

  useFocusEffect(useCallback(() => { setLoading(true); load(); }, []));

  const fmt = (d) => d ? new Date(d).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : null;

  return (
    <GradientBackground>
      <ScrollView style={s.scroll} contentContainerStyle={s.content}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); load(); }} tintColor={colors.cyan} colors={[colors.cyan]} />}>
        <Text style={[s.title, { color: colors.textPrimary }]}>Assignments</Text>
        <Text style={[s.subtitle, { color: colors.textSecondary }]}>{assignments.length} pending test(s)</Text>

        {assignments.length === 0 && !loading ? (
          <GlassCard>
            <View style={s.empty}>
              <Ionicons name="checkmark-done-circle-outline" size={56} color={colors.green} />
              <Text style={[s.emptyTitle, { color: colors.textPrimary }]}>All caught up! 🎉</Text>
              <Text style={[s.emptyText, { color: colors.textMuted }]}>No pending assignments</Text>
            </View>
          </GlassCard>
        ) : assignments.map((a, i) => (
          <GlassCard key={a._id || i} style={s.card}>
            <View style={s.cardHeader}>
              <View style={[s.iconBadge, { backgroundColor: colors.cyan + '15' }]}>
                <Ionicons name="document-text" size={22} color={colors.cyan} />
              </View>
              <View style={s.headerText}>
                <Text style={[s.testTitle, { color: colors.textPrimary }]} numberOfLines={2}>{a.test?.title || 'Test'}</Text>
                {a.test?.description ? <Text style={[s.testDesc, { color: colors.textSecondary }]} numberOfLines={2}>{a.test.description}</Text> : null}
              </View>
            </View>
            <View style={s.meta}>
              <View style={s.metaItem}>
                <Ionicons name="help-circle-outline" size={14} color={colors.textMuted} />
                <Text style={[s.metaText, { color: colors.textMuted }]}>{a.test?.total_questions || '?'} questions</Text>
              </View>
              {a.assigned_at && <View style={s.metaItem}><Ionicons name="calendar-outline" size={14} color={colors.textMuted} /><Text style={[s.metaText, { color: colors.textMuted }]}>{fmt(a.assigned_at)}</Text></View>}
              {a.due_date && <View style={s.metaItem}><Ionicons name="alarm-outline" size={14} color={colors.orange} /><Text style={[s.metaText, { color: colors.orange }]}>Due: {fmt(a.due_date)}</Text></View>}
            </View>
            <GradientButton title="Start Test" icon="🚀" onPress={() => navigation.navigate('TakeTest', { assignmentId: a._id })} />
          </GlassCard>
        ))}
        <View style={{ height: 100 }} />
      </ScrollView>
    </GradientBackground>
  );
}

const s = StyleSheet.create({
  scroll: { flex: 1 }, content: { paddingHorizontal: 16, paddingTop: 60 },
  title: { fontSize: 28, fontWeight: '800' }, subtitle: { fontSize: 15, marginBottom: 20 },
  card: { marginBottom: 14 },
  cardHeader: { flexDirection: 'row', alignItems: 'flex-start', marginBottom: 12 },
  iconBadge: { width: 44, height: 44, borderRadius: 14, alignItems: 'center', justifyContent: 'center', marginRight: 14 },
  headerText: { flex: 1 },
  testTitle: { fontSize: 17, fontWeight: '700' }, testDesc: { fontSize: 13, marginTop: 4 },
  meta: { flexDirection: 'row', flexWrap: 'wrap', gap: 14, marginBottom: 14 },
  metaItem: { flexDirection: 'row', alignItems: 'center' },
  metaText: { fontSize: 12, marginLeft: 4 },
  empty: { alignItems: 'center', paddingVertical: 32 },
  emptyTitle: { fontSize: 18, fontWeight: '700', marginTop: 14 },
  emptyText: { fontSize: 14, marginTop: 4 },
});
