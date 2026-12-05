# Starter Fullstack

[![Edit this app](https://logicpacks.io/badge/edit.svg)](https://logicpacks.io/Tech-Realm/starter-fullstack/edit)

A full-stack starter: React + Vite frontend, FastAPI backend, SQLite, and a simple email/password auth stub. Runs with one command, no keys, and ships as one Docker image.

![Starter Fullstack screenshot](docs/screenshot.png)

Open as a pack: https://logicpacks.io/Tech-Realm/starter-fullstack

## Run it (one command, no keys)

```bash
./dev.sh
```

Needs Python 3.10+ and Node 18+. The script creates `.venv` (with `uv` when it is installed), installs `backend/requirements.txt`
and the frontend packages on the first run, then starts FastAPI on http://127.0.0.1:8000 and Vite on http://127.0.0.1:5173
(`/api` is proxied). Open http://127.0.0.1:5173, sign up with any email and an 8+ character password, and add a note.
Change ports with `PORT=5174 API_PORT=8001 ./dev.sh`.

Single port, production style (builds the UI once, FastAPI serves it): `./start.sh` -> http://127.0.0.1:8000

Test the main flow: `.venv/bin/python -m unittest discover -s backend/tests -t .`

### Auth is a stub

`backend/auth.py` hashes passwords with PBKDF2-HMAC-SHA256 and a per-user salt, and signs a session cookie with HMAC
(`SESSION_SECRET`). It is labelled "auth stub" in the UI on purpose: before real users, add rate limiting, email
verification, password reset and CSRF protection, or replace the file with a hosted auth provider.

## Keys

No paid APIs, so nothing is mocked and no key is needed to run it. The only secret is `SESSION_SECRET`, which signs the
session cookie. Empty means a random secret per process (fine locally; sessions end when the server restarts). In
production set a long random value.

To go live, add your own key to your local LogicPacks vault (the value never goes into the repo or a chat):

```bash
logicpacks key add SESSION_SECRET
```

or put it in a local `.env` (copy `.env.example`; `.env` is gitignored). Never paste key values into code, issues or an agent chat.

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
backend/        FastAPI app (main.py), auth stub (auth.py), SQLite (db.py), tests/
frontend/       React + Vite UI (src/), NovaMotion styles (src/nova.css), fonts (public/fonts)
data/           SQLite file, created on first start (gitignored)
dev.sh          one-command dev: API + Vite with /api proxied
start.sh        single-port production start
Dockerfile      UI build + Python runtime in one image
.logicpacks/    repo pack: pack.yaml, rules.yaml, Super Skill make-it-look-great
```

## Deploy

One container serves the API and the built UI on port 8000. It runs on any container host (Fly.io, Railway, Render, a VPS).

```bash
docker build -t starter-fullstack .
docker run -p 8000:8000 -e SESSION_SECRET="$(python3 -c 'import secrets; print(secrets.token_hex(32))')" \
  -e COOKIE_SECURE=1 -v "$PWD/data:/app/data" starter-fullstack
```

Keep `/app/data` on a volume so the SQLite file survives restarts. Set `COOKIE_SECURE=1` when the site is served over HTTPS.

## Make it look great

The repo carries a Super Skill for agents: `.logicpacks/skills/make-it-look-great/SKILL.md`. Ask your agent to restyle or extend
the app and point it there. It holds the design rules (colours, type, motion, mobile, speed) and a checklist.

## License

MIT. Fonts (Fraunces, Geist, Geist Mono) are under the SIL Open Font License 1.1, see `frontend/public/fonts/LICENSE.txt`.
