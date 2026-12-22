import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { parseCsv, distanceKm, formatDistance, searchText, matches, directionsUrl } from "../lib.js";

const places = parseCsv(readFileSync(new URL("../data/places.csv", import.meta.url), "utf8"))
  .map((p) => ({ ...p, lat: Number(p.lat), lng: Number(p.lng), search: searchText(p) }));

test("CSV with quotes, commas and Windows line ends", () => {
  assert.deepEqual(parseCsv('a,b\r\n"x, ""y""",2\r\n'), [{ a: 'x, "y"', b: "2" }]);
});
test("distance Tbilisi to Batumi is about 260 km", () => {
  const km = distanceKm({ lat: 41.7, lng: 44.8 }, { lat: 41.65, lng: 41.64 });
  assert.ok(km > 255 && km < 270, String(km));
});
test("distance wording", () => {
  assert.equal(formatDistance(0.32), "300 მ");
  assert.equal(formatDistance(0.99), "1000 მ");
  assert.equal(formatDistance(2.345, true), "≈ 2.3 კმ");
});
test("search ignores the number sign and combines words", () => {
  const found = places.filter((p) => matches(p, { query: "ვეკუას 18" }));
  assert.deepEqual(found.map((p) => p.id), ["TB-03"]);
});
test("filters by region and district", () => {
  assert.equal(places.filter((p) => matches(p, { region: "გურია" })).length, 7);
  assert.equal(places.filter((p) => matches(p, { region: "აჭარა", district: "ქობულეთი" })).length, 2);
});
test("approximate places get directions by address, exact ones by position", () => {
  assert.match(directionsUrl(places.find((p) => p.precision === "exact")), /destination=4\d\.\d+%2C4\d/);
  assert.match(directionsUrl(places.find((p) => p.precision === "town")), /%E1%83/);
});
