import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import {
  getAuthConfig,
  getMe,
  loginAccount,
  registerAccount,
  setAuthToken,
} from '../services/api';
import type { AuthConfig, AuthMe } from '../types';

const TOKEN_STORAGE_KEY = 'giki_nexus_session';

interface AuthContextType {
  /** Server sign-in settings; null while loading. */
  config: AuthConfig | null;
  /** Signed-in user (with their profiles), or null. */
  user: AuthMe | null;
  login: (email: string, password: string) => Promise<AuthMe | null>;
  register: (name: string, email: string, password: string) => Promise<AuthMe | null>;
  signOut: () => void;
  refresh: () => Promise<AuthMe | null>;
  /** True when the signed-in user owns this profile (no ownership key needed). */
  ownsProfile: (profileId?: string | null) => boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

function readToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_STORAGE_KEY);
  } catch {
    return null;
  }
}

function writeToken(token: string | null) {
  try {
    if (token) localStorage.setItem(TOKEN_STORAGE_KEY, token);
    else localStorage.removeItem(TOKEN_STORAGE_KEY);
  } catch {
    // storage unavailable: session lasts for this page only
  }
}

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [config, setConfig] = useState<AuthConfig | null>(null);
  const [user, setUser] = useState<AuthMe | null>(null);

  const refresh = useCallback(async (): Promise<AuthMe | null> => {
    const token = readToken();
    setAuthToken(token);
    if (!token) {
      setUser(null);
      return null;
    }
    try {
      const me = await getMe();
      setUser(me);
      return me;
    } catch {
      writeToken(null);
      setAuthToken(null);
      setUser(null);
      return null;
    }
  }, []);

  useEffect(() => {
    getAuthConfig()
      .then(setConfig)
      .catch(() =>
        setConfig({
          enabled: false,
          password_enabled: true,
          smtp_configured: false,
          google_client_id: null,
          allowed_domain: null,
          require_sign_in: false,
        })
      );
    refresh();
  }, [refresh]);

  const login = useCallback(
    async (email: string, password: string): Promise<AuthMe | null> => {
      const session = await loginAccount({ email, password });
      writeToken(session.token);
      return refresh();
    },
    [refresh]
  );

  const register = useCallback(
    async (name: string, email: string, password: string): Promise<AuthMe | null> => {
      const session = await registerAccount({ name, email, password });
      writeToken(session.token);
      return refresh();
    },
    [refresh]
  );

  const signOut = useCallback(() => {
    writeToken(null);
    setAuthToken(null);
    setUser(null);
  }, []);

  const ownsProfile = useCallback(
    (profileId?: string | null) =>
      !!user && !!profileId && user.profiles.some((p) => p.id === profileId.trim()),
    [user]
  );

  return (
    <AuthContext.Provider value={{ config, user, login, register, signOut, refresh, ownsProfile }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
};
