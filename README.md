# სად ავიცრა გრიპზე?

რუკა გრიპის საწინააღმდეგო ვაქცინაციის ადგილებით საქართველოში: **https://razmikb.github.io/flu-vaccine-georgia/**

ეს არ არის ოფიციალური სამთავრობო საიტი.

An unofficial, phone-first map of flu vaccination places in Georgia for the 2026–2027 season. It stores nothing about visitors.

## Run it

No build step and nothing to install:

```bash
python3 -m http.server 8765 --bind 127.0.0.1
```

Then open http://localhost:8765. Tests: `node --test` and `python3 -B tests/check_data.py`.

## Data

- `data/original.csv`: the wording of the [official NCDC list](https://ncdc.moh.gov.ge/#/pages/file/4b2cf275-e545-4c6d-ba2a-7b53d0cc95a1), dated 20.10.2026.
- `data/places.csv`: the cleaned list with positions, used by the site. `precision` is `exact` (the building), `street` (the street or the likely building) or `town` (only the town or area). Positions have not been checked on site.
- `scripts/clean.py` tidies names and addresses; `scripts/geocode.py` suggests positions from OpenStreetMap.

Found a wrong pin? Please open an issue.

## License

The code is under the [MIT License](LICENSE): use it for anything, including commercially, as long as you keep the copyright notice, which credits this project.

The positions in `data/places.csv` come from [OpenStreetMap](https://www.openstreetmap.org/copyright), © OpenStreetMap contributors, under the [Open Database License](https://opendatacommons.org/licenses/odbl/1-0/). If you reuse them, credit OpenStreetMap and share an adapted database under the same licence. The clinic list itself comes from NCDC.
