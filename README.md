# Starter Fullstack

[![Edit this app](https://logicpacks.io/badge/edit.svg)](https://logicpacks.io/Tech-Realm/starter-fullstack/edit)

The minimal full-stack starter: React + Vite on the front, FastAPI + SQLite behind it, with **real accounts** (sign up, log in, log out, password reset, delete account) and one complete feature, a per-user task board. About 500 lines of backend and 600 of frontend, written to be read. Runs with one command, needs no keys, ships as one Docker image.

Live demo: https://fullstack.demo.logicpacks.io/

![Starter Fullstack screenshot](docs/screenshot.png)

Open as a pack: https://logicpacks.io/Tech-Realm/starter-fullstack

## Run it

```bash
./dev.sh
```

Needs Python 3.10+ and Node 18+. It creates `backend/.venv`, installs what is missing, starts FastAPI on http://127.0.0.1:8380 and Vite on http://127.0.0.1:5380 (`/api` is proxied). Open the second one, sign up with any email and an 8+ character password.
Change ports with `PORT=5381 API_PORT=8381 ./dev.sh`. `DEMO_MODE=1 ./dev.sh` tries the public-demo behaviour. `./dev.sh --serve` builds the UI and serves everything from FastAPI on one port, like the Docker image.

## Test

```bash
npm test
```

Runs pytest (sign up, create / edit / complete / delete tasks, log out, log in, password reset, delete account, one user cannot read another's tasks, every demo cap and the 24 h wipe) and then the frontend build. No network, about 10 seconds.

## Guided tour

### One click, all the way down

You press **Add** on the board. Here is everything that happens:

1. `frontend/src/Tasks.jsx` `add()` puts the new task on screen at once (optimistic UI) and calls `api('/tasks', ...)`.
2. `frontend/src/api.js` adds `Authorization: Bearer <token>` and sends `POST /api/tasks` (to the same origin, or to the API origin the deploy tool configured).
3. `backend/main.py` middleware `guard` checks body size, runs the demo wipe check and the per-IP limit, then the route `create_task` runs.
4. `Depends(current_user)` in `backend/auth.py` hashes the token, finds it in the `sessions` table and returns the user.
5. `create_task` validates lengths, checks the row cap and runs `INSERT INTO tasks (user_id, ...)` through `backend/db.py` into `backend/data/app.db`.
6. The row comes back as JSON, the middleware adds security headers, `api.js` returns it, and the temporary row is replaced with the saved one. If any step failed, the screen rolls back and shows the server's message (`{"error": {"code", "message"}}`).

### How auth works, in 10 lines

1. Sign up hashes the password with `hashlib.scrypt` and a random salt per user; the parameters are stored inside the hash string.
2. Sign up and login create a random 32-byte token and return it once.
3. The database stores only the SHA-256 of the token, so a leaked database cannot be replayed as sessions.
4. The browser keeps the token in localStorage and sends it as a bearer header (the API and the site can live on different domains, so cookies are not used).
5. `current_user` turns the header into a user, or a 401 (and the UI signs you out).
6. Every query on user data has `WHERE user_id = ?`; another user's id looks like "not found".
7. Login answers the same for "no such email" and "wrong password", and does the same work either way. Login attempts are limited per IP.
8. Password reset makes a one-hour, single-use token (hashed too) and signs out every session when used. Without email configured the link goes to the server log; demo mode shows it on screen.
9. Delete account asks for the password and removes the user and everything they own in one statement (`ON DELETE CASCADE`).
10. Logout deletes the session row. Read `backend/auth.py` once, it is short.

### Where do I add...

- **A table**: add a `CREATE TABLE IF NOT EXISTS` to the schema list in `backend/db.py`. Give it a `user_id` column.
- **An endpoint**: copy `create_task` in `backend/main.py`, keep `user: dict = Depends(current_user)` and `WHERE user_id = ?`. Errors are `raise ApiError(status, "code", "Message")`.
- **A page**: add `frontend/src/<Page>.jsx`, call `api('/your-endpoint')`, and render it from `Shell` in `frontend/src/App.jsx` (routes are hash based: `#/account`, no router library).
- **A test**: copy a function in `backend/tests/test_api.py`; the `client` fixture gives you a fresh database every time.

## Demo mode

Set DEMO_MODE=1 and the app is safe to leave public:

- a banner (and a note on sign-up): "Demo: data resets every 24 hours. Do not enter real personal data." with the next reset time;
- all user data is wiped every 24 hours, done lazily (the reset time lives in a `meta` table and is checked on every request, so it works with apps that sleep);
- no email is sent: the password-reset link is shown on screen;
- limits per IP: 5 sign-ups a day, 10 logins per 10 minutes, 120 API calls a minute; global cap of 2,000 users; 100 tasks per user; length caps on every text field and 64 KB request bodies. Over a limit the API answers a clean 429 or 413 and the UI shows it as a calm notice;
- nothing a visitor types is shown to anybody else;
- the Account page shows a read-only demo admin: aggregate stats and masked emails. In normal mode the admin account (ADMIN_EMAIL, or the first account) sees real emails and can delete users.

## Configuration

Every setting is optional (see `.env.example`):

| name | default | what |
|---|---|---|
| DEMO_MODE | off | 1 turns on the public-demo behaviour |
| DATA_DIR | backend/data | where app.db lives (the container platform uses /data) |
| ALLOWED_ORIGINS | any origin | comma list of frontend origins allowed by CORS; set it in production |
| TRUST_PROXY | off | 1 behind a proxy: use CF-Connecting-IP / X-Forwarded-For as the visitor IP |
| ADMIN_EMAIL | first account | who is admin in normal mode |
| VITE_API_URL | same origin | build time, frontend only: the API origin when it is a different site |
| PORT | 8080 in Docker | the port the container listens on |

## Deploy

**One container** (API and UI together, any container host):

```bash
docker build -t starter-fullstack .
docker run -p 8080:8080 -v "$PWD/data:/data" starter-fullstack
```

Keep `/data` on a volume so the SQLite file survives restarts.

**Split** (static frontend + backend container), which is what `logicpacks deploy` does: the frontend builds with `npm run build` into `frontend/dist` (a Cloudflare Pages style `_headers` file with the CSP is included), the backend runs `python -m uvicorn main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips='*'` from inside `backend/`. Build the frontend with VITE_API_URL set to the API origin (the Content-Security-Policy is generated from it), and set ALLOWED_ORIGINS on the backend to the frontend's origin. The root of the container may be read-only: only DATA_DIR and /tmp are written.

## Make it yours

Rename the app in `frontend/index.html`, `frontend/src/ui.jsx` (`Logo`) and `frontend/src/Landing.jsx`; change colours in the tokens at the top of `frontend/src/app.css`; replace the task board in `Tasks.jsx` and the `tasks` routes with your own feature. The repo carries a Super Skill for agents, `.logicpacks/skills/make-it-look-great/SKILL.md`: point your agent at it before it restyles anything.

## What is mocked

Nothing calls a paid or external service. Email is the one stub: password-reset links are printed to the server log (or shown on screen in demo mode) by `send_reset_email` in `backend/main.py`. Connect your mail provider there before real users arrive. Add email verification, 2FA and a proper abuse policy as your product needs them.

## Start from this template

```bash
uvx logicpacks@latest remix github.com/Tech-Realm/starter-fullstack
```

`remix` is in logicpacks 1.0.22 and later. With an older logicpacks, do it by hand:

```bash
gh repo fork Tech-Realm/starter-fullstack --clone=false
gh repo clone <you>/starter-fullstack && cd starter-fullstack
uvx logicpacks@latest add github.com/Tech-Realm/starter-fullstack --clone   # pack + local mocks in your clone
# add the credit line below to README.md, commit, push
```

Credit line for your copy:

```markdown
[![Edit this app](https://logicpacks.io/badge/edit.svg)](https://logicpacks.io/<you>/starter-fullstack/edit)

Remixed from [Tech-Realm/starter-fullstack](https://github.com/Tech-Realm/starter-fullstack) ([original on LogicPacks](https://logicpacks.io/Tech-Realm/starter-fullstack)). Make your own flavour: https://logicpacks.io/<you>/starter-fullstack/edit
```

## What is inside

```
backend/        FastAPI app: main.py (routes), auth.py, db.py, tests/, requirements.txt
frontend/       React + Vite UI (src/), build-time CSP plugin (vite.config.js), fonts (public/fonts)
dev.sh          one-command dev (API + Vite), --setup, --serve
Dockerfile      UI build + Python runtime in one image
.logicpacks/    repo pack: pack.yaml, rules.yaml, Super Skill make-it-look-great
```

## License

MIT. Fonts (Instrument Sans, JetBrains Mono) are under the SIL Open Font License 1.1, see `frontend/public/fonts/LICENSE.txt`.
