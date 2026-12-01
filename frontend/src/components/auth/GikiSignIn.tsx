import React, { useEffect, useRef, useState } from 'react';
import { LogOut } from 'lucide-react';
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
          text: 'signin',
          shape: 'rectangular',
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
      <div className="flex items-center gap-2 text-sm">
        <span className="hidden xl:inline text-slate-600 max-w-[12rem] truncate" title={user.email}>
          {user.name}
        </span>
        <span
          className="w-7 h-7 rounded-full bg-accent-100 text-accent-800 grid place-items-center text-xs font-semibold"
          title={user.email}
          aria-hidden
        >
          {user.name.split(/\s+/).map((w) => w[0]).slice(0, 2).join('').toUpperCase()}
        </span>
        <button onClick={signOut} className="btn-ghost px-2" title="Sign out" aria-label="Sign out">
          <LogOut className="w-4 h-4" />
        </button>
      </div>
    );
  }

  return (
    <div className="flex items-center gap-2" title={`Sign in with your @${config.allowed_domain || 'giki.edu.pk'} account`}>
      <div ref={buttonRef} data-testid="giki-signin-button" />
      {error && <span className="text-xs text-rose-600 max-w-[10rem]">{error}</span>}
    </div>
  );
};

export default GikiSignIn;
