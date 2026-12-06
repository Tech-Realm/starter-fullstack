import { useEffect, useState } from 'react';
import { api, setUnauthorizedHandler, token } from './api.js';
import { DemoBanner, Logo, ThemeToggle, useDemo } from './ui.jsx';
import { AuthContext, useAuth } from './session.js';
import Landing from './Landing.jsx';
import Tasks from './Tasks.jsx';
import Account from './Account.jsx';

// Tiny hash router (#/login, #/account, ...): no library, and it works from any sub-path.
function useRoute() {
  const read = () => location.hash.replace(/^#\/?/, '');
  const [route, setRoute] = useState(read());
  useEffect(() => {
    const on = () => setRoute(read());
    addEventListener('hashchange', on);
    return () => removeEventListener('hashchange', on);
  }, []);
  return route;
}

// Auth state lives here. The token is in localStorage; `user` is null until /auth/me answers.
export default function App() {
  const [user, setUser] = useState(null);
  const [ready, setReady] = useState(!token.get());
  const route = useRoute();
  const demo = useDemo();

  const signOut = () => { token.clear(); setUser(null); location.hash = '#/'; };
  const enter = ({ token: t, user: u }) => { token.set(t); setUser(u); location.hash = '#/'; };

  useEffect(() => {
    setUnauthorizedHandler(signOut);
    if (token.get()) api('/auth/me').then((r) => setUser(r.user)).catch(() => token.clear()).finally(() => setReady(true));
  }, []);

  if (!ready) return <div className="boot" role="status">Loading…</div>;

  const auth = { user, enter, signOut };
  return (
    <AuthContext.Provider value={auth}>
      <DemoBanner demo={demo} />
      {user ? <Shell route={route} /> : <Landing route={route} demo={demo} />}
    </AuthContext.Provider>
  );
}

function Shell({ route }) {
  const { user, signOut } = useAuth();
  const account = route === 'account';
  const logout = async () => { await api('/auth/logout', { method: 'POST' }).catch(() => {}); signOut(); };
  return (
    <>
      <header className="bar">
        <div className="wrap bar-in narrow">
          <Logo />
          <nav className="tabs" aria-label="Main">
            <a href="#/" aria-current={account ? undefined : 'page'}>Tasks</a>
            <a href="#/account" aria-current={account ? 'page' : undefined}>Account</a>
          </nav>
          <span className="who" title={user.email}>{user.email}</span>
          <ThemeToggle />
          <button className="btn ghost" onClick={logout}>Log out</button>
        </div>
      </header>
      <main className="wrap app-main">{account ? <Account /> : <Tasks />}</main>
    </>
  );
}
