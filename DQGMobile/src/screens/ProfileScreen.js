import React, { useState, useCallback } from 'react';
import { View, Text, TextInput, StyleSheet, ScrollView, RefreshControl, TouchableOpacity, Alert } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { useFocusEffect } from '@react-navigation/native';
import GradientBackground from '../components/GradientBackground';
import GlassCard from '../components/GlassCard';
import GradientButton from '../components/GradientButton';
import { useToast } from '../components/Toast';
import { useTheme } from '../contexts/ThemeContext';
import { profileAPI } from '../services/api';
import { useAuth } from '../contexts/AuthContext';

const FIELDS = [
  { key: 'full_name', label: 'Full Name', icon: 'person-outline', ph: 'Enter full name' },
  { key: 'prn', label: 'PRN', icon: 'card-outline', ph: 'Enter PRN' },
  { key: 'roll_no', label: 'Roll No', icon: 'list-outline', ph: 'Enter roll no' },
  { key: 'class_name', label: 'Class', icon: 'school-outline', ph: 'e.g. TY B.Tech' },
  { key: 'branch', label: 'Branch', icon: 'git-branch-outline', ph: 'e.g. CS' },
  { key: 'phone_no', label: 'Phone', icon: 'call-outline', ph: 'Phone number', kb: 'phone-pad' },
  { key: 'mentor_name', label: 'Mentor', icon: 'people-outline', ph: 'Mentor name' },
];

export default function ProfileScreen() {
  const { logout, updateUser } = useAuth();
  const { showToast } = useToast();
  const { colors } = useTheme();
  const [profile, setProfile] = useState({});
  const [editing, setEditing] = useState(false);
  const [form, setForm] = useState({});
  const [loading, setLoading] = useState(false);
  const [refreshing, setRefreshing] = useState(false);

  const load = async () => {
    try { const r = await profileAPI.getProfile(); setProfile(r.data.data); setForm(r.data.data); }
    catch (e) { console.log(e.message); }
    finally { setRefreshing(false); }
  };

  useFocusEffect(useCallback(() => { load(); }, []));

  const save = async () => {
    setLoading(true);
    try {
      const updates = {};
      FIELDS.forEach(f => { if (form[f.key] !== undefined) updates[f.key] = form[f.key]; });
      const r = await profileAPI.updateProfile(updates);
      setProfile(r.data.data); setEditing(false); updateUser(r.data.data);
      showToast({ type: 'success', title: 'Profile Updated', message: 'Changes saved successfully' });
    } catch (e) { showToast({ type: 'error', title: 'Error', message: e.response?.data?.error || 'Update failed' }); }
    finally { setLoading(false); }
  };

  const initials = (profile.full_name || profile.username || 'S').split(' ').map(w => w[0]).join('').toUpperCase().slice(0, 2);

  return (
    <GradientBackground>
      <ScrollView style={s.scroll} contentContainerStyle={s.content}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); load(); }} tintColor={colors.cyan} colors={[colors.cyan]} />}>
        <View style={s.header}>
          <View style={[s.avatarRing, { borderColor: colors.purple }]}>
            <View style={[s.avatarCircle, { backgroundColor: colors.purple + '20' }]}>
              <Text style={[s.avatarText, { color: colors.textPrimary }]}>{initials}</Text>
            </View>
          </View>
          <Text style={[s.userName, { color: colors.textPrimary }]}>{profile.full_name || profile.username || 'Student'}</Text>
          <Text style={[s.userEmail, { color: colors.textSecondary }]}>{profile.email || ''}</Text>
          <View style={[s.roleBadge, { backgroundColor: colors.cyan + '12' }]}>
            <Ionicons name="shield-checkmark" size={11} color={colors.cyan} />
            <Text style={[s.roleText, { color: colors.cyan }]}>{profile.role || 'student'}</Text>
          </View>
        </View>

        <View style={s.sectionHeader}>
          <Text style={[s.sectionTitle, { color: colors.textPrimary }]}>Profile</Text>
          <TouchableOpacity onPress={() => { setEditing(!editing); setForm(profile); }}>
            <View style={[s.editBadge, { backgroundColor: (editing ? colors.red : colors.cyan) + '12' }]}>
              <Ionicons name={editing ? 'close' : 'create-outline'} size={14} color={editing ? colors.red : colors.cyan} />
              <Text style={[s.editText, { color: editing ? colors.red : colors.cyan }]}>{editing ? 'Cancel' : 'Edit'}</Text>
            </View>
          </TouchableOpacity>
        </View>

        <GlassCard>
          {FIELDS.map((f, i) => (
            <View key={f.key}>
              <View style={s.fieldRow}>
                <View style={[s.fieldIcon, { backgroundColor: colors.cyan + '12' }]}>
                  <Ionicons name={f.icon} size={14} color={colors.cyan} />
                </View>
                <View style={s.fieldContent}>
                  <Text style={[s.fieldLabel, { color: colors.textMuted }]}>{f.label}</Text>
                  {editing ? (
                    <TextInput style={[s.fieldInput, { color: colors.textPrimary, borderColor: colors.borderLight, backgroundColor: colors.inputBg }]}
                      value={form[f.key] || ''} onChangeText={v => setForm(p => ({ ...p, [f.key]: v }))}
                      placeholder={f.ph} placeholderTextColor={colors.textMuted} keyboardType={f.kb || 'default'} />
                  ) : (
                    <Text style={[s.fieldValue, { color: colors.textPrimary }]}>{profile[f.key] || '—'}</Text>
                  )}
                </View>
              </View>
              {i < FIELDS.length - 1 && <View style={[s.divider, { backgroundColor: colors.border }]} />}
            </View>
          ))}
        </GlassCard>

        {editing && <GradientButton title="Save Changes" onPress={save} loading={loading} style={s.saveBtn} icon="✓" />}

        <Text style={[s.sectionTitle, { color: colors.textPrimary, marginTop: 20, marginBottom: 12 }]}>Account</Text>
        <GlassCard>
          <View style={s.fieldRow}>
            <View style={[s.fieldIcon, { backgroundColor: colors.purple + '12' }]}><Ionicons name="at-outline" size={14} color={colors.purple} /></View>
            <View style={s.fieldContent}><Text style={[s.fieldLabel, { color: colors.textMuted }]}>Username</Text><Text style={[s.fieldValue, { color: colors.textPrimary }]}>{profile.username || '—'}</Text></View>
          </View>
          <View style={[s.divider, { backgroundColor: colors.border }]} />
          <View style={s.fieldRow}>
            <View style={[s.fieldIcon, { backgroundColor: colors.purple + '12' }]}><Ionicons name="calendar-outline" size={14} color={colors.purple} /></View>
            <View style={s.fieldContent}><Text style={[s.fieldLabel, { color: colors.textMuted }]}>Joined</Text><Text style={[s.fieldValue, { color: colors.textPrimary }]}>{profile.created_at ? new Date(profile.created_at).toLocaleDateString('en-IN', { day: 'numeric', month: 'long', year: 'numeric' }) : '—'}</Text></View>
          </View>
        </GlassCard>

        <GradientButton title="Sign Out" variant="danger" onPress={() => Alert.alert('Logout', 'Sign out?', [{ text: 'Cancel', style: 'cancel' }, { text: 'Sign Out', style: 'destructive', onPress: logout }])} style={s.logoutBtn} icon="🚪" />
        <View style={{ height: 100 }} />
      </ScrollView>
    </GradientBackground>
  );
}

