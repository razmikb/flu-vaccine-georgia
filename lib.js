// Pure helpers, shared by the page and the tests.

export function parseCsv(text) {
  const rows = [];
  let row = [], cell = "", quoted = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (quoted) {
      if (c === '"' && text[i + 1] === '"') { cell += '"'; i++; }
      else if (c === '"') quoted = false;
      else cell += c;
    } else if (c === '"') quoted = true;
    else if (c === ",") { row.push(cell); cell = ""; }
    else if (c === "\n") { row.push(cell); rows.push(row); row = []; cell = ""; }
    else if (c !== "\r") cell += c;
  }
  if (cell || row.length) { row.push(cell); rows.push(row); }
  const [head, ...body] = rows;
  head[0] = head[0].replace(/^\uFEFF/, "");
  return body.filter((r) => r.length === head.length)
    .map((r) => Object.fromEntries(head.map((h, i) => [h, r[i]])));
}

export function distanceKm(a, b) {
  const rad = (d) => (d * Math.PI) / 180;
  const h = Math.sin(rad(b.lat - a.lat) / 2) ** 2 +
    Math.cos(rad(a.lat)) * Math.cos(rad(b.lat)) * Math.sin(rad(b.lng - a.lng) / 2) ** 2;
  return 12742 * Math.asin(Math.sqrt(h));
}

export function formatDistance(km, approximate = false) {
  const text = km < 1 ? `${Math.max(50, Math.round(km * 20) * 50)} მ` : `${km < 10 ? km.toFixed(1) : Math.round(km)} კმ`;
  return approximate ? `≈ ${text}` : text;
}

const simplify = (s) => s.toLowerCase().replace(/[№#.,"„“()\-–/]/g, " ").replace(/\s+/g, " ").trim();

export function searchText(place) {
  return simplify([place.name, place.address, place.town, place.district, place.region].join(" "));
}

export function matches(place, { query = "", region = "", district = "" }) {
  if (region && place.region !== region) return false;
  if (district && place.district !== district) return false;
  return simplify(query).split(" ").every((word) => place.search.includes(word));
}

export function directionsUrl(place) {
  // An approximate pin would lead people to the wrong door, so send the written address instead.
  const target = place.precision === "exact"
    ? `${place.lat},${place.lng}`
    : `${place.name}, ${place.address}, ${place.town}, საქართველო`;
  return `https://www.google.com/maps/dir/?api=1&destination=${encodeURIComponent(target)}`;
}
