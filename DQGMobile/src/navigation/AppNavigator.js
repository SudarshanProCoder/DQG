import React from 'react';
import { ActivityIndicator, View, StyleSheet } from 'react-native';
import { NavigationContainer } from '@react-navigation/native';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import { useAuth } from '../contexts/AuthContext';
import { useTheme } from '../contexts/ThemeContext';
import AnimatedTabBar from '../components/AnimatedTabBar';

import LoginScreen from '../screens/LoginScreen';
import RegisterScreen from '../screens/RegisterScreen';
import DashboardScreen from '../screens/DashboardScreen';
import AssignmentsScreen from '../screens/AssignmentsScreen';
import TestScreen from '../screens/TestScreen';
import TestResultScreen from '../screens/TestResultScreen';
import ResultsScreen from '../screens/ResultsScreen';
import ResultDetailScreen from '../screens/ResultDetailScreen';
import ProfileScreen from '../screens/ProfileScreen';
import StudyMaterialScreen from '../screens/StudyMaterialScreen';
import ChatbotScreen from '../screens/ChatbotScreen';

const Stack = createNativeStackNavigator();
const Tab = createBottomTabNavigator();
const ResultStack = createNativeStackNavigator();
const AssignStack = createNativeStackNavigator();

function ResultsStackScreen() {
  const { colors } = useTheme();
  return (
    <ResultStack.Navigator screenOptions={{ headerStyle: { backgroundColor: colors.bg }, headerTintColor: colors.textPrimary, headerTitleStyle: { fontWeight: '700' }, headerShadowVisible: false, contentStyle: { backgroundColor: colors.bg } }}>
      <ResultStack.Screen name="ResultsList" component={ResultsScreen} options={{ headerShown: false }} />
      <ResultStack.Screen name="ResultDetail" component={ResultDetailScreen} options={{ title: 'Result Details', headerTransparent: true }} />
    </ResultStack.Navigator>
  );
}

function AssignmentsStackScreen() {
  const { colors } = useTheme();
  return (
    <AssignStack.Navigator screenOptions={{ headerStyle: { backgroundColor: colors.bg }, headerTintColor: colors.textPrimary, headerTitleStyle: { fontWeight: '700' }, headerShadowVisible: false, contentStyle: { backgroundColor: colors.bg } }}>
      <AssignStack.Screen name="AssignmentsList" component={AssignmentsScreen} options={{ headerShown: false }} />
      <AssignStack.Screen name="TakeTest" component={TestScreen} options={{ headerShown: false, gestureEnabled: false }} />
      <AssignStack.Screen name="TestResult" component={TestResultScreen} options={{ headerShown: false, gestureEnabled: false }} />
      <AssignStack.Screen name="ResultDetail" component={ResultDetailScreen} options={{ title: 'Details', headerTransparent: true }} />
    </AssignStack.Navigator>
  );
}

function MainTabs() {
  return (
    <Tab.Navigator tabBar={(props) => <AnimatedTabBar {...props} />} screenOptions={{ headerShown: false }}>
      <Tab.Screen name="DashboardTab" component={DashboardScreen} />
      <Tab.Screen name="AssignmentsTab" component={AssignmentsStackScreen} />
      <Tab.Screen name="ResultsTab" component={ResultsStackScreen} />
      <Tab.Screen name="StudyTab" component={StudyMaterialScreen} />
      <Tab.Screen name="ChatTab" component={ChatbotScreen} />
      <Tab.Screen name="ProfileTab" component={ProfileScreen} />
    </Tab.Navigator>
  );
}

function AuthStack() {
  const { colors } = useTheme();
  return (
    <Stack.Navigator screenOptions={{ headerShown: false, contentStyle: { backgroundColor: colors.bg } }}>
      <Stack.Screen name="Login" component={LoginScreen} />
      <Stack.Screen name="Register" component={RegisterScreen} />
    </Stack.Navigator>
  );
}

export default function AppNavigator() {
  const { isAuthenticated, loading } = useAuth();
  const { colors } = useTheme();

  if (loading) return <View style={[s.loader, { backgroundColor: colors.bg }]}><ActivityIndicator size="large" color={colors.cyan} /></View>;

  return (
    <NavigationContainer>
      {isAuthenticated ? <MainTabs /> : <AuthStack />}
    </NavigationContainer>
  );
}

const s = StyleSheet.create({
  loader: { flex: 1, alignItems: 'center', justifyContent: 'center' },
});
