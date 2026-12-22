/* global L */
import { parseCsv, distanceKm, formatDistance, searchText, matches, directionsUrl } from "./lib.js";

const $ = (id) => document.getElementById(id);
const GEORGIA = [[41.05, 41.5], [43.25, 46.6]];
const state = { places: [], me: null, selected: null };

// minZoom must be a whole number: otherwise markercluster never draws a lone pin.
const map = L.map("map", { zoomControl: false, minZoom: 5 });

// Whole-number zoom levels leave Georgia tiny on phones, so this one view may use an in-between level.
function showGeorgia() {
  map.options.zoomSnap = 0.1;
  map.fitBounds(GEORGIA, { animate: false });
  map.options.zoomSnap = 1;
}
showGeorgia();
L.control.zoom({ position: "topright", zoomInTitle: "მიახლოება", zoomOutTitle: "დაშორება" }).addTo(map);
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxZoom: 19,
  attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
}).addTo(map);
map.attributionControl.setPrefix('<a href="https://github.com/razmikb/flu-vaccine-georgia" target="_blank" rel="noopener noreferrer">GitHub</a>');

const clusters = L.markerClusterGroup({
  showCoverageOnHover: false,
  animate: false, // a new search during the animation can lose pins
  maxClusterRadius: 46,
  iconCreateFunction: (c) => L.divIcon({ className: "cluster", html: `<span>${c.getChildCount()}</span>`, iconSize: [42, 42] }),
}).addTo(map);

const pin = (place, active) => L.divIcon({
  className: `pin${place.precision === "exact" ? "" : " approx"}${active ? " active" : ""}`,
  html: "<span></span>",
  iconSize: [30, 38],
  iconAnchor: [15, 36],
});

function element(tag, className, text) {
  const e = document.createElement(tag);
  if (className) e.className = className;
  if (text) e.textContent = text;
  return e;
}

function describe(place, box) {
  box.append(element("strong", "name", place.name));
  const where = place.address.includes(place.town.slice(0, -1)) ? place.address : `${place.address}, ${place.town}`;
  box.append(element("span", "address", where));
  const meta = element("span", "meta");
  if (state.me && place.precision !== "town") meta.append(element("span", "distance", formatDistance(place.km, place.precision !== "exact")));
  if (place.precision !== "exact") meta.append(element("span", "badge", place.precision === "town" ? "ნაჩვენებია მხოლოდ დასახლება" : "მიახლოებითი მდებარეობა"));
  if (meta.childNodes.length) box.append(meta);
}

function setView(view) {
  document.body.dataset.view = view;
  $("show-map").setAttribute("aria-pressed", String(view !== "list"));
  $("show-list").setAttribute("aria-pressed", String(view === "list"));
  map.invalidateSize();
}

function closeCard() {
  if (state.selected) clusters.addLayer(state.selected.marker);
  state.selected = null;
  state.highlight?.remove();
  $("card").hidden = true;
  document.querySelector(".item.active")?.classList.remove("active");
}

function select(place, { move = true } = {}) {
  closeCard();
  state.selected = place;
  // Swap the normal pin for one outside the clusters, so the chosen place is always visible, once.
  clusters.removeLayer(place.marker);
  state.highlight = L.marker(place.marker.getLatLng(), { icon: pin(place, true), zIndexOffset: 1000, interactive: false, keyboard: false }).addTo(map);
  $("card-body").replaceChildren();
  describe(place, $("card-body"));
  $("card-hint").hidden = place.precision === "exact";
  $("card-go").href = directionsUrl(place);
  $("card").hidden = false;
  place.item?.classList.add("active");
  if (document.body.dataset.view === "list") setView("map");
  const go = () => {
    if (state.selected === place) moveTo(place, move ? Math.max(Math.round(map.getZoom()), 17) : map.getZoom());
  };
  // A zoom in progress would override the jump, so let it finish. (map.stop() starts a zoom of its own.)
  if (map._animatingZoom) map.once("zoomend", () => setTimeout(go));
  else go();
}

// Centre the pin in the free part of the map, above the card.
function moveTo(place, zoom) {
  const box = $("map").getBoundingClientRect();
  const card = $("card").getBoundingClientRect();
  const free = card.width > box.width * 0.6 ? card.top - box.top : box.height;
  const at = map.project(place.marker.getLatLng(), zoom).add([0, box.height / 2 - Math.max(free * 0.6, 44)]);
  map.setView(map.unproject(at, zoom), zoom, { animate: false });
}

function visiblePlaces() {
  const filter = { query: $("search").value, region: $("region").value, district: $("district").value };
  const found = state.places.filter((p) => matches(p, filter));
  // A town-only pin can look closer than it is, so it ranks a little lower.
  const rank = (p) => p.km + (p.precision === "town" ? 2 : 0);
  return state.me ? found.sort((a, b) => rank(a) - rank(b)) : found;
}

