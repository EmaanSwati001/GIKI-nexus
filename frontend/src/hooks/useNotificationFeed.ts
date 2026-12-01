import { useCallback, useEffect, useMemo, useState } from 'react';
import { getNotifications, markNotificationsRead } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { useSaved } from '../context/SavedContext';
import type { AppNotification } from '../types';

export interface FeedItem extends AppNotification {
  profileId: string;
  profileLabel: string;
}

interface Identity {
  profileId: string;
  label: string;
  key: string; // '' when acting through sign-in
}

const POLL_MS = 60_000;

/**
 * Notifications for every profile this browser can act as: profiles whose
 * ownership key is saved here, plus the signed-in user's profiles.
 */
export function useNotificationFeed(poll = true) {
  const { storedKeys } = useSaved();
  const { user } = useAuth();
  const [items, setItems] = useState<FeedItem[]>([]);
  const [unread, setUnread] = useState(0);
  const [loading, setLoading] = useState(false);

  const identities = useMemo<Identity[]>(() => {
    const byId = new Map<string, Identity>();
    for (const k of storedKeys) {
      if (k.entityType === 'profile') byId.set(k.entityId, { profileId: k.entityId, label: k.title, key: k.key });
    }
    for (const p of user?.profiles || []) {
      if (!byId.has(p.id)) byId.set(p.id, { profileId: p.id, label: p.display_name, key: '' });
    }
    return Array.from(byId.values());
  }, [storedKeys, user]);

  const load = useCallback(async () => {
    if (identities.length === 0) {
      setItems([]);
      setUnread(0);
      return;
    }
    setLoading(true);
    const results = await Promise.all(
      identities.map((id) =>
        getNotifications(id.profileId, id.key)
          .then((res) => ({ id, res }))
          .catch(() => null) // deleted profile or stale key: skip it
      )
    );
    const merged: FeedItem[] = [];
    let unreadTotal = 0;
    for (const r of results) {
      if (!r) continue;
      unreadTotal += r.res.unread_count;
      for (const n of r.res.items) merged.push({ ...n, profileId: r.id.profileId, profileLabel: r.id.label });
    }
    merged.sort((a, b) => b.created_at.localeCompare(a.created_at));
    setItems(merged);
    setUnread(unreadTotal);
    setLoading(false);
  }, [identities]);

  useEffect(() => {
    load();
    if (!poll) return;
    const timer = window.setInterval(load, POLL_MS);
    return () => window.clearInterval(timer);
  }, [load, poll]);

  const markAllRead = useCallback(async () => {
    await Promise.all(
      identities.map((id) => markNotificationsRead(id.profileId, id.key).catch(() => null))
    );
    await load();
  }, [identities, load]);

  return { items, unread, loading, reload: load, markAllRead, hasIdentities: identities.length > 0 };
}
