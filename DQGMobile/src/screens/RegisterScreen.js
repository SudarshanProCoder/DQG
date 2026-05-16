import React, { useState, useRef } from 'react';
import {
  View, Text, TextInput, StyleSheet, TouchableOpacity,
  KeyboardAvoidingView, Platform, ScrollView, Animated,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import GradientBackground from '../components/GradientBackground';
import GlassCard from '../components/GlassCard';
import GradientButton from '../components/GradientButton';
import { useTheme } from '../contexts/ThemeContext';
import { useAuth } from '../contexts/AuthContext';

export default function RegisterScreen({ navigation }) {
  const { register } = useAuth();
  const { colors } = useTheme();
  const [form, setForm] = useState({ username: '', email: '', password: '', confirmPassword: '' });
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const shakeAnim = useRef(new Animated.Value(0)).current;

  const shake = () => {
    Animated.sequence([
      Animated.timing(shakeAnim, { toValue: 10, duration: 60, useNativeDriver: true }),
      Animated.timing(shakeAnim, { toValue: -10, duration: 60, useNativeDriver: true }),
      Animated.timing(shakeAnim, { toValue: 0, duration: 80, useNativeDriver: true }),
    ]).start();
  };

  const update = (key, val) => setForm(prev => ({ ...prev, [key]: val }));

  const handleRegister = async () => {
    const { username, email, password, confirmPassword } = form;
    if (!username || !email || !password) { setError('Please fill all fields'); shake(); return; }
    if (password !== confirmPassword) { setError('Passwords do not match'); shake(); return; }
    if (password.length < 6) { setError('Password must be at least 6 characters'); shake(); return; }
    setLoading(true); setError('');
    try { await register({ username: username.trim(), email: email.trim(), password }); }
    catch (err) { setError(err.response?.data?.error || 'Registration failed'); shake(); }
    finally { setLoading(false); }
  };

  const fields = [
    { key: 'username', icon: 'person-outline', placeholder: 'Username' },
    { key: 'email', icon: 'mail-outline', placeholder: 'Email', keyboard: 'email-address' },
    { key: 'password', icon: 'lock-closed-outline', placeholder: 'Password', secure: true },
    { key: 'confirmPassword', icon: 'shield-checkmark-outline', placeholder: 'Confirm Password', secure: true },
  ];

  return (
    <GradientBackground>
      <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : 'height'} style={s.flex}>
        <ScrollView contentContainerStyle={s.scrollContent} keyboardShouldPersistTaps="handled">
          <Animated.View style={{ transform: [{ translateX: shakeAnim }] }}>
            <GlassCard>
              <Text style={[s.heading, { color: colors.textPrimary }]}>Create Account</Text>
              <Text style={[s.subheading, { color: colors.textSecondary }]}>Sign up to get started</Text>

              {error ? (
                <View style={[s.errorBox, { borderColor: colors.red + '30' }]}>
                  <Ionicons name="alert-circle" size={16} color={colors.red} />
                  <Text style={[s.errorText, { color: colors.red }]}>{error}</Text>
                </View>
              ) : null}

              {fields.map(f => (
                <View key={f.key} style={[s.inputWrap, { borderColor: colors.border, backgroundColor: colors.inputBg }]}>
                  <Ionicons name={f.icon} size={20} color={colors.textMuted} style={s.inputIcon} />
                  <TextInput style={[s.input, { color: colors.textPrimary }]}
                    placeholder={f.placeholder} placeholderTextColor={colors.textMuted}
                    value={form[f.key]} onChangeText={v => update(f.key, v)}
                    secureTextEntry={f.secure && !showPassword} autoCapitalize="none"
                    keyboardType={f.keyboard || 'default'} />
                  {f.secure && f.key === 'password' && (
                    <TouchableOpacity onPress={() => setShowPassword(!showPassword)}>
                      <Ionicons name={showPassword ? 'eye-off-outline' : 'eye-outline'} size={20} color={colors.textMuted} />
                    </TouchableOpacity>
                  )}
                </View>
              ))}

              <GradientButton title="Create Account" onPress={handleRegister} loading={loading} style={s.regBtn} />

              <TouchableOpacity onPress={() => navigation.navigate('Login')} style={s.loginLink}>
                <Text style={[s.loginText, { color: colors.textSecondary }]}>
                  Already have an account?{' '}
                  <Text style={{ color: colors.cyan, fontWeight: '700' }}>Sign In</Text>
                </Text>
              </TouchableOpacity>
            </GlassCard>
          </Animated.View>
        </ScrollView>
      </KeyboardAvoidingView>
    </GradientBackground>
  );
}

const s = StyleSheet.create({
  flex: { flex: 1 },
  scrollContent: { flexGrow: 1, justifyContent: 'center', paddingHorizontal: 24, paddingVertical: 48 },
  heading: { fontSize: 28, fontWeight: '800', textAlign: 'center' },
  subheading: { fontSize: 15, textAlign: 'center', marginTop: 4, marginBottom: 24 },
  errorBox: { flexDirection: 'row', alignItems: 'center', backgroundColor: 'rgba(255,82,82,0.1)', padding: 12, borderRadius: 10, marginBottom: 16, borderWidth: 1 },
  errorText: { fontSize: 13, marginLeft: 8, flex: 1 },
  inputWrap: { flexDirection: 'row', alignItems: 'center', borderRadius: 14, paddingHorizontal: 16, marginBottom: 14, borderWidth: 1 },
  inputIcon: { marginRight: 8 },
  input: { flex: 1, fontSize: 15, paddingVertical: 14 },
  regBtn: { marginTop: 8, marginBottom: 16 },
  loginLink: { alignItems: 'center', paddingVertical: 8 },
  loginText: { fontSize: 13 },
});
