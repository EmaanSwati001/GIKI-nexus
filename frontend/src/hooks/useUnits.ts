import { useEffect, useState } from 'react';
import { getUnits } from '../services/api';
import type { Unit } from '../types';

// Units rarely change; fetch once per page load and share.
let cache: Unit[] | null = null;
let pending: Promise<Unit[]> | null = null;

function loadUnits(): Promise<Unit[]> {
  if (cache) return Promise.resolve(cache);
  if (!pending) {
    pending = getUnits()
      .then((u) => (cache = u))
      .catch(() => {
        pending = null;
        return [];
      });
  }
  return pending;
}

/** All academic units plus helpers to show names instead of raw ids like "dche". */
export function useUnits() {
  const [units, setUnits] = useState<Unit[]>(cache || []);
  useEffect(() => {
    let alive = true;
    loadUnits().then((u) => alive && setUnits(u));
    return () => {
      alive = false;
    };
  }, []);

  const byId = (id?: string | null) => units.find((u) => u.id === id);
  return {
    units,
    /** Short name, e.g. "FCSE" (falls back to the upper-cased id). */
    short: (id?: string | null) => (id ? byId(id)?.short || id.toUpperCase() : ''),
    /** Full name, e.g. "Faculty of Computer Science and Engineering". */
    name: (id?: string | null) => (id ? byId(id)?.name || id.toUpperCase() : ''),
  };
}
