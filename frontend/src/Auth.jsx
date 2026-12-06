import { useState } from 'react';
import { api } from './api.js';
import { useAuth } from './session.js';
import { Notice } from './ui.jsx';

// One card, four modes picked by the route: signup, login, forgot, reset/<token>.
export default function AuthCard({ mode, resetToken, demo }) {
  const { enter } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(null); // result of forgot / reset

  const titles = { signup: 'Create your account', login: 'Log in', forgot: 'Reset your password', reset: 'Choose a new password' };

  async function submit(e) {
    e.preventDefault();
    setBusy(true); setError(null);
    try {
      if (mode === 'signup' || mode === 'login') enter(await api(`/auth/${mode}`, { method: 'POST', body: { email, password } }));
      if (mode === 'forgot') setDone(await api('/auth/forgot', { method: 'POST', body: { email } }));
      if (mode === 'reset') { await api('/auth/reset', { method: 'POST', body: { token: resetToken, password } }); setDone({ ok: true }); }
    } catch (err) { setError(err); }
    setBusy(false);
  }

  if (done && mode === 'forgot') return <Card title={titles.forgot}>
    <p>If that email has an account, a reset link is on its way.</p>
    {done.reset_token && <div className="inbox">
      <p><b>In demo mode the email is shown here instead of being sent.</b></p>
      <a className="btn primary" href={`#/reset/${done.reset_token}`}>Open the reset link</a>
    </div>}
    <p className="alt"><a href="#/login">Back to log in</a></p>
  </Card>;

  if (done && mode === 'reset') return <Card title="Password changed">
    <p>You can log in with your new password now. Any other sessions were signed out.</p>
    <a className="btn primary" href="#/login">Log in</a>
  </Card>;

  return (
    <Card title={titles[mode]}>
      <form onSubmit={submit} className="form">
        {mode !== 'reset' && <label>Email
          <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" maxLength={254} />
        </label>}
        {mode !== 'forgot' && <label>{mode === 'reset' ? 'New password' : 'Password'}
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={mode === 'login' ? undefined : 8}
            maxLength={200} autoComplete={mode === 'login' ? 'current-password' : 'new-password'} />
          {mode !== 'login' && <small>At least 8 characters.</small>}
        </label>}
        <Notice error={error} />
        {mode === 'signup' && demo?.demo && <p className="hint">{demo.message}</p>}
        <button className="btn primary wide" disabled={busy}>
          {busy ? 'One moment…' : { signup: 'Sign up', login: 'Log in', forgot: demo?.demo ? 'Show reset link' : 'Send reset link', reset: 'Save new password' }[mode]}
        </button>
      </form>
      <p className="alt">
        {mode === 'signup' && <>Already have an account? <a href="#/login">Log in</a></>}
        {mode === 'login' && <><a href="#/signup">Create an account</a> · <a href="#/forgot">Forgot password?</a></>}
        {(mode === 'forgot' || mode === 'reset') && <a href="#/login">Back to log in</a>}
      </p>
    </Card>
  );
}

const Card = ({ title, children }) => <section className="card auth" aria-labelledby="auth-title"><h2 id="auth-title">{title}</h2>{children}</section>;
