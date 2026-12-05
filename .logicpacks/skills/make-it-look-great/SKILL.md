---
name: make-it-look-great
description: "Restyle or extend the starter-fullstack app (React + Vite, FastAPI, SQLite, auth stub) in the NovaMotion visual language: dark panels, one amber accent, Fraunces headlines, Geist UI, a calm dot-field hero behind sign-in, mobile-first at 390 px and fast. Use before changing any screen, form, list or style."
---
# Make it look great (starter-fullstack)

Use this when you restyle, extend or add a screen to this app. Follow the rules below exactly; they keep every screen in one
visual language (dark, calm, one warm accent, serif headlines) and keep the page fast on a phone.

## Where the look lives

- Tokens, fonts, buttons, cards, badges, inputs, entrance rises: `frontend/src/nova.css` (`:root` tokens from line 26). Change a token there, never hard-code a colour in a component.
- App layout (header, hero grid, notes list, empty state, breakpoints): `frontend/src/app.css`.
- Hero background: `frontend/src/dotfield.js` (`mountDotField`, line 11), wrapped by `frontend/src/DotField.jsx`. Used ONLY on the signed-out screen.
- Screens: `frontend/src/SignIn.jsx` (`SignIn`, line 5, signed out), `frontend/src/Notes.jsx` (`Notes`, line 5, signed in), shell and header in `frontend/src/App.jsx` (`App`, line 6).
- API the screens call: `frontend/src/api.js` -> `backend/main.py` (`/api/...`).

Run it first and look at it: `./dev.sh` (no keys needed), then open http://127.0.0.1:5173 (sign up with any email, e.g. demo@example.com and an 8+ character password). Check 1440 px wide and 390 px wide.

## Colour (use the tokens, never new hex values)

| token | value | use |
|---|---|---|
| `--bg` | `#121212` | page background |
| `--panel` | `#1b1b1b` | cards, panels, inputs on hover |
| `--line` | `#2c2c2c` | 1 px borders and dividers |
| `--ink` | `#ececea` | body text and headlines |
| `--muted` | `#a3a3a1` | secondary text, labels |
| `--accent` | `#efb548` | ONE warm accent: the primary button, the one number or word that matters, focus rings |

- One accent per view. If two things are amber, one of them is wrong.
- No gradients on text, no glows, no drop shadows heavier than a 1 px line. Depth comes from `--panel` on `--bg`.
- Status colours are allowed only inside small badges (mock = amber, live = green).

## Type

- Headlines: **Fraunces** (`var(--display)`), weight 400-600, letter-spacing -0.02em, line-height 1.05. Big: `clamp(2.6rem, 7vw, 5.2rem)` for h1.
- UI and body: **Geist** (`var(--sans)`), 15-17 px, line-height 1.55. Labels, numbers, code, eyebrows: **Geist Mono** (`var(--mono)`), 11-13 px, uppercase with 0.12em tracking for eyebrows.
- Fonts are self-hosted woff2 from the OFL `@fontsource-variable` packages in `frontend/public/fonts/`, with `font-display: swap`. Never add a Google Fonts link or a second font family.
- Line length 45-75 characters for paragraphs (`max-width: 60ch`).

## Composition: one asset carries the page, the UI is the hero

- Each view has ONE thing that carries it: on the signed-out screen the dot field behind the headline and the sign-in card; on the signed-in screen the notes list itself (the UI is the hero, no decoration). Everything else is quiet text on dark.
- No stock photos, no illustration packs, no icon soup. If you need an image, use a real capture of the app.
- Generous space: sections at least 96 px apart on desktop, 64 px on mobile. Align to one 1120 px column.

## Motion explains, it does not decorate

