import React, { createContext, useContext, useState, useEffect } from 'react';
import * as SecureStore from 'expo-secure-store';
import { authAPI, setLogoutCallback } from '../services/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(null);
  const [loading, setLoading] = useState(true);

  // Load saved token on mount
  useEffect(() => {
    (async () => {
      try {
        const savedToken = await SecureStore.getItemAsync('auth_token');
        const savedUser = await SecureStore.getItemAsync('auth_user');
        if (savedToken && savedUser) {
          setToken(savedToken);
          setUser(JSON.parse(savedUser));
        }
      } catch (e) {
        console.log('Failed to load auth state:', e);
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  // Register logout callback for 401 interceptor
  useEffect(() => {
    setLogoutCallback(() => {
      setUser(null);
      setToken(null);
    });
  }, []);

  const login = async (username, password) => {
    const res = await authAPI.login(username, password);
    const { token: jwt, user: userData } = res.data.data;
    await SecureStore.setItemAsync('auth_token', jwt);
    await SecureStore.setItemAsync('auth_user', JSON.stringify(userData));
    setToken(jwt);
    setUser(userData);
    return userData;
  };

  const register = async (data) => {
    const res = await authAPI.register(data);
    const { token: jwt, user: userData } = res.data.data;
    await SecureStore.setItemAsync('auth_token', jwt);
    await SecureStore.setItemAsync('auth_user', JSON.stringify(userData));
    setToken(jwt);
    setUser(userData);
    return userData;
  };

  const logout = async () => {
    await SecureStore.deleteItemAsync('auth_token');
    await SecureStore.deleteItemAsync('auth_user');
    setToken(null);
    setUser(null);
  };

  const updateUser = async (userData) => {
    setUser(userData);
    await SecureStore.setItemAsync('auth_user', JSON.stringify(userData));
  };

  return (
    <AuthContext.Provider value={{
      user, token, loading, login, register, logout, updateUser,
      isAuthenticated: !!token,
    }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
