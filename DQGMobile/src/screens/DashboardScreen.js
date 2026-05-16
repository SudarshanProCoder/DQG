import React, { useState, useCallback } from 'react';
import {
  View, Text, StyleSheet, ScrollView, RefreshControl, TouchableOpacity,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { useFocusEffect } from '@react-navigation/native';
import GradientBackground from '../components/GradientBackground';
import GlassCard from '../components/GlassCard';
import StatCard from '../components/StatCard';
import { useTheme } from '../contexts/ThemeContext';
import { studentAPI } from '../services/api';
import { useAuth } from '../contexts/AuthContext';

export default function DashboardScreen({ navigation }) {
  const { user } = useAuth();
  const { colors } = useTheme();
  const [data, setData] = useState(null);
  const [refreshing, setRefreshing] = useState(false);
  const [loading, setLoading] = useState(true);

  const loadDashboard = async () => {
    try {
      const res = await studentAPI.getDashboard();
      setData(res.data.data);
    } catch (err) {
      console.log('Dashboard load error:', err.message);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useFocusEffect(useCallback(() => {
    setLoading(true);
    loadDashboard();
  }, []));

  const onRefresh = () => { setRefreshing(true); loadDashboard(); };

  const kpi = data?.kpi || { totalAssigned: 0, totalCompleted: 0, avgScore: 0 };
  const recentResults = data?.recentResults || [];

  const getScoreColor = (pct) => {
    if (pct >= 80) return colors.green;
    if (pct >= 60) return colors.cyan;
    if (pct >= 40) return colors.orange;
    return colors.red;
  };

  const getGreeting = () => {
    const h = new Date().getHours();
    if (h < 12) return 'Good Morning';
    if (h < 17) return 'Good Afternoon';
    return 'Good Evening';
  };

  return (
    <GradientBackground>
      <ScrollView
        style={s.scroll}
        contentContainerStyle={s.content}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh}
          tintColor={colors.cyan} colors={[colors.cyan]} />}
      >
        {/* Header */}
        <View style={s.header}>
          <View>
            <Text style={[s.greeting, { color: colors.textSecondary }]}>{getGreeting()} 👋</Text>
            <Text style={[s.userName, { color: colors.textPrimary }]}>
              {user?.full_name || user?.username || 'Student'}
            </Text>
          </View>
          <TouchableOpacity
            onPress={() => navigation.navigate('ProfileTab')}
            style={[s.avatar, { borderColor: colors.purple, backgroundColor: colors.purple + '25' }]}
          >
            <Text style={[s.avatarText, { color: colors.textPrimary }]}>
              {(user?.full_name || user?.username || 'S').charAt(0).toUpperCase()}
            </Text>
          </TouchableOpacity>
        </View>

        {/* KPIs */}
        <View style={s.kpiRow}>
          <StatCard icon="document-text-outline" iconColor={colors.cyan} value={kpi.totalAssigned} label="Pending" />
          <View style={{ width: 8 }} />
          <StatCard icon="checkmark-circle-outline" iconColor={colors.green} value={kpi.totalCompleted} label="Completed" />
          <View style={{ width: 8 }} />
          <StatCard icon="trophy-outline" iconColor={colors.yellow} value={`${kpi.avgScore}%`} label="Avg Score" />
        </View>

        {/* Quick Actions */}
        <Text style={[s.section, { color: colors.textPrimary }]}>Quick Actions</Text>
        <View style={s.actionsRow}>
          {[
            { icon: 'document-text', label: 'Tests', color: colors.cyan, tab: 'AssignmentsTab' },
            { icon: 'bar-chart', label: 'Results', color: colors.purple, tab: 'ResultsTab' },
            { icon: 'book', label: 'Study', color: colors.green, tab: 'StudyTab' },
            { icon: 'person', label: 'Profile', color: colors.pink, tab: 'ProfileTab' },
          ].map((a) => (
            <TouchableOpacity key={a.label} style={s.actionItem}
              onPress={() => navigation.navigate(a.tab)} activeOpacity={0.7}>
              <View style={[s.actionIcon, { backgroundColor: a.color + '18', borderColor: colors.border }]}>
                <Ionicons name={a.icon} size={24} color={a.color} />
              </View>
              <Text style={[s.actionLabel, { color: colors.textSecondary }]}>{a.label}</Text>
            </TouchableOpacity>
          ))}
        </View>

        {/* Recent Results */}
        <Text style={[s.section, { color: colors.textPrimary }]}>Recent Results</Text>
        {recentResults.length === 0 ? (
          <GlassCard>
            <View style={s.emptyState}>
              <Ionicons name="document-text-outline" size={48} color={colors.textMuted} />
              <Text style={[s.emptyText, { color: colors.textSecondary }]}>No results yet</Text>
              <Text style={[s.emptySub, { color: colors.textMuted }]}>Complete a test to see your results here</Text>
            </View>
          </GlassCard>
        ) : (
          recentResults.slice(0, 5).map((r, idx) => (
            <TouchableOpacity key={r._id || idx} activeOpacity={0.7}
              onPress={() => navigation.navigate('ResultsTab', { screen: 'ResultDetail', params: { resultId: r._id } })}>
              <GlassCard style={s.resultCard}>
                <View style={s.resultRow}>
                  <View style={s.resultInfo}>
                    <Text style={[s.resultTitle, { color: colors.textPrimary }]} numberOfLines={1}>
                      {r.test?.title || 'Untitled Test'}
                    </Text>
                    <Text style={[s.resultDate, { color: colors.textMuted }]}>
                      {r.completed_at ? new Date(r.completed_at).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : 'N/A'}
                    </Text>
                  </View>
                  <View style={s.resultScore}>
                    <Text style={[s.scoreText, { color: getScoreColor(r.percentage || 0) }]}>{r.percentage || 0}%</Text>
                    <Text style={[s.scoreDetail, { color: colors.textMuted }]}>{r.score}/{r.total_questions}</Text>
                  </View>
                </View>
              </GlassCard>
            </TouchableOpacity>
          ))
        )}
        <View style={{ height: 100 }} />
      </ScrollView>
    </GradientBackground>
  );
}

const s = StyleSheet.create({
  scroll: { flex: 1 },
  content: { paddingHorizontal: 16, paddingTop: 60 },
  header: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 },
  greeting: { fontSize: 15 },
  userName: { fontSize: 22, fontWeight: '800', marginTop: 2 },
  avatar: { width: 48, height: 48, borderRadius: 24, alignItems: 'center', justifyContent: 'center', borderWidth: 2 },
  avatarText: { fontSize: 18, fontWeight: '800' },
  kpiRow: { flexDirection: 'row', marginBottom: 24 },
  section: { fontSize: 18, fontWeight: '700', marginBottom: 14, marginTop: 4 },
  actionsRow: { flexDirection: 'row', justifyContent: 'space-between', marginBottom: 24 },
  actionItem: { alignItems: 'center', flex: 1 },
  actionIcon: { width: 56, height: 56, borderRadius: 16, alignItems: 'center', justifyContent: 'center', marginBottom: 4, borderWidth: 1 },
  actionLabel: { fontSize: 11, fontWeight: '600' },
  resultCard: { marginBottom: 8 },
  resultRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  resultInfo: { flex: 1, marginRight: 16 },
  resultTitle: { fontSize: 15, fontWeight: '600' },
  resultDate: { fontSize: 11, marginTop: 2 },
  resultScore: { alignItems: 'flex-end' },
  scoreText: { fontSize: 22, fontWeight: '800' },
  scoreDetail: { fontSize: 11 },
  emptyState: { alignItems: 'center', paddingVertical: 32 },
  emptyText: { fontSize: 18, fontWeight: '600', marginTop: 16 },
  emptySub: { fontSize: 13, marginTop: 4 },
});
