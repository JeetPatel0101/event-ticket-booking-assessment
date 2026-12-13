import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { api, tokenStore } from './api';

const AuthContext = createContext(null);
const USER_KEY = 'tb_user';

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try { return tokenStore.get() ? JSON.parse(localStorage.getItem(USER_KEY)) : null; } catch { return null; }
  });

  const persist = useCallback((res) => {
    tokenStore.set(res.token);
    localStorage.setItem(USER_KEY, JSON.stringify(res.user));
    setUser(res.user);
  }, []);

  const updateUser = useCallback((next) => {
    localStorage.setItem(USER_KEY, JSON.stringify(next));
    setUser(next);
  }, []);

  const logout = useCallback(() => {
    tokenStore.clear();
    localStorage.removeItem(USER_KEY);
    setUser(null);
  }, []);

  useEffect(() => {
    window.addEventListener('auth:expired', logout);
    return () => window.removeEventListener('auth:expired', logout);
  }, [logout]);

  const value = useMemo(() => ({
    user,
    isAdmin: user?.role === 'admin',
    login: async (body) => persist(await api.login(body)),
    adminLinkLogin: async (secret, credentials) =>
      persist(await api.adminLinkLogin(secret, credentials)),
    register: async (body) => persist(await api.register(body)),
    updateUser,
    logout,
  }), [user, persist, updateUser, logout]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export const useAuth = () => useContext(AuthContext);
