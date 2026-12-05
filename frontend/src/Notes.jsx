import { useEffect, useState } from 'react';
import { api } from './api.js';

// The main screen after sign-in: a per-user list of notes stored in SQLite.
export default function Notes({ user }) {
  const [notes, setNotes] = useState([]);
  const [title, setTitle] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    api('/notes').then(setNotes).catch((e) => setError(e.message));
  }, []);

  const add = async (e) => {
    e.preventDefault();
    if (!title.trim()) return;
    try {
      const n = await api('/notes', { method: 'POST', body: { title } });
      setNotes([n, ...notes]);
      setTitle('');
    } catch (err) { setError(err.message); }
  };
  const toggle = async (n) => {
    const u = await api(`/notes/${n.id}`, { method: 'PATCH', body: { done: !n.done } });
    setNotes(notes.map((x) => (x.id === n.id ? u : x)));
  };
  const remove = async (n) => {
    await api(`/notes/${n.id}`, { method: 'DELETE' });
    setNotes(notes.filter((x) => x.id !== n.id));
  };

  const open = notes.filter((n) => !n.done).length;

  return (
    <main className="wrap board">
      <div className="board-head">
        <div>
          <p className="eyebrow rise">Signed in as {user.email}</p>
          <h1 className="rise d1">Your notes</h1>
        </div>
        <div className="stats rise d2">
          <div><span className="num accent">{open}</span><span className="mono muted">open</span></div>
          <div><span className="num">{notes.length - open}</span><span className="mono muted">done</span></div>
        </div>
      </div>
      <form className="add rise d2" onSubmit={add}>
        <input placeholder="Write a note and press Enter" value={title} onChange={(e) => setTitle(e.target.value)} aria-label="New note" />
        <button className="btn primary">Add</button>
      </form>
      {error && <p className="error" role="alert">{error}</p>}
      {notes.length === 0 ? (
        <div className="empty card rise d3">
          <h3>Nothing here yet</h3>
          <p className="muted">Add your first note above. It is saved in SQLite (<code>data/app.db</code>) and only you can see it.</p>
        </div>
      ) : (
        <ul className="list rise d3">
          {notes.map((n) => (
            <li key={n.id} className={n.done ? 'done' : ''}>
              <label className="check">
                <input type="checkbox" checked={n.done} onChange={() => toggle(n)} />
                <span>{n.title}</span>
              </label>
              <span className="mono muted when">{n.created_at.slice(0, 10)}</span>
              <button className="icon" onClick={() => remove(n)} aria-label={`Delete ${n.title}`}>×</button>
            </li>
          ))}
        </ul>
      )}
    </main>
  );
}
