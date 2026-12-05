import { useState } from 'react';
import { api } from './api.js';
import DotField from './DotField.jsx';

export default function SignIn({ onAuthed }) {
  const [mode, setMode] = useState('signup');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError('');
    try {
      onAuthed(await api(mode === 'signup' ? '/signup' : '/login', { method: 'POST', body: { email, password } }));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <main className="hero">
      <DotField />
      <div className="wrap hero-grid">
        <div className="hero-copy">
          <p className="eyebrow rise">Full-stack starter</p>
          <h1 className="rise d1">Ship the app, <em className="accent">not the setup.</em></h1>
          <p className="lede muted rise d2">
            React and Vite up front, FastAPI and SQLite behind, sign-in that works on the first run.
            One command, no keys.
          </p>
          <p className="mono muted rise d3"><code>./dev.sh</code></p>
        </div>
        <form className="card auth rise d2" onSubmit={submit}>
          <h2>{mode === 'signup' ? 'Create an account' : 'Welcome back'}</h2>
          <label>Email<input type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} required /></label>
          <label>Password
            <input type="password" autoComplete={mode === 'signup' ? 'new-password' : 'current-password'} minLength={8}
              value={password} onChange={(e) => setPassword(e.target.value)} required />
          </label>
          {error && <p className="error" role="alert">{error}</p>}
          <button className="btn primary" disabled={busy}>{mode === 'signup' ? 'Sign up' : 'Sign in'}</button>
          <button type="button" className="link" onClick={() => { setMode(mode === 'signup' ? 'login' : 'signup'); setError(''); }}>
            {mode === 'signup' ? 'Have an account? Sign in' : 'New here? Create an account'}
          </button>
          <p className="fine muted">Auth stub: hashed passwords and a signed cookie. See <code>backend/auth.py</code> before real users.</p>
        </form>
      </div>
    </main>
  );
}
