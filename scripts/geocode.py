"""Suggest coordinates for cleaned addresses from OpenStreetMap extracts.

Usage: python3 scripts/geocode.py FOLDER [--write] > report.txt
--write REPLACES data/places.csv, including any positions corrected by hand.
FOLDER holds addr.json, streets.json, places.json, health.json from the Overpass API, area Georgia:
  nwr["addr:housenumber"]["addr:street"]      way["highway"]["name"]
  node["place"~"^(city|town|village|suburb|hamlet)$"]
  nwr["amenity"~"^(clinic|hospital|doctors)$"]           all with: out center tags;
precision: exact = that building; street = right street, not the building; town = town centre only.
"""
import collections, csv, json, math, re, sys
from pathlib import Path

import clean

ROM = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10}
SKIP = {"წმ", "ქუჩა", "ქუჩის", "გამზირი", "გამზირის", "გზატკეცილი", "ხეივანი", "მოედანი", "რკალი", "წმინდა", "მეფის", "მეფეს", "ქ"}
# Where to look inside Tbilisi: district centres, plus entries known to sit in a named suburb
DISTRICTS = {"გლდანი": (41.788, 44.812), "დიდუბე": (41.752, 44.779), "ვაკე": (41.710, 44.755), "ისანი": (41.686, 44.840),
             "კრწანისი": (41.674, 44.830), "მთაწმინდა": (41.700, 44.793), "ნაძალადევი": (41.760, 44.795),
             "საბურთალო": (41.724, 44.750), "სამგორი": (41.690, 44.868), "ჩუღურეთი": (41.706, 44.803)}
ANCHOR = {"TB-06": (41.7085, 44.7956), "TB-10": (41.768, 44.775), "TB-39": (41.793, 44.758), "TB-45": (41.793, 44.758),
          "TB-44": (41.753, 44.765), "TB-57": (41.700, 44.878), "TB-59": (41.683, 44.982), "TB-29": (41.664, 44.700)}
TOWN_ALIAS = {"ნიქოზი": "ზემო ნიქოზი"}
# Clinic already pinned on OpenStreetMap under its own name: (part of that name, precision)
CLINIC = {
    "TB-04": ("სამედიცინო ჰოლდინგი 23", "exact"), "TB-12": ("სამკურნალო პროფილაქტიკური ცენტრი #3", "exact"),
    "TB-17": ("პოლიკლინიკა ევექსი", "exact"), "TB-33": ("მკურნალი", "exact"),
    "AJ-05": ("ბათუმის #1 პოლიკლინიკა", "exact"), "AJ-08": ("ფარმალია", "exact"),
    "AJ-12": ("ქობულეთის რეგიონული", "exact"), "GU-07": ("მედალფა", "exact"),
    "IM-02": ("ვანის სამედიცინო ცენტრი", "exact"), "IM-04": ("ელიტე", "exact"), "IM-05": ("ფერომედი", "exact"),
    "IM-17": ("ჰერა", "exact"), "IM-20": ("ბომონდი", "exact"), "IM-24": ("ჯეო ჰოსპიტალი", "exact"),
    "SZ-04": ("რუხის რესპუბლიკური", "exact"), "SJ-03": ("ახალქალაქის ჰოსპიტალი", "exact"),
    "SJ-04": ("ახალციხის რეფერალური", "exact"), "SJ-06": ("ბორჯომის მრავალპროფილური", "exact"),
    "KK-01": ("ბოლნისის ცენტრალური", "exact"), "KK-02": ("ჯეო პოსპიტალსი", "exact"), "KK-03": ("სანო", "exact"),
    "KK-10": ("რუსთავის #2 სამკურნალო", "exact"),
    # The town's hospital, probably the same place but under another name
    "IM-10": ("გომართელის სახელობის", "street"), "IM-12a": ("ნიკეას პოლიკლინიკა", "street"),
    "IM-25": ("ხარაგაულის საავადმყოფო", "street"), "IM-27": ("ხონის რაიონული", "street"),
    "RL-02": ("ჯანდაცვის ცენტრი", "street"), "RL-03": ("ცაგერის ცენტრალური", "street"),
    "RL-04": ("ლენტეხის ცენტრალური", "street"), "SZ-16": ("წალენჯიხის საავადმყოფო", "street"),
    "SZ-21": ("ხობის საავადმყოფო", "street"), "SJ-01": ("ადიგენის ჰოსპიტალი", "street"),
}
# Building found, but the street may be a namesake
DOUBTFUL = {"IM-19"}


def parse(street):
    s = re.sub(r"[\xa0–-]", " ", street)
    lane = None
    m = re.search(r"(?:\b([IVX]+)|(?:მე )?\b(\d+)(?: ?ლი| ?ე)?) (შესახვევ|ჩიხ)ი", s)
    if m:
        lane = (ROM.get(m[1]) if m[1] else int(m[2]), m[3])
        s = s.replace(m[0], " ")
    elif re.search("შესახვევ|ჩიხ", s):
        lane = (0, "?")
        s = re.sub(r"(შესახვევ|ჩიხ)ი", " ", s)
    words = [w for w in re.split(r"[\s,.()]+", s) if w and w not in SKIP]
    short = [w for w in words if not w.isdigit() and (len(w) <= 2 or w + "." in street)]
    return {w for w in words if w not in short}, short, lane


