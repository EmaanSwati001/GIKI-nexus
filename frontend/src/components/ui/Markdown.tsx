import React from 'react';
import { Link } from 'react-router-dom';

/**
 * Minimal, safe Markdown for assistant answers: headings, paragraphs, bullet and
 * numbered lists, **bold**, *italic*, `code` and [links](url). Builds React
 * elements (no innerHTML); links are limited to http(s) and in-app paths.
 */

function safeHref(url: string): string | null {
  const u = url.trim();
  if (/^https?:\/\//i.test(u)) return u;
  if (u.startsWith('/') && !u.startsWith('//')) return u;
  return null;
}

function inline(text: string, keyBase: string): React.ReactNode[] {
  const out: React.ReactNode[] = [];
  const re = /\[([^\]]+)\]\(([^)\s]+)\)|\*\*([^*]+)\*\*|`([^`]+)`|\*([^*\s][^*]*)\*/g;
  let last = 0;
  let m: RegExpExecArray | null;
  let i = 0;
  while ((m = re.exec(text))) {
    if (m.index > last) out.push(text.slice(last, m.index));
    const key = `${keyBase}-${i++}`;
    if (m[1] !== undefined) {
      const href = safeHref(m[2]);
      if (!href) out.push(m[1]);
      else if (href.startsWith('/')) out.push(<Link key={key} to={href} className="link">{m[1]}</Link>);
      else
        out.push(
          <a key={key} href={href} target="_blank" rel="noopener noreferrer" className="link">
            {m[1]}
          </a>
        );
    } else if (m[3] !== undefined) {
      out.push(<strong key={key} className="font-semibold text-slate-900">{inline(m[3], key)}</strong>);
    } else if (m[4] !== undefined) {
      out.push(<code key={key} className="code bg-slate-100 px-1 rounded">{m[4]}</code>);
    } else if (m[5] !== undefined) {
      out.push(<em key={key}>{m[5]}</em>);
    }
    last = re.lastIndex;
  }
  if (last < text.length) out.push(text.slice(last));
  return out;
}

export const Markdown: React.FC<{ text: string; className?: string }> = ({ text, className = '' }) => {
  const lines = text.replace(/\r\n/g, '\n').split('\n');
  const blocks: React.ReactNode[] = [];
  let i = 0;
  let k = 0;
  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) {
      i++;
      continue;
    }
    if (/^\s*---+\s*$/.test(line)) {
      blocks.push(<hr key={k++} className="my-4 border-slate-200" />);
      i++;
      continue;
    }
    const heading = /^(#{1,4})\s+(.*)$/.exec(line);
    if (heading) {
      const level = heading[1].length;
      const cls =
        level <= 2
          ? 'font-display text-lg font-semibold text-slate-900 mt-5 first:mt-0'
          : level === 3
          ? 'font-semibold text-base text-slate-900 mt-4 first:mt-0'
          : 'text-sm font-semibold text-slate-800 mt-3 first:mt-0';
      blocks.push(<p key={k++} className={cls}>{inline(heading[2], `h${k}`)}</p>);
      i++;
      continue;
    }
    if (/^\s*([-*•])\s+/.test(line)) {
      type ListItem = { text: string; details: string[]; subitems: string[] };
      const items: ListItem[] = [];
      const baseIndent = (line.match(/^(\s*)/)?.[1] || '').length;
      while (i < lines.length) {
        const cur = lines[i];
        const bulletMatch = /^(\s*)([-*•])\s+(.*)$/.exec(cur);
        if (bulletMatch) {
          const indent = bulletMatch[1].length;
          if (indent > baseIndent && items.length > 0) {
            items[items.length - 1].subitems.push(bulletMatch[3]);
          } else {
            items.push({ text: bulletMatch[3], details: [], subitems: [] });
          }
          i++;
          continue;
        }
        // Indented continuation line belonging to the preceding bullet
        if (/^\s{2,}\S/.test(cur) && !/^\s*(#{1,4}\s|\d+[.)]\s|---+\s*$)/.test(cur) && items.length > 0) {
          items[items.length - 1].details.push(cur.trim());
          i++;
          continue;
        }
        break;
      }
      blocks.push(
        <ul key={k++} className="list-disc pl-5 space-y-2 mt-2">
          {items.map((it, j) => (
            <li key={j}>
              <div>{inline(it.text, `u${k}-${j}`)}</div>
              {it.details.map((d, dIdx) => (
                <p key={dIdx} className="text-sm text-slate-600 mt-0.5">
                  {inline(d, `ud${k}-${j}-${dIdx}`)}
                </p>
              ))}
              {it.subitems.length > 0 && (
                <ul className="list-disc pl-5 space-y-1 mt-1 text-sm text-slate-600">
                  {it.subitems.map((sub, sIdx) => (
                    <li key={sIdx}>{inline(sub, `us${k}-${j}-${sIdx}`)}</li>
                  ))}
                </ul>
              )}
            </li>
          ))}
        </ul>
      );
      continue;
    }
    if (/^\s*\d+[.)]\s+/.test(line)) {
      const items: string[] = [];
      while (i < lines.length && /^\s*\d+[.)]\s+/.test(lines[i])) items.push(lines[i++].replace(/^\s*\d+[.)]\s+/, ''));
      blocks.push(
        <ol key={k++} className="list-decimal pl-5 space-y-1.5 mt-2">
          {items.map((it, j) => <li key={j}>{inline(it, `o${k}-${j}`)}</li>)}
        </ol>
      );
      continue;
    }
    const para: string[] = [];
    while (i < lines.length && lines[i].trim() && !/^(#{1,4}\s|\s*[-*•]\s|\s*\d+[.)]\s|\s*---+\s*$)/.test(lines[i])) para.push(lines[i++].trim());
    blocks.push(<p key={k++} className="mt-2 first:mt-0">{inline(para.join(' '), `p${k}`)}</p>);
  }
  return <div className={`text-slate-700 leading-relaxed ${className}`}>{blocks}</div>;
};

export default Markdown;
