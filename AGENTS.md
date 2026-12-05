# AGENTS.md

React + Vite frontend (`frontend/`), FastAPI backend (`backend/main.py`), SQLite (`backend/db.py`, file `data/app.db`),
and an auth stub (`backend/auth.py`: PBKDF2 password hashes, HMAC-signed session cookie). Notes CRUD is the main flow.
Every private endpoint uses `Depends(current_user)`.

<!-- logicpacks:start -->
## LogicPacks: how to run and change this repo
Run on mocks (no keys, no account): `./dev.sh`. This app calls no paid APIs, so there is nothing to mock; `SESSION_SECRET` may stay empty locally.
Or: `uvx logicpacks@latest add github.com/Tech-Realm/starter-fullstack --clone`, then `./lp-mock.sh &` and `./lp-run.sh ./dev.sh`.
- Pack: `.logicpacks/pack.yaml`. Rules: `.logicpacks/rules.yaml`.
- Keys (names only): SESSION_SECRET (optional locally), SQLITE_PATH and COOKIE_SECURE (config).
- Keys rule: never paste or print key values, never commit `.env`. Add a real key with `logicpacks key add NAME`.
- Super Skill `make-it-look-great`: `.logicpacks/skills/make-it-look-great/SKILL.md` (read it before any UI change).
- Before you finish: `./dev.sh --setup && .venv/bin/python -m unittest discover -s backend/tests -t .` and `cd frontend && npm run build`.
<!-- logicpacks:end -->
