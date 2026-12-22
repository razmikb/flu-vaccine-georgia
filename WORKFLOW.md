# How we work
- One chat = one task: build, check, save to git, update PROGRESS.md.
- Agree on a plan in plain language before bigger changes.
- The owner reviews how the site behaves, not the code.

## When a new official list comes out
1. The owner adds the new PDF to the project folder and asks for an update.
2. Transcribe it into `data/original.csv`. The PDF text is drawn as shapes, so read it from page images.
3. Review the special cases in `scripts/clean.py` and `scripts/geocode.py`: they refer to entry numbers, which may change.
4. Fetch map data as described in `scripts/geocode.py` and run it. Carry over positions corrected by hand.
5. Update the season and date in `index.html`, then run the tests.

## Small corrections
Edit the row in `data/places.csv`. To move a pin, change `lat` and `lng` and set `precision` to `exact`.
