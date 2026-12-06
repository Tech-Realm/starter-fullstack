# AGENTS.md

Minimal full-stack starter. React + Vite frontend (`frontend/`), FastAPI backend (`backend/main.py` routes, `backend/auth.py`
passwords and sessions and rate limits, `backend/db.py` SQLite schema and the demo wipe), data in `backend/data/app.db`.
Auth is real: scrypt hashes, opaque session tokens (only their SHA-256 is stored), `Authorization: Bearer`. The example feature
is a per-user task board. Every private route uses `Depends(current_user)` and every query filters on `user_id`.
`DEMO_MODE=1` turns on the public-demo behaviour (banner, 24 h lazy wipe, per-IP caps, masked read-only admin, reset link shown on screen).

## Deploy, change, open a PR

### Deploy (one command)
`uvx logicpacks@latest deploy` from the repo root (logicpacks 1.0.22 or newer). It builds `frontend/` and publishes it to
Cloudflare Pages in the person's own account, runs `backend/` on LogicPacks Deploy, points the frontend at the backend and
prints both live links. First time only: `uvx logicpacks@latest deploy login cloudflare` and
`uvx logicpacks@latest deploy login logicpacks --email <their email> --accept-terms`.
After the first deploy, lock the backend to the frontend's address: `uvx logicpacks@latest deploy env set ALLOWED_ORIGINS=<frontend link>`
(add `DEMO_MODE=1 TRUST_PROXY=1` there if strangers will use it). Or run it anywhere with Docker: `docker build -t app . && docker run -p 8080:8080 app`.

### Make a change and open a pull request
1. `git checkout -b <short-name>` (never commit to `main` directly).
2. Read the Super Skill before any UI change, make the smallest change that does the job, then run `npm test` until it exits 0.
3. `git add -A && git commit -m "<what changed and why>"`, then `git push -u origin <short-name>`.
4. `gh pr create --fill` (the person's own GitHub login). Put the live link from the deploy step in the PR text.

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
