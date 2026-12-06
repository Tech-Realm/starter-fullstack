import { useEffect } from 'react';
import { Logo, ThemeToggle } from './ui.jsx';
import AuthCard from './Auth.jsx';

const WIRED = [
  ['Real accounts', 'Sign up, log in, log out, password reset and account delete. scrypt hashes, hashed opaque session tokens.'],
  ['A feature end to end', 'A per-user task board: create, edit, complete, delete, filter, pagination, optimistic UI with rollback.'],
  ['Demo mode', 'One switch makes it safe to leave public: 24 h wipe, per-IP caps, masked read-only admin, no email sent.'],
  ['Safe defaults', 'CORS allow-list, strict CSP generated at build time, JSON errors, security headers, size limits.'],
  ['Tests that walk the flow', 'pytest covers sign-up to delete-account, user isolation and every demo cap. The frontend build runs too.'],
  ['One container', 'The same image serves API and UI. Or split: frontend on a static host, backend anywhere that runs Python.'],
];

export default function Landing({ route, demo }) {
  const [name, arg] = route.split('/');
  const mode = { login: 'login', forgot: 'forgot', reset: 'reset' }[name] || 'signup';
  // `#/inside`, `#/wired`, `#/deploy` are just scroll targets on this one page.
  useEffect(() => { document.getElementById(name)?.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); }, [name]);

  return (
    <>
      <header className="bar">
        <div className="wrap bar-in">
          <Logo />
          <nav className="tabs" aria-label="Sections">
            <a href="#/inside">Inside</a><a href="#/wired">Features</a><a href="#/deploy">Deploy</a>
          </nav>
          <ThemeToggle />
          <a className="btn ghost" href="#/login">Log in</a>
        </div>
      </header>
      <main>
        <section className="hero grid-bg">
          <div className="wrap hero-in">
            <div>
              <p className="eyebrow">Open-source starter · MIT</p>
              <h1>The small full-stack app that is already real.</h1>
              <p className="lede">React and Vite on the front, FastAPI and SQLite behind it, with working accounts and one complete feature you can read in an afternoon. Fork it, rename the table, ship.</p>
              <ul className="chips" aria-label="Stack"><li>React 18</li><li>Vite</li><li>FastAPI</li><li>SQLite</li><li>pytest</li></ul>
            </div>
            <AuthCard key={mode + arg} mode={mode} resetToken={arg} demo={demo} />
          </div>
        </section>

        <section id="inside" className="sec">
          <div className="wrap">
            <p className="eyebrow">What is inside</p>
            <h2>Three layers, one request path</h2>
            <div className="layers">
              <Layer n="1" name="React + Vite" where="frontend/src" text="Pages call api.js, which adds your token and unwraps errors." />
              <Layer n="2" name="FastAPI" where="backend/main.py" text="Routes check the user with Depends(current_user), then run SQL." />
              <Layer n="3" name="SQLite" where="backend/data/app.db" text="One file. Every row has a user_id, so accounts stay apart." />
            </div>
            <pre className="trace" aria-label="Example request"><code>{`click "Add"  ->  api('/tasks', POST)
  -> POST /api/tasks  Authorization: Bearer <token>
  -> current_user()   token hash found in sessions
  -> INSERT INTO tasks (user_id, title, ...)
  <- 201 {"id": 7, "title": "...", "done": false}
  <- the list updates (it already did, optimistically)`}</code></pre>
          </div>
        </section>

        <section id="wired" className="sec alt-bg">
          <div className="wrap">
            <p className="eyebrow">What is wired</p>
            <h2>Everything a real app needs on day one</h2>
            <ul className="wired">{WIRED.map(([t, d]) => <li key={t}><h3>{t}</h3><p>{d}</p></li>)}</ul>
          </div>
        </section>

        <section id="deploy" className="sec">
          <div className="wrap">
            <p className="eyebrow">How to deploy</p>
            <h2>Run it, test it, ship it</h2>
            <ol className="steps">
              <li><b>Run locally</b><pre><code>./dev.sh</code></pre></li>
              <li><b>Test</b><pre><code>npm test</code></pre></li>
              <li><b>One container</b><pre><code>docker build -t starter . && docker run -p 8080:8080 starter</code></pre></li>
              <li><b>Or split it</b><pre><code>logicpacks deploy</code></pre><span>Frontend to static hosting, backend to a container.</span></li>
            </ol>
          </div>
        </section>
      </main>
      <footer className="foot"><div className="wrap">Starter Fullstack · MIT licence · Fictional demo, nothing here is a real service.</div></footer>
    </>
  );
}

const Layer = ({ n, name, where, text }) => (
  <div className="layer"><span className="num" aria-hidden="true">{n}</span><div><h3>{name}</h3><code>{where}</code><p>{text}</p></div></div>
);
