import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Plus, X } from 'lucide-react';

export interface TagAutocompleteInputProps {
  value: string[];
  onChange: (next: string[]) => void;
  suggestions: string[];
  placeholder?: string;
  allowOther?: boolean;
  compact?: boolean;
  ariaLabel?: string;
}

/**
 * LinkedIn-style tag input with live autocomplete suggestions and an explicit
 * "Other: Add <value>" option for custom entries not in the catalog.
 * Also splits comma-separated text cleanly on blur/paste.
 */
export const TagAutocompleteInput: React.FC<TagAutocompleteInputProps> = ({
  value,
  onChange,
  suggestions,
  placeholder = 'Type to search or add…',
  allowOther = true,
  compact = false,
  ariaLabel,
}) => {
  const [query, setQuery] = useState('');
  const [open, setOpen] = useState(false);
  const [highlightIdx, setHighlightIdx] = useState(0);
  const containerRef = useRef<HTMLDivElement>(null);

  const selectedLower = useMemo(
    () => new Set(value.map((v) => v.trim().toLowerCase())),
    [value]
  );

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    const available = suggestions.filter((s) => !selectedLower.has(s.toLowerCase()));
    if (!q) return available.slice(0, 8);
    const starts = available.filter((s) => s.toLowerCase().startsWith(q));
    const contains = available.filter(
      (s) => !s.toLowerCase().startsWith(q) && s.toLowerCase().includes(q)
    );
    return [...starts, ...contains].slice(0, 8);
  }, [query, suggestions, selectedLower]);

  const trimmedQuery = query.trim();
  const exactInSelected = trimmedQuery && selectedLower.has(trimmedQuery.toLowerCase());
  const exactInFiltered =
    trimmedQuery && filtered.some((s) => s.toLowerCase() === trimmedQuery.toLowerCase());
  const showOtherOption =
    allowOther && Boolean(trimmedQuery) && !exactInSelected && !exactInFiltered;

  const totalOptions = filtered.length + (showOtherOption ? 1 : 0);

  useEffect(() => {
    setHighlightIdx(0);
  }, [query, open]);

  useEffect(() => {
    const onDocDown = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener('mousedown', onDocDown);
    return () => document.removeEventListener('mousedown', onDocDown);
  }, []);

  const addTags = (rawItems: string[]) => {
    const next = [...value];
    const seen = new Set(next.map((x) => x.trim().toLowerCase()));
    for (const raw of rawItems) {
      const clean = raw.trim();
      if (clean && !seen.has(clean.toLowerCase())) {
        seen.add(clean.toLowerCase());
        next.push(clean);
      }
    }
    if (next.length !== value.length) {
      onChange(next);
    }
  };

  const commitText = (raw: string) => {
    const parts = raw
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);
    if (parts.length > 0) {
      addTags(parts);
    }
    setQuery('');
  };

  const removeTag = (tag: string) => {
    onChange(value.filter((v) => v !== tag));
  };

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = e.target.value;
    if (val.includes(',')) {
      const parts = val.split(',');
      const completed = parts.slice(0, -1).map((s) => s.trim()).filter(Boolean);
      if (completed.length > 0) addTags(completed);
      setQuery(parts[parts.length - 1]);
    } else {
      setQuery(val);
    }
    setOpen(true);
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'ArrowDown' && totalOptions > 0) {
      e.preventDefault();
      setOpen(true);
      setHighlightIdx((i) => (i + 1) % totalOptions);
      return;
    }
    if (e.key === 'ArrowUp' && totalOptions > 0) {
      e.preventDefault();
      setOpen(true);
      setHighlightIdx((i) => (i - 1 + totalOptions) % totalOptions);
      return;
    }
    if (e.key === 'Enter') {
      if (open && totalOptions > 0) {
        e.preventDefault();
        if (highlightIdx < filtered.length) {
          addTags([filtered[highlightIdx]]);
          setQuery('');
        } else if (showOtherOption) {
          commitText(trimmedQuery);
        }
        return;
      }
      if (trimmedQuery) {
        e.preventDefault();
        commitText(trimmedQuery);
      }
      return;
    }
    if (e.key === 'Escape') {
      setOpen(false);
      return;
    }
    if (e.key === 'Backspace' && !query && value.length > 0) {
      removeTag(value[value.length - 1]);
    }
  };

  const handleBlur = () => {
    if (query.trim()) {
      commitText(query);
    }
    setOpen(false);
  };

  return (
    <div ref={containerRef} className="relative">
      {value.length > 0 && (
        <div className="flex flex-wrap gap-1.5 mb-2">
          {value.map((tag) => (
            <span
              key={tag}
              className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium bg-accent-50 text-accent-900 border border-accent-200"
            >
              <span>{tag}</span>
              <button
                type="button"
                onClick={() => removeTag(tag)}
                className="text-accent-600 hover:text-accent-900 rounded-full p-0.5"
                aria-label={`Remove ${tag}`}
              >
                <X className="w-3 h-3" />
              </button>
            </span>
          ))}
        </div>
      )}

      <input
        type="text"
        value={query}
        onChange={handleInputChange}
        onFocus={() => setOpen(true)}
        onBlur={handleBlur}
        onKeyDown={handleKeyDown}
        placeholder={value.length > 0 ? 'Add another…' : placeholder}
        aria-label={ariaLabel}
        className={`input-field text-sm ${compact ? 'py-1.5' : 'py-2'}`}
        autoComplete="off"
      />

      {open && totalOptions > 0 && (
        <ul
          role="listbox"
          className="absolute z-30 left-0 right-0 mt-1 max-h-56 overflow-y-auto rounded-lg border border-slate-200 bg-white shadow-lg py-1 text-sm"
        >
          {filtered.map((item, idx) => (
            <li key={item}>
              <button
                type="button"
                onMouseDown={(e) => {
                  e.preventDefault();
                  addTags([item]);
                  setQuery('');
                  setOpen(true);
                }}
                className={`w-full text-left px-3 py-2 flex items-center justify-between transition-colors ${
                  highlightIdx === idx
                    ? 'bg-accent-50 text-accent-900 font-medium'
                    : 'text-slate-700 hover:bg-slate-50'
                }`}
              >
                <span>{item}</span>
                <span className="text-[11px] text-slate-400">Suggested</span>
              </button>
            </li>
          ))}

          {showOtherOption && (
            <li className={filtered.length > 0 ? 'border-t border-slate-100 mt-0.5 pt-0.5' : ''}>
              <button
                type="button"
                onMouseDown={(e) => {
                  e.preventDefault();
                  commitText(trimmedQuery);
                  setOpen(true);
                }}
                className={`w-full text-left px-3 py-2 flex items-center gap-2 transition-colors ${
                  highlightIdx === filtered.length
                    ? 'bg-accent-50 text-accent-900 font-medium'
                    : 'text-accent-700 hover:bg-slate-50'
                }`}
              >
                <Plus className="w-3.5 h-3.5 shrink-0" />
                <span>
                  Other: Add &ldquo;<strong>{trimmedQuery}</strong>&rdquo;
                </span>
              </button>
            </li>
          )}
        </ul>
      )}
    </div>
  );
};

export default TagAutocompleteInput;
