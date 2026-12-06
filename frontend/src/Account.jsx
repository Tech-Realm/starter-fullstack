import { useEffect, useState } from 'react';
import { api } from './api.js';
import { useAuth } from './session.js';
import { Notice } from './ui.jsx';

export default function Account() {
  const { user, signOut } = useAuth();
  return (
    <div className="board">
      <div className="board-head"><h1>Account</h1><p className="muted">{user.email}</p></div>
      <Stats />
      <DeleteAccount onDeleted={signOut} />
    </div>
  );
}

// Demo mode: everyone sees a read-only, masked view. Normal mode: only the admin, with a delete action.
function Stats() {
  const [s, setS] = useState(null);
  const [error, setError] = useState(null);
  const load = () => api('/admin/stats').then(setS).catch((e) => (e.status === 403 ? setS(false) : setError(e)));
  useEffect(() => { load(); }, []);
  if (s === false) return null; // not an admin: the panel does not exist for you
  const del = async (id) => { try { await api(`/admin/users/${id}`, { method: 'DELETE' }); load(); } catch (e) { setError(e); } };
  return (
    <section className="card panel" aria-labelledby="stats-h">
      <h2 id="stats-h">{s?.read_only ? 'Demo admin (read-only)' : 'Admin'}</h2>
      <Notice error={error} />
      {s && <>
        <dl className="stats">
          {[['Users', s.users], ['Tasks', s.tasks], ['Done', s.done], ['Sign-ups, 24 h', s.signups_24h]].map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}
        </dl>
        <h3>Newest accounts{s.read_only && ' (emails masked)'}</h3>
        <ul className="recent">{s.recent.map((u) => (
          <li key={u.id}><code>{u.email}</code>{!s.read_only && <button className="btn ghost sm danger" onClick={() => del(u.id)} aria-label={`Delete user ${u.email}`}>Delete</button>}</li>))}</ul>
      </>}
      {!s && !error && <p className="muted">Loading…</p>}
    </section>
  );
}

function DeleteAccount({ onDeleted }) {
  const [open, setOpen] = useState(false);
  const [password, setPassword] = useState('');
  const [error, setError] = useState(null);
  async function submit(e) {
    e.preventDefault();
    try { await api('/auth/account', { method: 'DELETE', body: { password } }); onDeleted(); } catch (err) { setError(err); }
  }
  return (
    <section className="card panel" aria-labelledby="del-h">
      <h2 id="del-h">Delete account</h2>
      <p>This removes your account, your sessions and all your tasks. It cannot be undone.</p>
      {!open ? <button className="btn danger-solid" onClick={() => setOpen(true)}>Delete my account…</button> : (
        <form className="form" onSubmit={submit}>
          <label>Confirm with your password
            <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required autoFocus />
          </label>
          <Notice error={error} />
          <div className="actions"><button className="btn danger-solid">Delete forever</button><button type="button" className="btn" onClick={() => setOpen(false)}>Keep my account</button></div>
        </form>)}
    </section>
  );
}
