import { useEffect, useState } from 'react';
import { api } from './api.js';

export function Logo() {
  return (
    <a className="logo" href="#/" aria-label="Starter Fullstack, home">
      <svg viewBox="0 0 28 28" width="28" height="28" aria-hidden="true">
        <rect x="3" y="4" width="22" height="5.5" rx="2.75" fill="var(--accent)" />
        <rect x="3" y="11.25" width="22" height="5.5" rx="2.75" fill="var(--accent)" opacity=".65" />
        <rect x="3" y="18.5" width="22" height="5.5" rx="2.75" fill="var(--accent)" opacity=".35" />
      </svg>
      <span>starter<b>/</b>fullstack</span>
    </a>
  );
}

export function ThemeToggle() {
  const flip = () => {
    const next = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
    document.documentElement.dataset.theme = next;
    localStorage.setItem('sf_theme', next);
  };
  return <button className="btn ghost icon" onClick={flip} aria-label="Switch between light and dark theme" title="Theme">
    <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
      <circle cx="12" cy="12" r="8.5" /><path d="M12 3.5v17" /><path d="M12 3.5a8.5 8.5 0 0 1 0 17z" fill="currentColor" />
    </svg>
  </button>;
}

// An API error as a message. Limits (429 / 413) get a calmer look than real failures.
export function Notice({ error, onClose }) {
  if (!error) return null;
  return (
    <div className={`notice ${error.limited ? 'limit' : 'fail'}`} role="alert">
      <span>{error.message}</span>
      {onClose && <button className="x" onClick={onClose} aria-label="Dismiss message">Dismiss</button>}
    </div>
  );
}

// "Demo" info from GET /api/demo: shared by the banner and the sign-up card.
export function useDemo() {
  const [demo, setDemo] = useState(null);
  useEffect(() => { api('/demo').then(setDemo).catch(() => setDemo({ demo: false })); }, []);
  return demo;
}

export function resetIn(ts) {
  const mins = Math.max(0, Math.round((ts * 1000 - Date.now()) / 60000));
  return mins >= 60 ? `${Math.floor(mins / 60)} h ${mins % 60} min` : `${mins} min`;
}

export function DemoBanner({ demo }) {
  if (!demo?.demo) return null;
  return (
    <div className="demo-banner" role="status">
      <strong>{demo.message}</strong>
      <span>Next reset in {resetIn(demo.next_reset)} ({new Date(demo.next_reset * 1000).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' })}).</span>
    </div>
  );
}
