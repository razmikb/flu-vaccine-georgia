# Flu vaccine map – Georgia

Public, phone-first website in Georgian: find the nearest place to get a flu vaccine. Unofficial.

Read first: PLAN.md (what & why) · PROGRESS.md (where we are) · WORKFLOW.md (how we work).

## Stack
Plain HTML, CSS and JavaScript with no build step. Leaflet + OpenStreetMap for the map. Hosted on GitHub Pages. Budget: zero.

## Commands
- Run: `python3 -m http.server 8765 --bind 127.0.0.1`, then open http://localhost:8765
- Test: `node --test` and `python3 -B tests/check_data.py`

## Rules
- The owner is not a developer. Explain what and why in plain language.
- This repo is public: no names, emails, keys or computer paths in files or commits. Commit with a neutral email.
- Never store or send visitor data. No analytics, cookies or accounts. Keep the privacy text in `index.html` true.
- Never show a guessed pin as exact: `precision` is `exact`, `street` or `town`.
- `data/original.csv` keeps the official wording. Fix wording in `scripts/clean.py`, positions in `data/places.csv`.
- `scripts/geocode.py --write` replaces `data/places.csv`, including hand-made corrections.
