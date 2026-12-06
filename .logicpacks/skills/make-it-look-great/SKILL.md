---
name: make-it-look-great
description: "Restyle or extend the starter-fullstack app (React + Vite, FastAPI, SQLite, real accounts) in its own look: warm paper background, one deep-teal accent, Instrument Sans UI with JetBrains Mono for labels and code, a faint blueprint grid on the landing hero, light theme first with a dark theme, mobile-first at 390 px. Use before changing any screen, form, list or style."
---
# Make it look great (starter-fullstack)

Use this when you restyle, extend or add a screen. The look is a neutral developer-starter: calm paper surfaces, one teal accent, monospace for anything that is code or a label. It must stay readable as a teaching app, so clarity beats decoration.

## Where the look lives

- Tokens, buttons, inputs, cards, header, landing sections, task rows, notices: `frontend/src/app.css` (`:root` tokens from line 3, dark tokens in `[data-theme='dark']`). Change a token, never hard-code a colour in a component.
- Theme: `frontend/public/theme.js` sets `data-theme` before first paint; `ThemeToggle` in `frontend/src/ui.jsx` flips and saves it.
- Screens: `frontend/src/Landing.jsx` (`Landing`, signed out, with the auth card), `frontend/src/Auth.jsx` (`AuthCard`: sign up, log in, forgot, reset), `frontend/src/Tasks.jsx` (`Tasks`, the signed-in board), `frontend/src/Account.jsx` (stats panel, delete account), shell and header in `frontend/src/App.jsx`.
- Network: `frontend/src/api.js` -> `backend/main.py` (`/api/...`).

Run it and look: `./dev.sh`, open http://127.0.0.1:5380, sign up with any email. Check 1440 px and 390 px, light and dark. `DEMO_MODE=1 ./dev.sh` shows the demo banner.

## Colour (tokens only)

| token | light | dark | use |
|---|---|---|---|
| `--bg` | `#f6f5f0` | `#0e1211` | page |
| `--surface` | `#ffffff` | `#161c1a` | cards, rows, inputs |
| `--ink` / `--muted` | `#181c1a` / `#566059` | `#e9eeeb` / `#9fada6` | text |
| `--line` | `#dedbd0` | `#27312e` | 1 px borders |
| `--accent` | `#0a6b5c` | `#4fd1b5` | primary button, active tab, links, focus ring |
| `--limit` / `--danger` | amber / red | tuned for dark | limit notices (429 / 413) and real errors |

- One accent. Limits (429, 413, demo caps) use the amber `.notice.limit`; real failures use the red `.notice.fail`. Do not mix them up: a limit is the app working as designed.
- No gradients on text, no shadows heavier than a 1 px border, no purple, no emoji. Icons are small inline SVG strokes (see `Icon` in `Tasks.jsx`).
- Every pair must stay at AA contrast in both themes.

## Type

- UI and headings: **Instrument Sans** (`--sans`), headings 650 weight, letter-spacing -0.02em, line-height 1.12. h1 is `clamp(2.1rem, 8vw, 3.7rem)`.
- Labels, eyebrows, code, the logo wordmark, counts: **JetBrains Mono** (`--mono`). Eyebrows are 12 px uppercase with 0.1em tracking.
- Fonts are two self-hosted woff2 files in `frontend/public/fonts/` (OFL, licence next to them). Never add a font link or a third family. Inputs stay 16 px so iOS does not zoom.

## Composition

- Landing: headline and the auth card side by side on desktop, stacked on mobile with the form right under the lede. The faint blueprint grid (`.grid-bg`) belongs to the hero only; it fades into the page.
- Then three sections in this order: what is inside (three numbered layers plus the request trace), what is wired (six items under a 2 px accent rule), how to deploy (numbered code blocks). Sections 56 px apart on mobile, 88 px on desktop, one 1080 px column.
- Signed in: a 760 px column. Header, "Tasks" heading with counts, add form, filter tabs with counts, then one card per task. The UI is the hero; no illustration.
- Empty, loading (skeleton rows) and error states are real components, not afterthoughts.

## Motion and speed

- Almost none: 150 ms border/background transitions and a skeleton shimmer. `prefers-reduced-motion` turns everything off.
- Headline text is the LCP element, the Instrument Sans file is preloaded, no third-party scripts. The whole JS bundle is about 52 KB gzipped (React is the only runtime dependency; keep it that way).

## Mobile (390 px)

- No horizontal scroll (`document.documentElement.scrollWidth <= 390`) on any route. Grid children need `min-width: 0` and `minmax(0, 1fr)` columns, code blocks scroll inside themselves.
- Tap targets 44 px: task actions are 44 px icon buttons, the checkbox is a 44 px label around a 22 px box. The nav becomes a second row under the logo.

## Rules specific to this app

- Optimistic UI: change the screen first, send the request, roll back and show the server's message on failure (`optimistic` in `Tasks.jsx`). New lists should copy it.
- Show server errors as the server wrote them (`error.message`); never invent text for 429 / 413.
- Adding a page: a file in `frontend/src/`, one more branch in `App.jsx`, one more route in `backend/main.py` using `Depends(current_user)` and `WHERE user_id = ?`.
- Demo mode must keep working: no feature may publish a visitor's text to other visitors.

## Checklist before you finish

- [ ] Only tokens used; dark theme looks right too.
- [ ] 390 px: no horizontal scroll, 44 px targets, add form on one line, primary action visible.
- [ ] Landing, sign-up, board, account checked at 390 and 1440.
- [ ] Keyboard: visible focus everywhere, tabs and dialogs reachable.
- [ ] `npm test` passes.

## Verify

```bash
npm test
```
