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

export default function LoginScreen({ navigation }) {
  const { login } = useAuth();
  const { colors } = useTheme();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const shakeAnim = useRef(new Animated.Value(0)).current;

  const shake = () => {
    Animated.sequence([
      Animated.timing(shakeAnim, { toValue: 10, duration: 60, useNativeDriver: true }),
      Animated.timing(shakeAnim, { toValue: -10, duration: 60, useNativeDriver: true }),
      Animated.timing(shakeAnim, { toValue: 8, duration: 60, useNativeDriver: true }),
      Animated.timing(shakeAnim, { toValue: -8, duration: 60, useNativeDriver: true }),
      Animated.timing(shakeAnim, { toValue: 0, duration: 60, useNativeDriver: true }),
    ]).start();
  };

  const handleLogin = async () => {
    if (!username.trim() || !password.trim()) { setError('Please fill in all fields'); shake(); return; }
    setLoading(true); setError('');
    try { await login(username.trim(), password); }
    catch (err) {
      console.log('Login error details:', JSON.stringify(err.response?.data || err.message));
      const msg = err.response?.data?.error
        || (err.code === 'ERR_NETWORK' ? 'Cannot reach server. Check your connection.' : 'Login failed');
      setError(msg);
      shake();
    }
    finally { setLoading(false); }
  };

  return (
    <GradientBackground>
      <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : 'height'} style={s.flex}>
        <ScrollView contentContainerStyle={s.scrollContent} keyboardShouldPersistTaps="handled">
          <View style={s.logoContainer}>
            <View style={[s.logoCircle, { backgroundColor: colors.cyan + '15', borderColor: colors.cyan + '30' }]}>
              <Ionicons name="school" size={40} color={colors.cyan} />
            </View>
            <Text style={[s.appTitle, { color: colors.textPrimary }]}>DQG</Text>
            <Text style={[s.appSubtitle, { color: colors.textSecondary }]}>Dynamic Question Generator</Text>
          </View>

          <Animated.View style={{ transform: [{ translateX: shakeAnim }] }}>
            <GlassCard>
              <Text style={[s.heading, { color: colors.textPrimary }]}>Welcome Back</Text>
              <Text style={[s.subheading, { color: colors.textSecondary }]}>Sign in to continue</Text>

              {error ? (
                <View style={[s.errorBox, { borderColor: colors.red + '30' }]}>
                  <Ionicons name="alert-circle" size={16} color={colors.red} />
                  <Text style={[s.errorText, { color: colors.red }]}>{error}</Text>
                </View>
              ) : null}

              <View style={[s.inputWrap, { borderColor: colors.border, backgroundColor: colors.inputBg }]}>
                <Ionicons name="person-outline" size={20} color={colors.textMuted} style={s.inputIcon} />
                <TextInput style={[s.input, { color: colors.textPrimary }]}
                  placeholder="Username" placeholderTextColor={colors.textMuted}
                  value={username} onChangeText={setUsername} autoCapitalize="none" autoCorrect={false} />
              </View>

              <View style={[s.inputWrap, { borderColor: colors.border, backgroundColor: colors.inputBg }]}>
                <Ionicons name="lock-closed-outline" size={20} color={colors.textMuted} style={s.inputIcon} />
                <TextInput style={[s.input, { color: colors.textPrimary }]}
                  placeholder="Password" placeholderTextColor={colors.textMuted}
                  value={password} onChangeText={setPassword} secureTextEntry={!showPassword} autoCapitalize="none" />
                <TouchableOpacity onPress={() => setShowPassword(!showPassword)}>
                  <Ionicons name={showPassword ? 'eye-off-outline' : 'eye-outline'} size={20} color={colors.textMuted} />
                </TouchableOpacity>
              </View>

              <GradientButton title="Sign In" onPress={handleLogin} loading={loading} style={s.loginBtn} />

              <TouchableOpacity onPress={() => navigation.navigate('Register')} style={s.regLink}>
                <Text style={[s.regText, { color: colors.textSecondary }]}>
                  Don't have an account?{' '}
                  <Text style={{ color: colors.cyan, fontWeight: '700' }}>Create one</Text>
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
  logoContainer: { alignItems: 'center', marginBottom: 32 },
  logoCircle: { width: 80, height: 80, borderRadius: 40, alignItems: 'center', justifyContent: 'center', borderWidth: 1, marginBottom: 16 },
  appTitle: { fontSize: 36, fontWeight: '900', letterSpacing: 3 },
  appSubtitle: { fontSize: 13, marginTop: 4 },
  heading: { fontSize: 28, fontWeight: '800', textAlign: 'center' },
  subheading: { fontSize: 15, textAlign: 'center', marginTop: 4, marginBottom: 24 },
  errorBox: { flexDirection: 'row', alignItems: 'center', backgroundColor: 'rgba(255,82,82,0.1)', padding: 12, borderRadius: 10, marginBottom: 16, borderWidth: 1 },
  errorText: { fontSize: 13, marginLeft: 8, flex: 1 },
  inputWrap: { flexDirection: 'row', alignItems: 'center', borderRadius: 14, paddingHorizontal: 16, marginBottom: 14, borderWidth: 1 },
  inputIcon: { marginRight: 8 },
  input: { flex: 1, fontSize: 15, paddingVertical: 14 },
  loginBtn: { marginTop: 8, marginBottom: 16 },
  regLink: { alignItems: 'center', paddingVertical: 8 },
  regText: { fontSize: 13 },
});
