import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { api, apiError, TOKEN_KEY, tokenStore } from './api';
import i18n from './i18n';
import type { SessionUser } from './types';

interface AuthState {
  user: SessionUser | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<SessionUser>;
  register: (data: Record<string, unknown>) => Promise<SessionUser>;
  logout: () => void;
  refresh: () => Promise<void>;
}

const AuthContext = createContext<AuthState | null>(null);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<SessionUser | null>(null);
  const [loading, setLoading] = useState<boolean>(!!tokenStore.get());
  const qc = useQueryClient();

  const refresh = useCallback(async () => {
    if (!tokenStore.get()) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const { data } = await api.get<SessionUser>('/auth/me');
      setUser(data);
    } catch (e) {
      // Only a rejected token ends the session; a server that is briefly unreachable must not sign anyone out.
      if ([401, 403].includes(apiError(e).status)) tokenStore.clear();
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
    const onSignedOut = () => {
      setUser(null);
      qc.clear();
    };
    // Signing in or out in one tab applies to the others.
    const onStorage = (e: StorageEvent) => {
      if (e.key !== TOKEN_KEY && e.key !== null) return;
      qc.clear();
      refresh();
    };
    window.addEventListener('nutriai:signed-out', onSignedOut);
    window.addEventListener('storage', onStorage);
    return () => {
      window.removeEventListener('nutriai:signed-out', onSignedOut);
      window.removeEventListener('storage', onStorage);
    };
  }, [refresh, qc]);

  const accept = (token: string, u: SessionUser) => {
    tokenStore.set(token);
    qc.clear();
    setUser(u);
    if (u.preferred_language && !localStorage.getItem('nutriai_lang')) i18n.changeLanguage(u.preferred_language);
    return u;
  };

  const value = useMemo<AuthState>(() => ({
    user,
    loading,
    refresh,
    login: async (email, password) => {
      const { data } = await api.post('/auth/login', { email, password });
      return accept(data.token, data.user);
    },
    register: async (payload) => {
      const { data } = await api.post('/auth/register', payload);
      return accept(data.token, data.user);
    },
    logout: () => {
      tokenStore.clear();
      qc.clear();
      setUser(null);
    },
  }), [user, loading, refresh, qc]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