function render({ fit = false } = {}) {
  const found = visiblePlaces();
  if (state.selected && !found.includes(state.selected)) closeCard();
  clusters.clearLayers();
  clusters.addLayers(found.filter((p) => p !== state.selected).map((p) => p.marker));
  $("count").textContent = `${found.length} ადგილი${state.me ? " · უახლოესი პირველია" : ""}`;
  $("empty").hidden = found.length > 0;
  $("list").replaceChildren(...found.map((p) => {
    const li = document.createElement("li");
    const b = element("button", `item${p === state.selected ? " active" : ""}`);
    b.type = "button";
    describe(p, b);
    b.addEventListener("click", () => select(p));
    p.item = b;
    li.append(b);
    return li;
  }));
  $("clear").hidden = !($("search").value || $("region").value || $("district").value);
  if (fit && found.length) {
    const all = found.length === state.places.length;
    if (all) showGeorgia();
    else map.fitBounds(L.latLngBounds(found.map((p) => p.marker.getLatLng())), { padding: [40, 40], maxZoom: 15, animate: false });
  }
}

function fillSelect(select, first, values) {
  select.replaceChildren(new Option(first, ""), ...values.map((v) => new Option(v, v)));
}

function fillDistricts() {
  const region = $("region").value;
  const names = new Set(state.places.filter((p) => p.region === region).map((p) => p.district));
  fillSelect($("district"), "ყველა რაიონი", [...names].sort((a, b) => a.localeCompare(b, "ka")));
  $("district").disabled = !region;
}

function notice(text) {
  $("notice").textContent = text;
  $("notice").hidden = !text;
}

function showNearest(position) {
  state.me = { lat: position.coords.latitude, lng: position.coords.longitude };
  state.places.forEach((p) => { p.km = distanceKm(state.me, p); });
  $("search").value = "";
  $("region").value = "";
  fillDistricts();
  closeCard();
  render();
  state.dot?.remove();
  state.dot = L.marker(state.me, { icon: L.divIcon({ className: "me", iconSize: [20, 20] }), alt: "თქვენი მდებარეობა", interactive: false }).addTo(map);
  setView("near");
  $("panel").scrollTop = 0;
  const nearest = visiblePlaces().slice(0, 3).map((p) => p.marker.getLatLng());
  map.fitBounds(L.latLngBounds([state.me, ...nearest]), { padding: [45, 45], maxZoom: 16, animate: false });
}

$("near").addEventListener("click", () => {
  notice("");
  if (!navigator.geolocation) return notice("ეს ბრაუზერი მდებარეობას ვერ ადგენს. მოძებნეთ ქალაქით ან ქუჩით.");
  $("near").disabled = true;
  $("near-text").textContent = "ვეძებ…";
  const done = () => { $("near").disabled = false; $("near-text").textContent = "ჩემთან ახლოს"; };
  navigator.geolocation.getCurrentPosition(
    (p) => { done(); showNearest(p); },
    (e) => {
      done();
      notice(e.code === 1
        ? "მდებარეობაზე წვდომა არ დაუშვით. შეგიძლიათ მოძებნოთ ან აირჩიოთ რეგიონი."
        : "მდებარეობა ვერ დადგინდა. სცადეთ თავიდან ან აირჩიეთ რეგიონი.");
    },
    { enableHighAccuracy: true, timeout: 12000, maximumAge: 60000 },
  );
});

let typing;
$("search").addEventListener("input", () => { clearTimeout(typing); typing = setTimeout(() => render({ fit: true }), 200); });
$("region").addEventListener("change", () => { fillDistricts(); render({ fit: true }); });
$("district").addEventListener("change", () => render({ fit: true }));
$("clear").addEventListener("click", () => { $("search").value = ""; $("region").value = ""; fillDistricts(); render({ fit: true }); });
$("show-map").addEventListener("click", () => setView("map"));
$("show-list").addEventListener("click", () => setView("list"));
$("card-close").addEventListener("click", closeCard);
$("about-open").addEventListener("click", () => $("about").showModal());
$("about-close").addEventListener("click", () => $("about").close());
map.on("click", closeCard);
new ResizeObserver(() => map.invalidateSize()).observe($("map"));

try {
  const response = await fetch("data/places.csv");
  if (!response.ok) throw new Error(String(response.status));
  state.places = parseCsv(await response.text()).map((p) => {
    const place = { ...p, lat: Number(p.lat), lng: Number(p.lng), search: searchText(p) };
    place.marker = L.marker([place.lat, place.lng], { icon: pin(place, false), alt: place.name, title: place.name });
    place.marker.on("click", () => select(place, { move: false }));
    return place;
  });
  fillSelect($("region"), "ყველა რეგიონი", [...new Set(state.places.map((p) => p.region))]);
  fillDistricts();
  render();
} catch {
  notice("მონაცემები ვერ ჩაიტვირთა. განაახლეთ გვერდი.");
}
