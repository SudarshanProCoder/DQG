import React, { useState, useEffect, useRef } from "react";
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  Alert,
  ActivityIndicator,
  Animated,
  Platform,
  Dimensions,
  AppState,
} from "react-native";
import { Ionicons } from "@expo/vector-icons";
import { LinearGradient } from "expo-linear-gradient";
import GradientBackground from "../components/GradientBackground";
import GlassCard from "../components/GlassCard";
import GradientButton from "../components/GradientButton";
import { useTheme } from "../contexts/ThemeContext";
import { studentAPI } from "../services/api";

const { width } = Dimensions.get("window");
const LABELS = ["A", "B", "C", "D"];
const KEYS = ["option_a", "option_b", "option_c", "option_d"];

export default function TestScreen({ route, navigation }) {
  const { assignmentId } = route.params;
  const { colors } = useTheme();
  const [testData, setTestData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [currentQ, setCurrentQ] = useState(0);
  const [answers, setAnswers] = useState({});
  const [submitting, setSubmitting] = useState(false);
  const [timer, setTimer] = useState(0);
  const [qTimer, setQTimer] = useState(30);
  const fadeAnim = useRef(new Animated.Value(1)).current;
  const [tabSwitchCount, setTabSwitchCount] = useState(0);
  const tabSwitchLogRef = useRef([]);
  const appStateRef = useRef(AppState.currentState);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const MAX_TAB_SWITCHES = 3;

  useEffect(() => {
    (async () => {
      try {
        const r = await studentAPI.getTest(assignmentId);
        setTestData(r.data.data);
      } catch (e) {
        Alert.alert("Error", e.response?.data?.error || "Load failed");
        navigation.goBack();
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  useEffect(() => {
    if (!testData || loading || submitting || isSubmitting) return;
    const i = setInterval(() => {
      setTimer((p) => p + 1);
      setQTimer((p) => (p > 0 ? p - 1 : 0));
    }, 1000);
    return () => clearInterval(i);
  }, [testData, loading, submitting, isSubmitting, currentQ]);

  // Handle per-question timeout
  useEffect(() => {
    if (qTimer === 0 && !loading && !submitting && !isSubmitting && testData) {
      if (currentQ < (testData.questions?.length || 0) - 1) {
        go(1);
      } else {
        // Last question - auto submit
        autoSubmit();
      }
    }
  }, [qTimer]);

  // Anti-cheat: AppState tab switch detection
  useEffect(() => {
    const subscription = AppState.addEventListener('change', async (nextAppState) => {
      if (
        appStateRef.current === 'active' &&
        (nextAppState === 'background' || nextAppState === 'inactive')
      ) {
        const newCount = tabSwitchCount + 1;
        setTabSwitchCount(newCount);
        tabSwitchLogRef.current.push(new Date().toISOString());
        
        if (newCount >= MAX_TAB_SWITCHES) {
          Alert.alert(
            '🚨 Final Warning',
            'Too many app switches! Your test is being submitted automatically.',
            [{ 
              text: 'OK', 
              onPress: async () => {
                if (!isSubmitting) {
                  await autoSubmit();
                }
              } 
            }],
            { cancelable: false }
          );
          // Force submit if they don't press OK
          setTimeout(() => {
             if (!isSubmitting) autoSubmit();
          }, 3000);
        } else {
          Alert.alert(
            '⚠️ Warning',
            `App switch detected (${newCount}/${MAX_TAB_SWITCHES})! Remaining warnings: ${MAX_TAB_SWITCHES - newCount}`,
            [{ text: 'OK' }],
          );
        }
      }
      appStateRef.current = nextAppState;
    });
    return () => subscription.remove();
  }, [tabSwitchCount, isSubmitting]);

  const autoSubmit = async () => {
    if (isSubmitting) return;
    setIsSubmitting(true);
    setSubmitting(true);
    try {
      const r = await studentAPI.submitTest(
        assignmentId,
        answers,
        timer,
        tabSwitchCount + 1, // Include this final switch
        tabSwitchLogRef.current,
      );
      navigation.replace("TestResult", { resultData: r.data.data });
    } catch (e) {
      console.error("Auto-submit failed:", e);
      navigation.goBack();
    }
  };

  const select = (qId, opt) => setAnswers((p) => ({ ...p, [qId]: opt }));

  const go = (dir) => {
    setQTimer(30); // Reset per-question timer
    Animated.sequence([
      Animated.timing(fadeAnim, {
        toValue: 0,
        duration: 100,
        useNativeDriver: true,
      }),
      Animated.timing(fadeAnim, {
        toValue: 1,
        duration: 150,
        useNativeDriver: true,
      }),
    ]).start();
    setTimeout(() => setCurrentQ((p) => p + dir), 100);
  };

  const submit = () => {
    const total = testData?.questions?.length || 0;
    const un = total - Object.keys(answers).length;
    Alert.alert(
      "Submit Test",
      un > 0 ? `${un} unanswered. Submit anyway?` : "Submit?",
      [
        { text: "Cancel", style: "cancel" },
        {
          text: "Submit",
          style: "destructive",
          onPress: async () => {
            setSubmitting(true);
            try {
              const r = await studentAPI.submitTest(
                assignmentId,
                answers,
                timer,
                tabSwitchCount,
                tabSwitchLogRef.current,
              );
              navigation.replace("TestResult", { resultData: r.data.data });
            } catch (e) {
              Alert.alert("Error", e.response?.data?.error || "Submit failed");
            } finally {
              setSubmitting(false);
            }
          },
        },
      ],
    );
  };

  const fmtTime = (s) =>
    `${Math.floor(s / 60)
      .toString()
      .padStart(2, "0")}:${(s % 60).toString().padStart(2, "0")}`;

  if (loading)
    return (
      <GradientBackground>
        <View style={s.center}>
          <ActivityIndicator size="large" color={colors.cyan} />
          <Text style={[s.loadText, { color: colors.textSecondary }]}>
            Loading test...
          </Text>
        </View>
      </GradientBackground>
    );
  if (!testData) return null;

  const qs = testData.questions || [];
  const q = qs[currentQ];
  const total = qs.length;
  const OPT_COLORS = [colors.cyan, colors.purple, colors.orange, colors.pink];

  return (
    <GradientBackground>
      <View style={s.container}>
        <View style={s.topBar}>
          <View>
            <Text
              style={[s.testTitle, { color: colors.textPrimary }]}
              numberOfLines={1}
            >
              {testData.test?.title || "Test"}
            </Text>
            <Text style={[s.qCount, { color: colors.textSecondary }]}>
              Question {currentQ + 1} of {total}
            </Text>
          </View>
          <View style={{ flexDirection: 'row', gap: 8 }}>
            <View
              style={[
                s.timerBadge,
                {
                  backgroundColor: colors.orange + "15",
                  borderColor: colors.orange + "25",
                },
              ]}
            >
              <Ionicons name="hourglass-outline" size={14} color={colors.orange} />
              <Text style={[s.timerText, { color: colors.orange, width: 28, textAlign: 'center' }]}>
                {qTimer}s
              </Text>
            </View>
          </View>
        </View>

        <View style={[s.progressBar, { backgroundColor: colors.border }]}>
          <LinearGradient
            colors={[colors.cyan, colors.purple]}
            start={{ x: 0, y: 0 }}
            end={{ x: 1, y: 0 }}
            style={[
              s.progressFill,
              { width: `${((currentQ + 1) / total) * 100}%` },
            ]}
          />
        </View>

        <ScrollView style={s.scroll} contentContainerStyle={s.scrollContent}>
          <Animated.View style={{ opacity: fadeAnim }}>
            <GlassCard style={s.qCard}>
              <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 6, marginBottom: 12 }}>
                {q?.topic && (
                  <View style={[s.badge, { backgroundColor: colors.purple + "18" }]}>
                    <Text style={[s.badgeText, { color: colors.purple }]}>
                      {q.topic}
                    </Text>
                  </View>
                )}
                {q?.bl_level && (
                  <View style={[s.badge, { backgroundColor: colors.cyan + "18" }]}>
                    <Text style={[s.badgeText, { color: colors.cyan }]}>
                      BL: {q.bl_level}
                    </Text>
                  </View>
                )}
                <View style={[s.badge, { backgroundColor: colors.orange + "18" }]}>
                  <Text style={[s.badgeText, { color: colors.orange }]}>
                    1 Mark
                  </Text>
                </View>
              </View>
              <Text style={[s.qText, { color: colors.textPrimary }]}>
                {q?.question_text || ""}
              </Text>
            </GlassCard>

            {KEYS.map((key, i) => {
              const letter = LABELS[i];
              const sel = answers[q?._id] === letter;
              return (
                <TouchableOpacity
                  key={key}
                  activeOpacity={0.7}
                  onPress={() => select(q?._id, letter)}
                >
                  <View
                    style={[
                      s.option,
                      {
                        borderColor: sel ? OPT_COLORS[i] : colors.border,
                        backgroundColor: sel
                          ? OPT_COLORS[i] + "10"
                          : colors.glass,
                      },
                    ]}
                  >
                    <View
                      style={[
                        s.optLetter,
                        {
                          backgroundColor: sel
                            ? OPT_COLORS[i] + "25"
                            : colors.glassMid,
                        },
                      ]}
                    >
                      <Text
                        style={[
                          s.optLetterText,
                          { color: sel ? OPT_COLORS[i] : colors.textMuted },
                        ]}
                      >
                        {letter}
                      </Text>
                    </View>
                    <Text
                      style={[
                        s.optText,
                        {
                          color: sel
                            ? colors.textPrimary
                            : colors.textSecondary,
                        },
                      ]}
                    >
                      {q?.[key] || ""}
                    </Text>
                    {sel && (
                      <Ionicons
                        name="checkmark-circle"
                        size={20}
                        color={OPT_COLORS[i]}
                      />
                    )}
                  </View>
                </TouchableOpacity>
              );
            })}
          </Animated.View>
        </ScrollView>

        <View
          style={[
            s.bottomBar,
            { backgroundColor: colors.bg, borderTopColor: colors.border },
          ]}
        >
          <View style={{ width: 60 }} /> {/* Spacer instead of Prev button */}
          <View
            style={[s.answeredBadge, { backgroundColor: colors.purple + "18" }]}
          >
            <Text style={[s.answeredText, { color: colors.purple }]}>
              {Object.keys(answers).length}/{total}
            </Text>
          </View>
          {tabSwitchCount > 0 && (
            <View
              style={[
                s.tabSwitchBadge,
                { backgroundColor: colors.red + "18", borderColor: colors.red + "30" },
              ]}
            >
              <Text style={[s.tabSwitchText, { color: colors.red }]}>
                ⚠ {tabSwitchCount}
              </Text>
            </View>
          )}
          {currentQ === total - 1 ? (
            <GradientButton
              title="Submit"
              onPress={submit}
              loading={submitting}
              variant="accent"
              style={s.submitBtn}
              textStyle={{ fontSize: 13 }}
            />
          ) : (
            <TouchableOpacity onPress={() => go(1)} style={s.navBtn}>
              <Text style={[s.navText, { color: colors.textPrimary }]}>
                Next
              </Text>
              <Ionicons
                name="chevron-forward"
                size={20}
                color={colors.textPrimary}
              />
            </TouchableOpacity>
          )}
        </View>
      </View>
    </GradientBackground>
  );
}

const s = StyleSheet.create({
  container: { flex: 1, paddingTop: 50, flexDirection: "column" },
  center: { flex: 1, alignItems: "center", justifyContent: "center" },
  loadText: { fontSize: 15, marginTop: 14 },
  topBar: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    paddingHorizontal: 16,
    paddingBottom: 10,
  },
  testTitle: { fontSize: 18, fontWeight: "700", maxWidth: width * 0.55 },
  qCount: { fontSize: 13, marginTop: 2 },
  timerBadge: {
    flexDirection: "row",
    alignItems: "center",
    paddingVertical: 6,
    paddingHorizontal: 14,
    borderRadius: 999,
    borderWidth: 1,
  },
  timerText: { fontSize: 14, fontWeight: "700", marginLeft: 4 },
  progressBar: {
    height: 3,
    marginHorizontal: 16,
    borderRadius: 2,
    overflow: "hidden",
    marginBottom: 10,
  },
  progressFill: { height: "100%", borderRadius: 2 },
  scroll: { flex: 1 },
  scrollContent: { paddingHorizontal: 16, paddingBottom: 16 },
  qCard: { marginBottom: 14 },
  badge: {
    paddingVertical: 3,
    paddingHorizontal: 10,
    borderRadius: 999,
  },
  badgeText: { fontSize: 11, fontWeight: "600" },
  qText: { fontSize: 15, lineHeight: 24, fontWeight: "500" },
  option: {
    flexDirection: "row",
    alignItems: "center",
    borderRadius: 14,
    padding: 14,
    marginBottom: 8,
    borderWidth: 1,
  },
  optLetter: {
    width: 34,
    height: 34,
    borderRadius: 10,
    alignItems: "center",
    justifyContent: "center",
    marginRight: 14,
  },
  optLetterText: { fontSize: 14, fontWeight: "700" },
  optText: { flex: 1, fontSize: 14, lineHeight: 20 },
  bottomBar: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderTopWidth: 1,
    paddingBottom: Platform.OS === "ios" ? 28 : 88, // ADD for safe area
  },
  navBtn: {
    flexDirection: "row",
    alignItems: "center",
    paddingVertical: 8,
    paddingHorizontal: 14,
  },
  disabled: { opacity: 0.3 },
  navText: { fontSize: 14, fontWeight: "600", marginHorizontal: 4 },
  answeredBadge: {
    paddingVertical: 4,
    paddingHorizontal: 14,
    borderRadius: 999,
  },
  answeredText: { fontSize: 13, fontWeight: "700" },
  tabSwitchBadge: {
    paddingVertical: 4,
    paddingHorizontal: 10,
    borderRadius: 999,
    borderWidth: 1,
    marginLeft: 6,
  },
  tabSwitchText: { fontSize: 11, fontWeight: "700" },
  submitBtn: { minWidth: 90 },
});
