import { useEffect, useRef, useState } from 'react';

type View = { kind: 'portal' | 'deck' | 'blank'; url: string; section?: string };

const POLL_MS = 1500;

function readParams(): { session: string; stateUrl: string } {
  const p = new URLSearchParams(window.location.search);
  return {
    session: p.get('session') || '',
    stateUrl: (p.get('stateUrl') || '').replace(/\/$/, ''),
  };
}

const DEFAULT_URL = `${window.location.origin}/dashboard`;
const DEFAULT_VIEW: View = { kind: 'portal', url: DEFAULT_URL, section: 'dashboard' };

export default function Mirror() {
  const { session, stateUrl } = readParams();
  const [view, setView] = useState<View>(DEFAULT_VIEW);
  const [error, setError] = useState<string | null>(null);
  const lastUrl = useRef<string>(DEFAULT_URL);

  useEffect(() => {
    if (!session || !stateUrl) {
      setError('Faltan parámetros ?session y ?stateUrl');
      return;
    }
    let cancelled = false;
    const poll = async () => {
      try {
        const res = await fetch(`${stateUrl}/view/${encodeURIComponent(session)}`, {
          cache: 'no-store',
          headers: { 'ngrok-skip-browser-warning': 'true' },
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = (await res.json()) as View;
        if (cancelled) return;
        const next = data.kind === 'blank' ? DEFAULT_VIEW : data;
        if (next.url !== lastUrl.current) {
          lastUrl.current = next.url;
          setView(next);
        }
        setError(null);
      } catch (e: any) {
        if (!cancelled) setError(String(e?.message || e));
      }
    };
    poll();
    const id = setInterval(poll, POLL_MS);
    return () => {
      cancelled = true;
      clearInterval(id);
    };
  }, [session, stateUrl]);

  return (
    <div style={{ position: 'fixed', inset: 0, background: '#111', color: '#fff' }}>
      <iframe
        src={view.url}
        title="mirror"
        style={{ width: '100%', height: '100%', border: 'none', background: '#fff' }}
        sandbox="allow-scripts allow-same-origin allow-forms allow-popups"
      />
      <div
        style={{
          position: 'absolute',
          bottom: 8,
          right: 12,
          padding: '4px 8px',
          background: 'rgba(0,0,0,0.55)',
          borderRadius: 4,
          fontSize: 11,
          fontFamily: 'ui-monospace, monospace',
        }}
      >
        {error ? `⚠ ${error}` : `${view.kind}${view.section ? ` · ${view.section}` : ''}`}
      </div>
    </div>
  );
}