const s = StyleSheet.create({
  scroll: { flex: 1 }, content: { paddingHorizontal: 16, paddingTop: 60 },
  header: { alignItems: 'center', marginBottom: 28 },
  avatarRing: { width: 90, height: 90, borderRadius: 45, borderWidth: 2, padding: 3, marginBottom: 12 },
  avatarCircle: { width: '100%', height: '100%', borderRadius: 42, alignItems: 'center', justifyContent: 'center' },
  avatarText: { fontSize: 28, fontWeight: '900', letterSpacing: 1 },
  userName: { fontSize: 22, fontWeight: '800' },
  userEmail: { fontSize: 13, marginTop: 2 },
  roleBadge: { marginTop: 8, flexDirection: 'row', alignItems: 'center', paddingHorizontal: 14, paddingVertical: 4, borderRadius: 999, gap: 4 },
  roleText: { fontSize: 10, fontWeight: '700', textTransform: 'uppercase', letterSpacing: 0.5 },
  sectionHeader: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 },
  sectionTitle: { fontSize: 18, fontWeight: '700' },
  editBadge: { flexDirection: 'row', alignItems: 'center', paddingHorizontal: 14, paddingVertical: 5, borderRadius: 999, gap: 4 },
  editText: { fontSize: 13, fontWeight: '600' },
  fieldRow: { flexDirection: 'row', alignItems: 'center', paddingVertical: 10 },
  fieldIcon: { width: 32, height: 32, borderRadius: 10, alignItems: 'center', justifyContent: 'center', marginRight: 14 },
  fieldContent: { flex: 1 },
  fieldLabel: { fontSize: 10, textTransform: 'uppercase', letterSpacing: 0.5, fontWeight: '600' },
  fieldValue: { fontSize: 15, marginTop: 2, fontWeight: '500' },
  fieldInput: { fontSize: 15, marginTop: 4, paddingVertical: 6, paddingHorizontal: 10, borderRadius: 10, borderWidth: 1 },
  divider: { height: 1, marginVertical: 2, marginLeft: 46 },
  saveBtn: { marginTop: 16 },
  logoutBtn: { marginTop: 20 },
});
