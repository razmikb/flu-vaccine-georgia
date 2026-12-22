"""data/original.csv (wording of the official list) -> cleaned rows. Used once per new official list."""
import csv, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Entries whose address needs a human-made decision instead of the general rules.
# Several items = several real places. An empty list = duplicate of another entry.
ADDRESS = {
    "TB-12": ["ზ. ჭავჭავაძის №7"],
    "TB-14": ["ზ. ფალიაშვილის ქუჩა №40"],  # its second address is TB-15
    "TB-17": ["ეთერ კაკულიას I შესახვევი №1"],
    "TB-10": ["დიღმის მასივი, 5 კვარტალი, 5ა კორპუსი"],
    "TB-26": ["თბილისი-რუსთავის გზატკეცილი №28"],
    "TB-43": ["პეკინის გამზირი №5", "კოსტავას №70"],
    "TB-44": ["ვაშლიჯვარი, ფარჯიანის ქუჩა №3"],
    "TB-45": ["დიდი დიღომი, პეტრიწის ქუჩა №11"],
    "TB-57": ["ვარკეთილი-3, 1 მიკრორაიონი, კორპუსი 17"],
    "TB-60": ["მოსკოვის გამზირი, IV კვარტალი, III კორპუსი"],
    "IM-03": ["აღმაშენებლის ქუჩის I შესახვევი №1"],
    "IM-12": ["ნიკეას №46ბ", "სულხან-საბას №19"],
    "IM-14": ["ი. ოცხელის №2"],
    "MM-04": ["წეროვნის დევნილთა დასახლება"],
    "MM-05": ["წეროვნის დევნილთა დასახლება"],
    "RL-01": ["ბრატისლავა-რაჭის №11"],
    "SZ-01": ["თავისუფლების ქუჩა №143"],
    "SZ-04": ["სოფელი რუხი, №19, №23"],
    "SZ-05": ["კ. გამსახურდიას ქუჩის I შესახვევი №2"],
    "SZ-17": ["სარალიძის ქუჩის I შესახვევი №1"],
    "SZ-18": ["ც. დადიანის №193"],
    "SZ-28": ["ილია გაბლიანის ქუჩა №24"],
    "SJ-05": ["ბ. ჯაყელის ქუჩის I ჩიხი №15"],
    "SJ-06": ["ბორჯომის მუნიციპალიტეტი"],
    "KK-03": ["აღმაშენებლის ქუჩა (უნომრო)"],
    "KK-05": ["რუსთაველის ქუჩა"],
    "SK-04": ["სოფელი ნიქოზი"],
    "SK-05": ["ცხინვალის გზატკეცილი №14ა"],
}
NAME = {
    "SZ-03": "ნლი",
    "SJ-07": "საქართველოს კლინიკები - ნინოწმინდის კლინიკა",
    "AJ-01": "აკადემიკოს ვ. ივერიელის სახელობის ენდოკრინოლოგიის, მეტაბოლოგიისა და დიეტოლოგიის ცენტრი ენმედიცი",
    "SK-02": "გ. აბრამიშვილის სახელობის საქართველოს თავდაცვის სამინისტროს სამხედრო ჰოსპიტალი",
}
# Town differs from the district name
TOWN = {"TB-29": "კოჯორი", "IM-26": "ბორითი", "MM-02": "ბარისახო", "MM-04": "წეროვანი",
        "MM-05": "წეროვანი", "SZ-04": "რუხი", "SZ-15": "ჯვარი", "SZ-17": "ჯვარი",
        "KK-06": "კოდა", "SK-04": "ნიქოზი", "SK-09": "სურამი", "MM-07": "სტეფანწმინდა"}
DISTRICT = {"კრწანისის": "კრწანისი"}


def spaces(s):
    return re.sub(r"\s+", " ", s).strip()


def number_sign(s):
    return re.sub(r"(?<![A-Za-z])(?:N|№)\s*(?=\d)", "№", s)


def clean_name(pid, name):
    if pid in NAME:
        return NAME[pid]
    s = re.sub(r'^(?:შპს|სსიპ|სს|ა\(ა\)იპ)[.,"\s]*', "", spaces(name))
    s = re.sub(r"^ქ\.\s*", "", s)
    s = s.replace("სახ. ", "სახელობის ")
    s = re.sub(r"სამკურნალო - პროფ", "სამკურნალო-პროფ", s)
    s = re.sub(r"სამკურნალო (?=პროფილაქ|დიაგნ)", "სამკურნალო-", s)
    s = re.sub(r"\s-(?=\S)", " - ", s)
    s = re.sub(r"\b([ა-ჰ])\.(?=[ა-ჰ])", r"\1. ", s)
    return spaces(number_sign(s))


def clean_address(pid, addr, district, town):
    if pid in ADDRESS:
        return ADDRESS[pid]
    s = spaces(addr)
    for place in {district, town}:
        s = re.sub(rf"^(?:ქ\.\s*)?{place}(?=[\s,.])[\s,.]*", "", s)
    s = re.sub(r"^(?:სოფ\.|სოფელი)\s*", "სოფელი ", s)
    s = re.sub(r"([ა-ჰ]{2,}\.?|\d+ [ა-ჰ]+)\s+ქ(?:\s*\.|(?=[\s№N\d])|$)\s*", r"\1 ქუჩა ", s)
    s = s.replace("გზატკ.", "გზატკეცილი ")
    s = re.sub(r"\b([ა-ჰ]{1,3})\.\s*(?=[ა-ჰ])", r"\1. ", s)
    s = re.sub(r"(?<=[ა-ჰ])(?=[N№]\s*\d)", " ", s)
    s = re.sub(r"[–]", "-", s).replace("ვაჟა ფშ", "ვაჟა-ფშ")
    s = number_sign(spaces(s))
    s = re.sub(r"(?<=[ა-ჰ]) (?=\d+(?:/\w+)?\s?[ა-ჰ]?$)", " №", s)
    s = re.sub(r"(\d) ([ა-ჰ])$", r"\1\2", s)
    return [s.strip(" ,")]


def clean(rows):
    for r in rows:
        district = DISTRICT.get(r["district"], r["district"])
        town = TOWN.get(r["id"], "თბილისი" if r["region"] == "თბილისი" else district)
        addresses = clean_address(r["id"], r["address"], district, town)
        for i, a in enumerate(addresses):
            yield {"id": r["id"] + ("" if len(addresses) == 1 else "ab"[i]), "name": clean_name(r["id"], r["name"]),
                   "region": r["region"], "district": district, "town": town, "address": a}


def load():
    with open(ROOT / "data/original.csv", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


if __name__ == "__main__":
    w = csv.DictWriter(sys.stdout, ["id", "name", "region", "district", "town", "address"])
    w.writeheader()
    w.writerows(clean(load()))
