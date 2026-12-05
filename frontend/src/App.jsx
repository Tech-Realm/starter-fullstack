import { useEffect, useState } from 'react';
import { api } from './api.js';
import SignIn from './SignIn.jsx';
import Notes from './Notes.jsx';

export default function App() {
  const [user, setUser] = useState(undefined);

  useEffect(() => {
    api('/me').then(setUser).catch(() => setUser(null));
  }, []);

  const logout = async () => {
    await api('/logout', { method: 'POST' });
    setUser(null);
  };

  return (
    <>
      <header className="top wrap">
        <a className="brand" href="/">starter<span className="accent">/</span>fullstack</a>
        <div className="top-right">
          <span className="badge mock" title="Simple email + password auth. Read backend/auth.py before real users.">auth stub</span>
          {user && (
            <>
              <span className="mono muted who">{user.email}</span>
              <button className="btn" onClick={logout}>Sign out</button>
            </>
          )}
        </div>
      </header>
      {user === undefined ? null : user ? <Notes user={user} /> : <SignIn onAuthed={setUser} />}
      <footer className="wrap foot mono muted">React + Vite · FastAPI · SQLite · MIT</footer>
    </>
  );
}