- Entrances: elements rise 14 px and fade in once, `0.8s cubic-bezier(0.22, 1, 0.36, 1)`, staggered 80 ms (`.rise .d1 .d2 ...`). Nothing loops except the hero field.
- Background field (if this view has one): canvas 2D dot matrix with slow wave lines, capped at 30 fps, devicePixelRatio capped at 1.5, paused when off-screen (IntersectionObserver) and in hidden tabs (visibilitychange), one still frame under `prefers-reduced-motion`. Quieter dots behind the headline so it always reads. No video backgrounds, no Lottie, no WebGL for decoration.
- Hover: border colour or 1 px lift only, 200 ms with the same easing.
- Every animation must respect `prefers-reduced-motion: reduce`.

## Mobile first (390 px)

- Design at 390 px first, then widen. No horizontal scroll at 390 px (`document.documentElement.scrollWidth <= 390`).
- Tap targets at least 44 px tall. Inputs at least 16 px font so iOS does not zoom.
- Stack columns below 720 px; keep the primary action visible without scrolling.

## Speed (LCP under 1.5 s on mobile)

- The LCP element is the headline text, not an image. Preload the Fraunces woff2 used by the h1.
- No render-blocking third-party scripts, no analytics in the template, no web fonts from CDNs.
- Images: WebP or AVIF, explicit width and height, `loading="lazy"` below the fold.
- Keep JS for the first view small (the whole bundle is about 50 KB gzipped; React is the only runtime dependency, keep it that way).

## This template

- **Auth screens.** Headline left, the form card right on desktop; stacked on mobile with the form directly under the lede. One primary button (amber) per form; the mode switch ("Have an account? Sign in") is a quiet text button. Errors appear under the inputs in one short sentence, never as alerts or toasts.
- **The auth-stub badge.** The amber `auth stub` badge in the header stays visible until real auth replaces `backend/auth.py`. Do not hide it to make a screenshot look cleaner; remove it in the same change that ships real auth.
- **Forms.** Labels above inputs (`label` wraps `input`, 13 px muted). Inputs 44 px tall, 16 px text. Submit on Enter. Disable the button while the request runs.
- **Lists of records.** One bordered list (`.list`) with 1 px `--line` dividers, rows at least 44 px. Secondary data (dates, counts) in Geist Mono muted; hide it below 720 px before you wrap text. A done/archived row goes muted with a line-through, it does not change colour.
- **Numbers that matter.** Counters use Fraunces at 2.4rem; only the one that needs action (open notes) is amber.
- **Empty states.** A card with a Fraunces h3, one muted sentence that says what to do next, and where the data lives. No illustrations.
- **Adding a page.** Add `frontend/src/<Page>.jsx`, render it from `App.jsx` (add a router only if you have three or more pages), add its API under `/api/<thing>` in `backend/main.py` with `Depends(current_user)` for anything private, and give it the same structure: eyebrow, Fraunces h1, then the working UI. Keep `.rise` entrances on the heading and first block only.
- **Tables.** For wider records use a `<table>` with mono column heads (11 px, uppercase), `--line` row borders, no zebra stripes; on mobile turn each row into a stacked card.

## Checklist before you finish

- [ ] Only the six colour tokens are used; one amber accent per view.
- [ ] Headlines in Fraunces, UI in Geist, numbers and labels in Geist Mono; no new font files or font links.
- [ ] Entrance rises use `cubic-bezier(0.22, 1, 0.36, 1)` and run once; nothing else loops.
- [ ] `prefers-reduced-motion: reduce` shows a still page.
- [ ] 390 px wide: no horizontal scroll, tap targets >= 44 px, primary action above the fold.
- [ ] Lighthouse mobile: LCP < 1.5 s, CLS < 0.05.
- [ ] The `auth stub` badge is still in the header (unless real auth shipped).
- [ ] Signed-out and signed-in screens both checked at 390 px; the notes input and Add button fit on one line.
- [ ] The dot field appears only behind the sign-in hero.
- [ ] No key values anywhere (code, docs, screenshots). Keys are names in `.env.example` only.

## Verify

```bash
./dev.sh --setup && .venv/bin/python -m unittest discover -s backend/tests -t .
cd frontend && npm run build
```
