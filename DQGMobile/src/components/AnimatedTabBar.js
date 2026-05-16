import React, { useRef, useEffect } from "react";
import {
  View,
  TouchableOpacity,
  Text,
  StyleSheet,
  Animated,
  Dimensions,
  Platform,
} from "react-native";
import { Ionicons } from "@expo/vector-icons";
import { BlurView } from "expo-blur";
import { useTheme } from "../contexts/ThemeContext";

const TAB_MARGIN = 16;

const TABS = [
  {
    name: "DashboardTab",
    icon: "grid",
    iconOutline: "grid-outline",
    label: "Home",
  },
  {
    name: "AssignmentsTab",
    icon: "document-text",
    iconOutline: "document-text-outline",
    label: "Tests",
  },
  {
    name: "ResultsTab",
    icon: "bar-chart",
    iconOutline: "bar-chart-outline",
    label: "Results",
  },
  {
    name: "StudyTab",
    icon: "book",
    iconOutline: "book-outline",
    label: "Study",
  },
  {
    name: "ChatTab",
    icon: "chatbubbles",
    iconOutline: "chatbubbles-outline",
    label: "AI Chat",
  },
  {
    name: "ProfileTab",
    icon: "person",
    iconOutline: "person-outline",
    label: "Profile",
  },
];

export default function AnimatedTabBar({ state, descriptors, navigation }) {
  const { isDark, colors } = useTheme();
  return (
    <View style={s.container}>
      <View style={[s.barOuter, { borderColor: colors.border }]}>
        {Platform.OS === "ios" ? (
          <BlurView
            intensity={isDark ? 60 : 80}
            tint={isDark ? "dark" : "light"}
            style={s.blurWrap}
          >
            <TabRow state={state} navigation={navigation} colors={colors} />
          </BlurView>
        ) : (
          <View style={[s.androidWrap, { backgroundColor: colors.tabBar }]}>
            <TabRow state={state} navigation={navigation} colors={colors} />
          </View>
        )}
      </View>
    </View>
  );
}

function TabRow({ state, navigation, colors }) {
  return (
    <View style={s.row}>
      {state.routes.map((route, idx) => {
        const isFocused = state.index === idx;
        const tab = TABS.find((t) => t.name === route.name) || TABS[idx];
        const onPress = () => {
          const event = navigation.emit({
            type: "tabPress",
            target: route.key,
            canPreventDefault: true,
          });
          if (!isFocused && !event.defaultPrevented)
            navigation.navigate(route.name);
        };
        return (
          <TabItem
            key={route.key}
            tab={tab}
            focused={isFocused}
            onPress={onPress}
            colors={colors}
          />
        );
      })}
    </View>
  );
}

function TabItem({ tab, focused, onPress, colors }) {
  const scaleAnim = useRef(new Animated.Value(1)).current;
  const labelWidth = useRef(new Animated.Value(focused ? 1 : 0)).current;
  const labelOpacity = useRef(new Animated.Value(focused ? 1 : 0)).current;
  const pillBgOpacity = useRef(new Animated.Value(focused ? 1 : 0)).current;

  // Dot: scale + opacity for lottie-style bounce
  const dotScale = useRef(new Animated.Value(focused ? 1 : 0)).current;
  const dotOpacity = useRef(new Animated.Value(focused ? 1 : 0)).current;

  useEffect(() => {
    Animated.parallel([
      // Label slide-in
      Animated.spring(labelWidth, {
        toValue: focused ? 1 : 0,
        friction: 7,
        tension: 140,
        useNativeDriver: false,
      }),
      Animated.timing(labelOpacity, {
        toValue: focused ? 1 : 0,
        duration: focused ? 200 : 80,
        useNativeDriver: false,
      }),

      // Pill background fade
      Animated.timing(pillBgOpacity, {
        toValue: focused ? 1 : 0,
        duration: 220,
        useNativeDriver: false,
      }),

      // Dot — spring bounce up when appearing, quick fade out when leaving
      Animated.spring(dotScale, {
        toValue: focused ? 1 : 0,
        friction: 5, // lower friction = more bounce (lottie feel)
        tension: 180,
        useNativeDriver: true,
      }),
      Animated.timing(dotOpacity, {
        toValue: focused ? 1 : 0,
        duration: focused ? 180 : 100,
        useNativeDriver: true,
      }),
    ]).start();
  }, [focused]);

  const handlePress = () => {
    Animated.sequence([
      Animated.timing(scaleAnim, {
        toValue: 0.87,
        duration: 65,
        useNativeDriver: true,
      }),
      Animated.spring(scaleAnim, {
        toValue: 1,
        friction: 4,
        tension: 220,
        useNativeDriver: true,
      }),
    ]).start();
    onPress();
  };

  const activeColor = colors.cyan;
  const inactiveColor = colors.textMuted;
  const iconColor = focused ? activeColor : inactiveColor;

  const animatedMaxWidth = labelWidth.interpolate({
    inputRange: [0, 1],
    outputRange: [0, 68],
  });

  return (
    <TouchableOpacity onPress={handlePress} activeOpacity={1} style={s.tabItem}>
      <Animated.View
        style={{ transform: [{ scale: scaleAnim }], alignItems: "center" }}
      >
        {/* Pill row: icon + animated label */}
        <Animated.View
          style={[
            s.pill,
            {
              backgroundColor: pillBgOpacity.interpolate({
                inputRange: [0, 1],
                outputRange: ["rgba(13,198,176,0)", "rgba(13,198,176,0.13)"],
              }),
            },
          ]}
        >
          <Ionicons
            name={focused ? tab.icon : tab.iconOutline}
            size={22}
            color={iconColor}
          />
        </Animated.View>

        {/* Dot — bouncy lottie-like spring */}
        <Animated.View
          style={[
            s.dot,
            { backgroundColor: activeColor },
            {
              opacity: dotOpacity,
              transform: [{ scale: dotScale }],
            },
          ]}
        />
      </Animated.View>
    </TouchableOpacity>
  );
}

const s = StyleSheet.create({
  container: {
    position: "absolute",
    bottom: 12,
    left: TAB_MARGIN,
    right: TAB_MARGIN,
  },
  barOuter: { borderRadius: 24, overflow: "hidden", borderWidth: 1 },
  blurWrap: { borderRadius: 24, overflow: "hidden" },
  androidWrap: { borderRadius: 24, overflow: "hidden" },
  row: {
    flexDirection: "row",
    paddingVertical: 7,
    paddingHorizontal: 4,
    alignItems: "center",
    justifyContent: "space-around",
  },
  tabItem: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
  },
  pill: {
    flexDirection: "row",
    alignItems: "center",
    borderRadius: 14,
    paddingVertical: 6,
    paddingHorizontal: 10,
    minHeight: 36,
  },
  label: {
    fontSize: 12,
    fontWeight: "700",
    letterSpacing: 0.1,
  },
  dot: {
    width: 4,
    height: 4,
    borderRadius: 2,
    marginTop: 3,
  },
});
