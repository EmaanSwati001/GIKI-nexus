import React, { useEffect, useRef, useState } from 'react';
import { LogOut, UserCheck } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';

const GIS_SCRIPT_SRC = 'https://accounts.google.com/gsi/client';

declare global {
  interface Window {
    google?: any;
  }
}

let gisScriptPromise: Promise<void> | null = null;

function loadGoogleIdentityServices(): Promise<void> {
  if (window.google?.accounts?.id) return Promise.resolve();
  if (!gisScriptPromise) {
    gisScriptPromise = new Promise((resolve, reject) => {
      const script = document.createElement('script');
      script.src = GIS_SCRIPT_SRC;
      script.async = true;
      script.defer = true;
      script.onload = () => resolve();
      script.onerror = () => {
        gisScriptPromise = null;
        reject(new Error('Could not load Google sign-in.'));
      };
      document.head.appendChild(script);
    });
  }
  return gisScriptPromise;
}

/**
 * "Sign in with Google" for GIKI accounts. Renders nothing when the server has
 * sign-in turned off (no GOOGLE_CLIENT_ID), so ownership keys remain the only option.
 */
export const GikiSignIn: React.FC = () => {
  const { config, user, signIn, signOut } = useAuth();
  const buttonRef = useRef<HTMLDivElement>(null);
  const [error, setError] = useState<string | null>(null);

  const clientId = config?.enabled ? config.google_client_id : null;

  useEffect(() => {
    if (!clientId || user || !buttonRef.current) return;
    let cancelled = false;
    loadGoogleIdentityServices()
      .then(() => {
        if (cancelled || !buttonRef.current) return;
        window.google.accounts.id.initialize({
          client_id: clientId,
          hd: config?.allowed_domain || undefined,
          callback: async (resp: { credential: string }) => {
            setError(null);
            try {
              await signIn(resp.credential);
            } catch (err: any) {
              setError(err.message || 'Sign-in failed');
            }
          },
        });
        window.google.accounts.id.renderButton(buttonRef.current, {
          theme: 'outline',
          size: 'medium',
          text: 'signin_with',
          width: 200,
        });
      })
      .catch((err) => setError(err.message));
    return () => {
      cancelled = true;
    };
  }, [clientId, user, config?.allowed_domain, signIn]);

  if (!config?.enabled) return null;

  if (user) {
    return (
      <div className="px-3 py-2 rounded-lg bg-emerald-50 border border-emerald-200 text-[11px] space-y-1">
        <div className="flex items-center gap-1.5 text-emerald-800 font-semibold">
          <UserCheck className="w-3.5 h-3.5" />
          <span className="truncate" title={user.email}>{user.name}</span>
        </div>
        <div className="text-emerald-700/80 truncate">{user.email}</div>
        <button
          onClick={signOut}
          className="flex items-center gap-1 text-emerald-800 hover:text-emerald-950 font-medium"
        >
          <LogOut className="w-3 h-3" /> Sign out
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-1">
      <div ref={buttonRef} data-testid="giki-signin-button" />
      <p className="text-[10px] text-slate-400 px-1">
        Use your @{config.allowed_domain || 'giki.edu.pk'} account
      </p>
      {error && <p className="text-[10px] text-rose-600 px-1">{error}</p>}
    </div>
  );
};

export default GikiSignIn;
