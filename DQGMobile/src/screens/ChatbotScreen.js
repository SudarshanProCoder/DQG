import React, { useState, useRef, useCallback } from 'react';
import {
  View,
  Text,
  StyleSheet,
  TextInput,
  TouchableOpacity,
  FlatList,
  KeyboardAvoidingView,
  Platform,
  ActivityIndicator,
  Keyboard,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { useTheme } from '../contexts/ThemeContext';
import GradientBackground from '../components/GradientBackground';
import GlassCard from '../components/GlassCard';
import api from '../services/api';

const MAX_HISTORY = 50;

export default function ChatbotScreen() {
  const { colors } = useTheme();
  const [messages, setMessages] = useState([
    {
      id: '0',
      role: 'bot',
      text: "Hi! 👋 I'm your AI study assistant powered by Gemini. Ask me anything about your courses, concepts, or exam prep!",
      time: new Date(),
    },
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const flatListRef = useRef(null);

  const sendMessage = useCallback(async () => {
    const prompt = input.trim();
    if (!prompt || loading) return;
    Keyboard.dismiss();

    const userMsg = {
      id: Date.now().toString(),
      role: 'user',
      text: prompt,
      time: new Date(),
    };
    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setLoading(true);

    // Build context from last few messages
    const recentMsgs = messages.slice(-6);
    const context = recentMsgs
      .map((m) => `${m.role === 'user' ? 'Student' : 'AI'}: ${m.text}`)
      .join('\n');

    try {
      const res = await api.post('/student/chat', { prompt, context });
      const answer = res.data?.answer || "Sorry, I couldn't generate a response.";
      const botMsg = {
        id: (Date.now() + 1).toString(),
        role: 'bot',
        text: answer,
        time: new Date(),
      };
      setMessages((prev) => {
        const updated = [...prev, botMsg];
        return updated.length > MAX_HISTORY ? updated.slice(-MAX_HISTORY) : updated;
      });
    } catch (err) {
      const errText =
        err.response?.data?.error ||
        err.message ||
        'Failed to get response. Check your connection.';
      setMessages((prev) => [
        ...prev,
        { id: (Date.now() + 1).toString(), role: 'bot', text: `❌ ${errText}`, time: new Date() },
      ]);
    } finally {
      setLoading(false);
    }
  }, [input, loading, messages]);

  const renderMessage = ({ item }) => {
    const isUser = item.role === 'user';
    return (
      <View style={[s.msgRow, isUser ? s.msgRowRight : s.msgRowLeft]}>
        {!isUser && (
          <View style={[s.avatar, { backgroundColor: colors.purple + '20' }]}>
            <Ionicons name="sparkles" size={16} color={colors.purple} />
          </View>
        )}
        <GlassCard
          style={[
            s.bubble,
            isUser
              ? { backgroundColor: colors.purple + '18', borderColor: colors.purple + '30' }
              : { backgroundColor: colors.cyan + '10', borderColor: colors.cyan + '20' },
          ]}
        >
          <Text
            style={[
              s.msgText,
              { color: colors.textPrimary },
            ]}
            selectable
          >
            {item.text}
          </Text>
          <Text style={[s.msgTime, { color: colors.textMuted }]}>
            {item.time.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
          </Text>
        </GlassCard>
        {isUser && (
          <View style={[s.avatar, { backgroundColor: colors.cyan + '20' }]}>
            <Ionicons name="person" size={16} color={colors.cyan} />
          </View>
        )}
      </View>
    );
  };

  const quickPrompts = [
    '📖 Explain a concept',
    '🧠 Help me study',
    '📝 Exam tips',
    '🔬 Solve a problem',
  ];

  return (
    <GradientBackground>
      <KeyboardAvoidingView
        style={s.container}
        behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
        keyboardVerticalOffset={Platform.OS === 'ios' ? 90 : 0}
      >
        {/* Header */}
        <View style={[s.header, { borderBottomColor: colors.border }]}>
          <View style={[s.headerIcon, { backgroundColor: colors.purple + '20' }]}>
            <Ionicons name="sparkles" size={22} color={colors.purple} />
          </View>
          <View style={s.headerText}>
            <Text style={[s.headerTitle, { color: colors.textPrimary }]}>AI Study Assistant</Text>
            <Text style={[s.headerSub, { color: colors.textMuted }]}>Powered by Gemini Flash</Text>
          </View>
          <View style={[s.onlineDot, { backgroundColor: colors.green }]} />
        </View>

        {/* Messages */}
        <FlatList
          ref={flatListRef}
          data={messages}
          renderItem={renderMessage}
          keyExtractor={(item) => item.id}
          contentContainerStyle={s.messagesList}
          onContentSizeChange={() => flatListRef.current?.scrollToEnd({ animated: true })}
          onLayout={() => flatListRef.current?.scrollToEnd({ animated: false })}
          showsVerticalScrollIndicator={false}
        />

        {/* Quick prompts (show only when few messages) */}
        {messages.length <= 2 && (
          <View style={s.quickRow}>
            {quickPrompts.map((q, i) => (
              <TouchableOpacity
                key={i}
                style={[s.quickBtn, { borderColor: colors.border, backgroundColor: colors.glass }]}
                onPress={() => {
                  setInput(q.replace(/^[^\s]+ /, ''));
                }}
              >
                <Text style={[s.quickText, { color: colors.textSecondary }]}>{q}</Text>
              </TouchableOpacity>
            ))}
          </View>
        )}

        {/* Typing indicator */}
        {loading && (
          <View style={s.typingRow}>
            <View style={[s.typingDot, { backgroundColor: colors.purple }]} />
            <View style={[s.typingDot, { backgroundColor: colors.purple, opacity: 0.6 }]} />
            <View style={[s.typingDot, { backgroundColor: colors.purple, opacity: 0.3 }]} />
            <Text style={[s.typingText, { color: colors.textMuted }]}>AI is thinking...</Text>
          </View>
        )}

        {/* Input Bar */}
        <View style={[s.inputBar, { borderTopColor: colors.border, backgroundColor: colors.bg }]}>
          <TextInput
            style={[
              s.input,
              {
                color: colors.textPrimary,
                backgroundColor: colors.inputBg,
                borderColor: colors.border,
              },
            ]}
            value={input}
            onChangeText={setInput}
            placeholder="Ask anything..."
            placeholderTextColor={colors.textMuted}
            multiline
            maxLength={1000}
            returnKeyType="send"
            onSubmitEditing={sendMessage}
            blurOnSubmit={false}
            editable={!loading}
          />
          <TouchableOpacity
            style={[
              s.sendBtn,
              {
                backgroundColor: input.trim() ? colors.purple : colors.glass,
                opacity: input.trim() && !loading ? 1 : 0.5,
              },
            ]}
            onPress={sendMessage}
            disabled={!input.trim() || loading}
          >
            {loading ? (
              <ActivityIndicator size="small" color="#fff" />
            ) : (
              <Ionicons name="send" size={18} color="#fff" />
            )}
          </TouchableOpacity>
        </View>
      </KeyboardAvoidingView>
    </GradientBackground>
  );
}

const s = StyleSheet.create({
  container: { flex: 1 },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 16,
    paddingTop: Platform.OS === 'ios' ? 56 : 16,
    paddingBottom: 14,
    borderBottomWidth: 1,
  },
  headerIcon: {
    width: 40,
    height: 40,
    borderRadius: 12,
    alignItems: 'center',
    justifyContent: 'center',
  },
  headerText: { flex: 1, marginLeft: 12 },
  headerTitle: { fontSize: 17, fontWeight: '800' },
  headerSub: { fontSize: 11, marginTop: 1 },
  onlineDot: { width: 8, height: 8, borderRadius: 4, marginRight: 4 },
  messagesList: { paddingHorizontal: 12, paddingTop: 16, paddingBottom: 100 },
  msgRow: { flexDirection: 'row', marginBottom: 14, alignItems: 'flex-end' },
  msgRowLeft: { justifyContent: 'flex-start' },
  msgRowRight: { justifyContent: 'flex-end' },
  avatar: {
    width: 30,
    height: 30,
    borderRadius: 15,
    alignItems: 'center',
    justifyContent: 'center',
    marginHorizontal: 6,
  },
  bubble: {
    maxWidth: '72%',
    paddingHorizontal: 14,
    paddingVertical: 10,
    borderRadius: 16,
    borderWidth: 1,
  },
  msgText: { fontSize: 14, lineHeight: 20 },
  msgTime: { fontSize: 10, marginTop: 4, textAlign: 'right' },
  quickRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    paddingHorizontal: 12,
    gap: 8,
    marginBottom: 8,
  },
  quickBtn: {
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 20,
    borderWidth: 1,
  },
  quickText: { fontSize: 12, fontWeight: '600' },
  typingRow: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 20,
    paddingVertical: 6,
    gap: 4,
  },
  typingDot: { width: 6, height: 6, borderRadius: 3 },
  typingText: { fontSize: 12, marginLeft: 6 },
  inputBar: {
    flexDirection: 'row',
    alignItems: 'flex-end',
    paddingHorizontal: 12,
    paddingVertical: 10,
    paddingBottom: Platform.OS === 'ios' ? 95 : 85, // Lifted above floating tab bar
    borderTopWidth: 1,
    gap: 8,
  },
  input: {
    flex: 1,
    borderRadius: 20,
    borderWidth: 1,
    paddingHorizontal: 16,
    paddingVertical: Platform.OS === 'ios' ? 10 : 8,
    fontSize: 14,
    maxHeight: 100,
  },
  sendBtn: {
    width: 42,
    height: 42,
    borderRadius: 21,
    alignItems: 'center',
    justifyContent: 'center',
  },
});