def same_street(q, o):
    if q[2] != o[2] or not q[0] or not q[0] <= o[0]:
        return False
    extra = o[0] - q[0]
    if q[1] and not extra and o[1]:
        return bool(set(q[1]) & set(o[1]))
    return all(not extra or any(w.startswith(i) for w in extra) for i in q[1])


def number(s):
    return re.sub(r'[\s/\-"“„]', "", s).lower()


def base(s):
    m = re.match(r"\d{1,3}(?!\d)", s)
    return int(m[0]) if m else None


def km(a, b):
    return 111.2 * math.hypot(a[0] - b[0], (a[1] - b[1]) * math.cos(math.radians(42)))


def cluster(points, link):
    groups = []
    for p in points:
        hit = [g for g in groups if any(km(p[0], x[0]) < link for x in g)]
        groups = [g for g in groups if g not in hit] + [sum(hit, []) + [p]]
    return groups


def middle(group):
    c = (sum(p[0][0] for p in group) / len(group), sum(p[0][1] for p in group) / len(group))
    return min((p[0] for p in group), key=lambda x: km(x, c))


def main(folder, write):
    def read(name):
        path = folder / f"{name}.json"
        for e in json.loads(path.read_text(encoding="utf-8"))["elements"]:
            c = e.get("center", e)
            yield (c["lat"], c["lon"]), e["tags"]

    addr = [(p, parse(t["addr:street"]), number(t["addr:housenumber"]), t["addr:street"]) for p, t in read("addr")]
    ways = [(p, parse(t["name"]), "", t["name"]) for p, t in read("streets")]
    places = collections.defaultdict(list)
    for p, t in read("places"):
        for n in {t.get("name"), t.get("name:ka")} - {None}:
            places[n].append((["city", "town", "village", "suburb", "hamlet"].index(t["place"]), p))
    health = [(p, t.get("name:ka") or t.get("name", "")) for p, t in read("health")]
    out = []
    for r in clean.clean(clean.load()):
        tb = r["region"] == "თბილისი"
        ref = places.get(r["district"], [(0, None)]) if not tb else [(0, (41.70, 44.80))]
        ref = min(ref, key=lambda x: x[0])[1]
        found = places.get(TOWN_ALIAS.get(r["town"], r["town"]), [])
        town = min(found, key=lambda x: km(x[1], ref) if ref else x[0])[1] if found else ref
        a = ANCHOR.get(r["id"], DISTRICTS.get(r["district"]) if tb else town)
        rad = (1.8 if r["id"] in ANCHOR else 5) if tb else 9 if r["town"] in ("ქუთაისი", "ბათუმი") else 5
        street, _, no = r["address"].partition("№")
        q, no = parse(street.split(",")[-1] if "," in street else street), number(no.split(",")[0])
        hits = [] if street.startswith("სოფელი") else [x for x in addr if km(x[0], a) < rad and same_street(q, x[1])]
        lines = [] if street.startswith("სოფელი") else [x for x in ways if km(x[0], a) < rad and same_street(q, x[1])]
        exact = cluster([x for x in hits if no and x[2] == no], 0.15)
        info, prec, pos = "", "town", a
        nearest = lambda gs: min(gs, key=lambda g: min(km(x[0], a) for x in g))
        if exact:
            g = nearest(exact)
            prec, pos, info = ("exact" if len(exact) == 1 else "street"), middle(g), f"{len(exact)} places; {g[0][3]}"
        elif hits or lines:
            g = nearest(cluster(hits + lines, 0.6))
            numbered = [x for x in g if base(no) and x[2] and base(x[2])]
            prec = "street"
            if numbered:
                b = min(numbered, key=lambda x: (abs(base(x[2]) - base(no)) + (0.5 if (base(x[2]) - base(no)) % 2 else 0)))
                pos, info = b[0], f"closest №{b[2]}; {b[3]}"
            else:
                pos, info = middle(g), f"street middle; {g[0][3]}"
        if r["id"] in DOUBTFUL:
            prec = "street"
        if r["id"] in CLINIC:
            part, prec = CLINIC[r["id"]]
            pos, info = min(((p, n) for p, n in health if part in n), key=lambda x: km(x[0], a))
            assert km(pos, a) < 6, (r["id"], info)
        near = sorted((km(pos, p), n) for p, n in health if n)[:6]
        poi = "; ".join(f"{k * 1000:.0f}m {n}" for k, n in near if k < (0.25 if prec == "exact" else 4))
        out.append({**r, "precision": prec, "lat": round(pos[0], 6), "lng": round(pos[1], 6), "info": info.replace("\xa0", " "), "poi": poi})
    if write:
        fields = ["id", "name", "region", "district", "town", "address", "lat", "lng", "precision"]
        with open(clean.ROOT / "data/places.csv", "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fields, extrasaction="ignore", lineterminator="\n")
            w.writeheader()
            w.writerows(out)
    (folder / "matches.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print(collections.Counter(d["precision"] for d in out))
    for d in out:
        print(d["id"], d["precision"], d["name"][:45], "|", d["town"], d["address"], "|", d["info"], "|", d["poi"])


if __name__ == "__main__":
    main(Path(sys.argv[1]), "--write" in sys.argv)
