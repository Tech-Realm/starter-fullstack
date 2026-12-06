import { useCallback, useEffect, useRef, useState } from 'react';
import { api } from './api.js';
import { Notice } from './ui.jsx';

const FILTERS = [['all', 'All'], ['open', 'Open'], ['done', 'Done']];
const matches = (task, filter) => filter === 'all' || (filter === 'done') === task.done;

// The board keeps ONE state object and changes it optimistically: the screen updates first, the request
// runs after, and if it fails we put the snapshot back and show why. (A burst of failing requests could
// roll back more than one change; fine for tasks, add a per-row version if your data is stricter.)
export default function Tasks() {
  const [filter, setFilter] = useState('all');
  const [data, setData] = useState({ items: [], counts: { all: 0, open: 0, done: 0 }, hasMore: false });
  const [phase, setPhase] = useState('loading'); // loading | ready | error
  const [loadError, setLoadError] = useState(null);
  const [problem, setProblem] = useState(null);  // last failed action
  const [editing, setEditing] = useState(null);
  const [title, setTitle] = useState('');
  const ref = useRef(data);
  ref.current = data;
  const temp = useRef(0);

  const load = useCallback(async (status, more) => {
    try {
      const offset = more ? ref.current.items.filter((t) => !t.pending).length : 0;
      const r = await api(`/tasks?status=${status}&offset=${offset}`);
      setData((d) => ({ items: more ? [...d.items, ...r.items] : r.items, counts: r.counts, hasMore: r.has_more }));
      setPhase('ready');
    } catch (e) { if (more) setProblem(e); else { setLoadError(e); setPhase('error'); } }
  }, []);
  useEffect(() => { setPhase('loading'); load(filter); }, [filter, load]);

  // optimistic(change, request): apply `change` now, run `request`, roll back on error.
  async function optimistic(change, request) {
    const before = ref.current;
    setProblem(null);
    setData(change);
    try { return await request(); } catch (e) { setData(before); setProblem(e); }
  }
  const shift = (counts, task, delta) => ({ all: counts.all + delta, open: counts.open + (task.done ? 0 : delta), done: counts.done + (task.done ? delta : 0) });

  async function add(e) {
    e.preventDefault();
    const text = title.trim();
    if (!text) return;
    const draft = { id: `new-${++temp.current}`, title: text, details: '', done: false, pending: true };
    setTitle('');
    const saved = await optimistic(
      (d) => ({ ...d, items: filter === 'done' ? d.items : [draft, ...d.items], counts: shift(d.counts, draft, 1) }),
      () => api('/tasks', { method: 'POST', body: { title: text } }));
    if (saved) setData((d) => ({ ...d, items: d.items.map((t) => (t.id === draft.id ? saved : t)) }));
    else setTitle(text); // failed: give the text back
  }

  const patch = (task, changes) => optimistic(
    (d) => {
      const next = { ...task, ...changes };
      const flip = next.done === task.done ? 0 : next.done ? 1 : -1; // +1 = just completed
      return { ...d, counts: { ...d.counts, open: d.counts.open - flip, done: d.counts.done + flip },
        items: d.items.flatMap((t) => (t.id !== task.id ? [t] : matches(next, filter) ? [next] : [])) }; // drops out if it no longer fits the filter
    },
    () => api(`/tasks/${task.id}`, { method: 'PATCH', body: changes }));

  const remove = (task) => optimistic(
    (d) => ({ ...d, items: d.items.filter((t) => t.id !== task.id), counts: shift(d.counts, task, -1) }),
    () => api(`/tasks/${task.id}`, { method: 'DELETE' }));

  const { items, counts } = data;
  return (
    <div className="board">
      <div className="board-head">
        <h1>Tasks</h1>
        <p className="muted">{counts.open} open · {counts.done} done</p>
      </div>
      <form className="add" onSubmit={add}>
        <label className="sr" htmlFor="new-task">New task</label>
        <input id="new-task" value={title} onChange={(e) => setTitle(e.target.value)} placeholder="What needs doing?" maxLength={200} autoComplete="off" />
        <button className="btn primary" disabled={!title.trim()}>Add</button>
      </form>
      <Notice error={problem} onClose={() => setProblem(null)} />

      <div className="filters" role="tablist" aria-label="Filter tasks">
        {FILTERS.map(([key, label]) => (
          <button key={key} role="tab" aria-selected={filter === key} onClick={() => setFilter(key)}>
            {label} <span>{counts[key]}</span>
          </button>
        ))}
      </div>

      {phase === 'loading' && <ul className="list" aria-busy="true" aria-label="Loading tasks">{[0, 1, 2].map((i) => <li key={i} className="row skeleton" />)}</ul>}
      {phase === 'error' && <div className="empty"><Notice error={loadError} /><button className="btn" onClick={() => { setPhase('loading'); load(filter); }}>Try again</button></div>}
      {phase === 'ready' && (items.length === 0
        ? <div className="empty"><h2>{counts.all === 0 ? 'No tasks yet' : `Nothing ${filter === 'done' ? 'done' : 'open'}`}</h2>
            <p>{counts.all === 0 ? 'Add your first task above. It is saved to your own row in SQLite.' : 'Switch the filter to see the rest.'}</p></div>
        : <ul className="list">{items.map((t) => (
            <Row key={t.id} task={t} editing={editing === t.id} onEdit={(on) => setEditing(on ? t.id : null)}
              onToggle={() => patch(t, { done: !t.done })} onDelete={() => remove(t)}
              onSave={(changes) => { setEditing(null); patch(t, changes); }} />))}</ul>)}
      {phase === 'ready' && data.hasMore && <button className="btn more" onClick={() => load(filter, true)}>Load more</button>}
    </div>
  );
}

function Row({ task, editing, onEdit, onToggle, onDelete, onSave }) {
  const [title, setTitle] = useState(task.title);
  const [details, setDetails] = useState(task.details);
  if (editing) {
    const save = (e) => { e.preventDefault(); if (title.trim()) onSave({ title, details }); };
    return (
      <li className="row editing">
        <form onSubmit={save} className="edit">
          <label>Title<input value={title} onChange={(e) => setTitle(e.target.value)} maxLength={200} autoFocus required /></label>
          <label>Details<textarea value={details} onChange={(e) => setDetails(e.target.value)} maxLength={2000} rows={3} /></label>
          <div className="actions"><button className="btn primary">Save</button><button type="button" className="btn" onClick={() => onEdit(false)}>Cancel</button></div>
        </form>
      </li>
    );
  }
  return (
    <li className={`row${task.done ? ' done' : ''}${task.pending ? ' pending' : ''}`}>
      <label className="check"><input type="checkbox" checked={task.done} onChange={onToggle} disabled={task.pending} /><span className="sr">Done: {task.title}</span><i aria-hidden="true" /></label>
      <div className="text"><p className="t">{task.title}</p>{task.details && <p className="d">{task.details}</p>}</div>
      <div className="actions">
        <button className="btn ghost icon" onClick={() => { setTitle(task.title); setDetails(task.details); onEdit(true); }} disabled={task.pending} aria-label={`Edit ${task.title}`} title="Edit">
          <Icon d="M4 20h4L19 9l-4-4L4 16v4zM13.5 6.5l4 4" />
        </button>
        <button className="btn ghost icon danger" onClick={onDelete} disabled={task.pending} aria-label={`Delete ${task.title}`} title="Delete">
          <Icon d="M5 7h14M10 7V4h4v3M7 7l1 13h8l1-13M10 11v6M14 11v6" />
        </button>
      </div>
    </li>
  );
}

const Icon = ({ d }) => <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={d} /></svg>;
