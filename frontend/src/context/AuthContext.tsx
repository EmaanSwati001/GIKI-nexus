import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { getAuthConfig, getMe, setAuthToken, signInWithGoogle } from '../services/api';
import type { AuthConfig, AuthMe } from '../types';

const TOKEN_STORAGE_KEY = 'giki_nexus_session';

interface AuthContextType {
  /** Server sign-in settings; null while loading. */
  config: AuthConfig | null;
  /** Signed-in user (with their profiles), or null. */
  user: AuthMe | null;
  signIn: (googleCredential: string) => Promise<void>;
  signOut: () => void;
  refresh: () => Promise<void>;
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

  const refresh = useCallback(async () => {
    const token = readToken();
    setAuthToken(token);
    if (!token) {
      setUser(null);
      return;
    }
    try {
      setUser(await getMe());
    } catch {
      // Expired or invalid session
      writeToken(null);
      setAuthToken(null);
      setUser(null);
    }
  }, []);

  useEffect(() => {
    getAuthConfig()
      .then(setConfig)
      .catch(() => setConfig({ enabled: false, google_client_id: null, allowed_domain: null, require_sign_in: false }));
    refresh();
  }, [refresh]);

  const signIn = useCallback(async (credential: string) => {
    const session = await signInWithGoogle(credential);
    writeToken(session.token);
    await refresh();
  }, [refresh]);

  const signOut = useCallback(() => {
    writeToken(null);
    setAuthToken(null);
    setUser(null);
    window.google?.accounts?.id?.disableAutoSelect?.();
  }, []);

  const ownsProfile = useCallback(
    (profileId?: string | null) =>
      !!user && !!profileId && user.profiles.some((p) => p.id === profileId.trim()),
    [user]
  );

  return (
    <AuthContext.Provider value={{ config, user, signIn, signOut, refresh, ownsProfile }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
};
