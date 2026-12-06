# AGENTS.md

Minimal full-stack starter. React + Vite frontend (`frontend/`), FastAPI backend (`backend/main.py` routes, `backend/auth.py`
passwords and sessions and rate limits, `backend/db.py` SQLite schema and the demo wipe), data in `backend/data/app.db`.
Auth is real: scrypt hashes, opaque session tokens (only their SHA-256 is stored), `Authorization: Bearer`. The example feature
is a per-user task board. Every private route uses `Depends(current_user)` and every query filters on `user_id`.
`DEMO_MODE=1` turns on the public-demo behaviour (banner, 24 h lazy wipe, per-IP caps, masked read-only admin, reset link shown on screen).

<!-- logicpacks:start -->
## LogicPacks: how to run and change this repo
Run on mocks (no keys, no account): `./dev.sh`. This app calls no paid APIs, so there is nothing to mock; every environment variable is optional.
Or: `uvx logicpacks@latest add github.com/Tech-Realm/starter-fullstack --clone`, then `./lp-mock.sh &` and `./lp-run.sh ./dev.sh`.
- Pack: `.logicpacks/pack.yaml`. Rules: `.logicpacks/rules.yaml`.
- Config names (all optional, see `.env.example`): DEMO_MODE, DATA_DIR, ALLOWED_ORIGINS, TRUST_PROXY, ADMIN_EMAIL, VITE_API_URL.
- Keys rule: never paste or print key values, never commit `.env`. Add a real key with `logicpacks key add NAME`.
- Super Skill `make-it-look-great`: `.logicpacks/skills/make-it-look-great/SKILL.md` (read it before any UI change).
- Before you finish: `npm test` (pytest + frontend build).
<!-- logicpacks:end -->
