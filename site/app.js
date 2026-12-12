"use strict";

const SVG_NS = "http://www.w3.org/2000/svg";
const $ = (id) => document.getElementById(id);
const fmtMoney = (v) => "$" + Math.round(v).toLocaleString("en-CA");
const fmtIdx = (v) => Math.round(v).toString();
const fmtPct = (v) => (v >= 0 ? "+" : "") + Math.round(v) + "%";

// Per-city look: badge colour, where the badge floats relative to the city's true position (px), label side.
const CITY_STYLE = {
  vancouver: { color: "#0a9e8a", dx: -22, dy: -30, side: "right" },
  calgary:   { color: "#d63c3c", dx: 28, dy: 22, side: "right" },
  edmonton:  { color: "#e87a16", dx: 24, dy: -28, side: "right" },
  winnipeg:  { color: "#2c4a9e", dx: 0, dy: -36, side: "right" },
  toronto:   { color: "#c2337a", dx: -30, dy: 32, side: "left" },
  ottawa:    { color: "#2e9e44", dx: -36, dy: -32, side: "left" },
  montreal:  { color: "#7b4fe0", dx: 34, dy: 34, side: "right" },
  quebec:    { color: "#1f8fd6", dx: 30, dy: -32, side: "right" },
};
// Simple landmark glyphs, drawn on a 24x24 grid in white.
const FILL = 'fill="#fff"', ST = 'fill="none" stroke="#fff" stroke-linecap="round" stroke-linejoin="round"';
const GLYPHS = {
  // CN Tower
  toronto: `<path ${FILL} d="M11.400 1.200h1.200v5.600h-1.200z"/><path ${FILL} d="M8.800 7.300c0-.7 1.400-1.200 3.200-1.200s3.200.5 3.200 1.200v1.500c0 .7-1.400 1.300-3.200 1.300s-3.200-.6-3.200-1.300z"/><path ${FILL} d="M10.900 9.800h2.200l1.700 12.700H9.200z"/>`,
  // Peace Tower
  ottawa: `<path ${FILL} d="M12 1.5l3 6.5H9z"/><path ${FILL} fill-rule="evenodd" d="M9.3 8.6h5.4v13.9H9.3zM12 10.4a1.7 1.7 0 1 0 0 3.4 1.7 1.7 0 1 0 0-3.4z"/><path ${FILL} d="M4.6 17h3.8v5.5H4.6zM15.6 17h3.8v5.5h-3.8z"/>`,
  // Olympic Stadium
  montreal: `<path ${FILL} d="M21.5 21.5h-5L8.4 4.4l2.2-.9z"/><path ${FILL} d="M1.5 18.6c0-1.8 3.3-3.2 7.4-3.2 2 0 3.800.3 5.100.9l2.300 5.200H5.200C2.900 20.900 1.500 19.800 1.500 18.600z"/><path ${ST} stroke-width=".8" d="M9.3 4.600L3.800 15.800M9.300 4.600l-.6 10.600"/>`,
  // Château Frontenac
  quebec: `<path ${FILL} d="M12 1.8l3.6 7.4H8.4z"/><path ${FILL} d="M9 9.8h6v12.7H9z"/><path ${FILL} d="M5.6 9.2l2.6 4.6H3zM3.6 14.4h4.6v8.1H3.6z"/><path ${FILL} d="M18.4 9.2l2.6 4.6h-5.2zM15.8 14.4h4.6v8.1h-4.6z"/>`,
  // Esplanade Riel bridge
  winnipeg: `<path ${FILL} d="M2.2 13.800c0-1.300.7-2.400 1.800-3 .5-2.700 2.800-4.700 5.600-4.700 1.900 0 3.500.8 4.700 1.900 2.300.2 4.500.9 5.900 2.200 1 .9 1.400 2.200 1.400 3.500v2.800h-1.100l-.5-1.800c-.3.4-.7.700-1.100 1l.5 4.800h-1.900l-.9-4.100c-1.400.3-2.900.3-4.300.1l-.5 4h-1.900l-.4-4.900c-.8-.4-1.500-1-2-1.700l-1.500 1.500c-.6.600-1.500.7-2.200.2l-1-.7c-.4-.3-.6-.7-.6-1.100z"/>`,
  // Cowboy hat
  calgary: `<path ${FILL} d="M1.5 15.2c2.4 3.6 6.4 5.3 10.5 5.3s8.1-1.7 10.5-5.3c-2.6 1.6-6.4 2.4-10.5 2.4S4.1 16.8 1.5 15.2z"/><path ${FILL} d="M6.6 15.6C6.4 10 7.4 5 9.4 5c1 0 1.6 1 2.6 1s1.6-1 2.6-1c2 0 3 5 2.8 10.6-1.6.5-3.4.8-5.4.8s-3.8-.3-5.4-.8z"/>`,
  // Oil derrick
  edmonton: `<path ${ST} stroke-width="1.5" d="M7 22L11 4h2l4 18M8.3 16h7.4M9.4 11h5.2M8.3 16l6.3-5M15.7 16L9.4 11M6 22h12M10.5 4V2h3v2"/>`,
  // Mountains and sea
  vancouver: `<path ${FILL} d="M1.5 17L8 5.5l3.4 5.2L14.5 7l8 10z"/><path ${ST} stroke-width="1.5" d="M2 20.6c1.7-1.6 3.3-1.6 5 0s3.3 1.6 5 0 3.3-1.6 5 0 3.3 1.6 5 0"/>`,
};
const glyphSvg = (id) => `<svg viewBox="0 0 24 24" aria-hidden="true">${GLYPHS[id]}</svg>`;
// Pastel fills, chosen so neighbouring provinces differ. Decorative only.
const PROVINCE_CLASS = { BC: "a", AB: "b", SK: "c", MB: "d", ON: "e", QC: "c", NB: "d", NS: "b", PE: "e", NL: "a", YT: "d", NT: "e", NU: "f" };

let DATA = null;
let CANADA = null;
let map = null;
const markers = {};

const state = {
  city: null,
  source: "Employment income", // the only income source the site shows
  age: "15 years and over",
  gender: "Total - Gender",
  housing: "rent_median",
  sub: "2br",
  base: null,
  // "": the price itself; "total": price plus all mortgage interest; "pay": the monthly payment at purchase
  mort: "", down: 20, term: "f5",
  tax: false, cpp: false, ei: false, // subtract income tax, CPP/QPP, EI from employment income
  // "ratio": housing cost relative to income; "index": both series indexed to the base year;
  // "tax": income tax as a share of median employment income;
  // "save": savings after rent against the down payment on a home
  view: "ratio",
  rent: null, rentSub: null, buy: null, buySub: null, // what the "save" view rents and buys
  keep: 30, // percent of income left after rent that is saved
  ret: 7, // annual return on savings, percent
  win0: 2010, win1: 2020, // years the time-to-save estimates take their trends from
  saveAge: "15 years and over", // age group in the time-to-save view: all ages unless changed
};

// ---------- helpers ----------
function el(tag, attrs = {}, text) {
  const e = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (text !== undefined) e.textContent = text;
  return e;
}
function option(sel, value, label) {
  const o = document.createElement("option");
  o.value = value;
  o.textContent = label;
  sel.appendChild(o);
}
function measureById(id) { return DATA.housing.measures.find((m) => m.id === id); }
function cityById(id) { return DATA.cities.find((c) => c.id === id); }
function toMap(arr) {
  const m = new Map();
  // The third item is CMHC's reliability grade, or "est" for an estimate from before its figures start.
  for (const [y, v, q] of arr || []) if (v != null) m.set(y, q === "est" ? { v, q: "", est: true } : { v, q: q || "" });
  return m;
}
function ageLabel(id) { return DATA.income.ages.find((a) => a.id === id)?.label ?? id; }
function genderLabel(id) { return DATA.income.genders.find((g) => g.id === id)?.label ?? id; }

// The tax is worked out for a filer under 65, so the 65+ group is left out.
function canTax() { return ageNow() !== "65 years and over"; }
// A saver grows older over the years, so the "save" view follows all ages together.
function ageNow() { return state.view === "save" ? state.saveAge : state.age; }
const DEDUCTIONS = ["tax", "cpp", "ei"];
const inQuebec = () => cityById(state.city)?.province === "QC";
const deductionName = (k) => ({ tax: "income tax", cpp: inQuebec() ? "QPP" : "CPP", ei: inQuebec() ? "EI + QPIP" : "EI" })[k];
function deductOn() { return canTax() ? DEDUCTIONS.filter((k) => state[k]) : []; }
function listNames(keys) {
  const n = keys.map(deductionName);
  return n.length > 1 ? n.slice(0, -1).join(", ") + " and " + n[n.length - 1] : n[0] || "";
}
// Year -> { tax, cpp, ei } paid on the median, for the years the tax tables cover.
function deductionSeries() {
  const m = new Map();
  for (const [y, tax, cpp, ei] of (DATA.income.deductions[state.city] || {})[`${state.source}|${ageNow()}|${state.gender}`] || []) {
    m.set(y, { tax, cpp, ei });
  }
  return m;
}
function seriesFor(set) {
  return toMap((set[state.city] || {})[`${state.source}|${ageNow()}|${state.gender}`]);
}
function incomeShort() {
  const on = deductOn();
  return !on.length ? "Median income" : on.join() === "tax" ? "After-tax income" : "Net income";
}

function incomeSeries() {
  const gross = seriesFor(DATA.income.series), on = deductOn();
  if (!on.length) return gross;
  const net = new Map();
  for (const [y, d] of deductionSeries()) {
    if (gross.has(y)) net.set(y, { v: gross.get(y).v - on.reduce((s, k) => s + d[k], 0), q: gross.get(y).q });
  }
  return net;
}
function housingSeries() {
  const m = toMap((DATA.housing.series[state.city] || {})[`${state.housing}|${state.sub}`]);
  if (!mortMode()) return m;
  const out = new Map();
  for (const [y, o] of m) {
    if (!DATA.mortgage.rules[y]) continue;
    const mo = mortgage(y, o.v);
    out.set(y, payOn() ? { ...mo, v: mo.payment, proj: false, q: o.q, est: o.est } : { ...mo, q: o.q, est: o.est });
  }
  return out;
}
function incomeName() {
  const who = [];
  if (state.gender !== "Total - Gender") who.push(genderLabel(state.gender).toLowerCase());
  if (ageNow() !== "15 years and over") who.push("aged " + ageLabel(ageNow()));
  return `Median employment income${deductOn().length ? " after " + listNames(deductOn()) : ""}${who.length ? ", " + who.join(" ") : ""}`;
}
function housingName() {
  const m = measureById(state.housing);
  const sub = m.subs.find((s) => s.id === state.sub);
  return `${m.label}, ${sub.label.toLowerCase()}${payOn() ? ", monthly mortgage payment" : mortOn() ? ", with mortgage interest" : ""}`;
}
// ---------- mortgage ----------
// Total cost of buying with a mortgage: down payment plus every payment over the amortization.
// Rates, insurance premiums and down-payment rules come from data/mortgage/ in the repository.
const AMORT_YEARS = 25;
const TERMS = {
  f5: { years: 5, label: "5-year fixed" },
  f3: { years: 3, label: "3-year fixed" },
  f1: { years: 1, label: "1-year fixed" },
  var: { years: 1, label: "Variable" },
};
function mortMode() { return measureById(state.housing).kind === "price" ? state.mort : ""; }
function mortOn() { return mortMode() === "total"; }
function payOn() { return mortMode() === "pay"; }
// Rent and mortgage payments are monthly and shown as a share of income; prices as a multiple of it.
function monthly() { return measureById(state.housing).kind === "rent" || payOn(); }
// Smallest down payment allowed that year, as a share of the price.
function minDown(year, price) {
  const r = DATA.mortgage.rules[year];
  if (r.max_insurable_price && price >= r.max_insurable_price) return r.uninsured_min_down_pct / 100;
  const tier = r.second_tier_price ?? Infinity;
  return (Math.min(price, tier) * r.min_down_pct + Math.max(0, price - tier) * (r.second_tier_pct ?? 0)) / 100 / price;
}
function mortgage(year, price) {
  const M = DATA.mortgage, rule = M.rules[year];
  const down = Math.min(1, Math.max(state.down / 100, minDown(year, price)));
  const loan = price * (1 - down);
  const insured = down < rule.uninsured_min_down_pct / 100 - 1e-9;
  let premium = 0;
  if (insured) {
    const ltv = (1 - down) * 100;
    const bands = M.premiums[year];
    premium = loan * (bands.find(([max]) => ltv <= max + 1e-9) || bands[bands.length - 1])[1] / 100;
  }
  const rates = M.rates[insured ? "insured" : "uninsured"][state.term];
  const step = TERMS[state.term].years;
  let balance = loan + premium, paid = 0, projected = false, rate = null, first = 0;
  for (let t = 0; t < AMORT_YEARS && balance > 0; t += step) {
    if (year + t > M.last_year) projected = true; // no rate published yet: hold the latest one
    const r = rates[Math.min(year + t, M.last_year)];
    if (rate == null) rate = r;
    // Fixed rates compound twice a year in Canada; variable rates monthly.
    const i = state.term === "var" ? r / 1200 : Math.pow(1 + r / 200, 1 / 6) - 1;
    const left = (AMORT_YEARS - t) * 12, months = Math.min(step, AMORT_YEARS - t) * 12;
    const payment = balance * i / (1 - Math.pow(1 + i, -left));
    const growth = Math.pow(1 + i, months);
    if (!t) first = payment;
    paid += payment * months;
    balance = balance * growth - payment * (growth - 1) / i;
  }
  return { v: price * down + paid, price, down, minDown: down > state.down / 100 + 1e-9, premium,
           interest: paid - loan - premium, rate, proj: projected, payment: first };
}


// ---------- URL state ----------
function writeHash() {
  if (!state.city) { history.replaceState(null, "", location.pathname); return; }
  const p = new URLSearchParams({
    city: state.city, age: state.age, gender: state.gender,
    housing: state.housing, sub: state.sub, base: state.base ?? "", view: state.view,
  });
  for (const k of DEDUCTIONS) if (state[k]) p.set(k, "1");
  if (state.mort) { p.set("mort", state.mort); p.set("down", state.down); p.set("term", state.term); }
  if (state.view === "save") {
    p.set("down", state.down);
    p.set("keep", state.keep);
    p.set("ret", state.ret);
    if (state.win0 !== 2010 || state.win1 !== 2020) { p.set("from", state.win0); p.set("to", state.win1); }
    if (state.saveAge !== "15 years and over") p.set("sage", state.saveAge);
    for (const k of ["rent", "rentSub", "buy", "buySub"]) if (state[k]) p.set(k, state[k]);
  }
  history.replaceState(null, "", "#" + p.toString());
}
function readHash() {
  const p = new URLSearchParams(location.hash.slice(1));
  if (!p.get("city") || !cityById(p.get("city"))) return;
  state.city = p.get("city");
  if (p.get("age")) state.age = p.get("age");
  if (DATA.income.ages.some((a) => a.id === p.get("sage"))) state.saveAge = p.get("sage");
  if (p.get("gender")) state.gender = p.get("gender");
  if (p.get("housing") && measureById(p.get("housing"))) state.housing = p.get("housing");
  if (p.get("sub")) state.sub = p.get("sub");
  if (p.get("base")) state.base = Number(p.get("base"));
  for (const k of DEDUCTIONS) state[k] = p.get(k) === "1";
  state.mort = { 1: "total", total: "total", pay: "pay" }[p.get("mort")] || "";
  if (Number(p.get("down")) >= 5 && Number(p.get("down")) <= 100) state.down = Number(p.get("down"));
  if (TERMS[p.get("term")]) state.term = p.get("term");
  if (["index", "ratio", "tax", "save"].includes(p.get("view"))) state.view = p.get("view");
  for (const k of ["rent", "rentSub", "buy", "buySub"]) if (p.get(k)) state[k] = p.get(k);
  if (Number(p.get("keep")) >= 1 && Number(p.get("keep")) <= 100) state.keep = Number(p.get("keep"));
  if (Number(p.get("from")) > 1900 && Number(p.get("to")) > Number(p.get("from"))) { state.win0 = Number(p.get("from")); state.win1 = Number(p.get("to")); }
  if (p.get("ret") && Number(p.get("ret")) >= 0 && Number(p.get("ret")) <= 30) state.ret = Number(p.get("ret"));
}

// ---------- map ----------
// The map is drawn from pre-projected province outlines (see scripts/build_map.py), so it shows Canada only.
function initMap() {
  const [[x0, y0], [x1, y1]] = CANADA.bounds;
  const bounds = L.latLngBounds([y0, x0], [y1, x1]);
  map = L.map("map", { crs: L.CRS.Simple, zoomSnap: 0.1, zoomDelta: 0.5, minZoom: -3, maxZoom: 3, maxBoundsViscosity: 0.8 });
  map.attributionControl.setPrefix(false).addAttribution("Natural Earth");
  map.fitBounds(bounds); // the view must be set before markers have elements
  L.geoJSON(CANADA.provinces, {
    interactive: false,
    style: (f) => ({ className: "prov prov-" + (PROVINCE_CLASS[f.properties.id] || "a"), fillOpacity: 1 }),
  }).addTo(map);
  for (const c of DATA.cities) {
    const st = CITY_STYLE[c.id];
    const [x, y] = CANADA.cities[c.id];
    const k = Math.max(0, 1 - 19 / Math.hypot(st.dx, st.dy)); // stop the stem at the badge's edge
    const html =
      `<div class="pin" data-city="${c.id}" style="--city:${st.color};--dx:${st.dx}px;--dy:${st.dy}px">` +
      `<svg class="stem" viewBox="-60 -60 120 120"><line x1="0" y1="0" x2="${(st.dx * k).toFixed(1)}" y2="${(st.dy * k).toFixed(1)}"/><circle r="3.5"/></svg>` +
      `<button class="pin-btn" type="button" aria-label="${c.name}">${glyphSvg(c.id)}</button>` +
      `<span class="pin-label ${st.side}">${c.name}</span></div>`;
    const m = L.marker([y, x], { icon: L.divIcon({ className: "", html, iconSize: [0, 0] }), keyboard: false }).addTo(map);
    m.getElement().querySelector(".pin-btn").addEventListener("click", () => selectCity(c.id));
    markers[c.id] = m;
  }
  const fit = () => {
    map.fitBounds(bounds, { padding: [6, 6] });
    map.setMinZoom(map.getBoundsZoom(bounds) - 0.3);
    map.setMaxBounds(bounds.pad(0.35));
  };
  fit();
  window.addEventListener("resize", fit);
}
function highlightMarker() {
  for (const [id, m] of Object.entries(markers)) {
    m.getElement().querySelector(".pin").classList.toggle("on", id === state.city);
    m.setZIndexOffset(id === state.city ? 1000 : 0);
  }
}

// ---------- controls ----------
function initControls() {
  for (const a of DATA.income.ages) option($("age"), a.id, a.label);
  for (const g of DATA.income.genders) option($("gender"), g.id, g.label);
  for (const m of DATA.housing.measures) option($("housing-measure"), m.id, m.label);

  const btns = $("city-buttons");
  for (const c of DATA.cities) {
    const b = document.createElement("button");
    b.type = "button";
    b.style.setProperty("--city", CITY_STYLE[c.id].color);
    const badge = document.createElement("span");
    badge.className = "badge";
    badge.innerHTML = glyphSvg(c.id);
    b.append(badge, document.createTextNode(c.name));
    b.addEventListener("click", () => selectCity(c.id));
    btns.appendChild(b);
  }

  $("age").addEventListener("change", (e) => { state[state.view === "save" ? "saveAge" : "age"] = e.target.value; render(); });
  $("gender").addEventListener("change", (e) => { state.gender = e.target.value; render(); });
  for (const k of DEDUCTIONS) $(k).addEventListener("change", (e) => { state[k] = e.target.checked; render(); });
  $("housing-measure").addEventListener("change", (e) => {
    state.housing = e.target.value;
    const m = measureById(state.housing);
    if (!m.subs.some((s) => s.id === state.sub)) state.sub = m.default_sub;
    render();
  });
  $("housing-sub").addEventListener("change", (e) => { state.sub = e.target.value; render(); });
  for (const [id, t] of Object.entries(TERMS)) option($("term"), id, t.label);
  $("mort").addEventListener("change", (e) => { state.mort = e.target.value; render(); });
  $("term").addEventListener("change", (e) => { state.term = e.target.value; render(); });
  for (const id of ["down", "save-down"]) $(id).addEventListener("change", (e) => {
    state.down = Math.min(100, Math.max(5, Number(e.target.value) || 20));
    render();
  });
  for (const [id, key, subKey] of [["rent-measure", "rent", "rentSub"], ["buy-measure", "buy", "buySub"]]) {
    $(id).addEventListener("change", (e) => { state[key] = e.target.value; state[subKey] = null; render(); });
  }
  $("rent-sub").addEventListener("change", (e) => { state.rentSub = e.target.value; render(); });
  $("keep").addEventListener("change", (e) => {
    state.keep = Math.min(100, Math.max(1, Number(e.target.value) || 30));
    render();
  });
  $("ret").addEventListener("change", (e) => {
    state.ret = Math.min(30, Math.max(0, Number(e.target.value) || 0));
    render();
  });
  $("buy-sub").addEventListener("change", (e) => { state.buySub = e.target.value; render(); });
  $("base").addEventListener("input", (e) => {
    state.base = Number(e.target.dataset.years.split(",")[Number(e.target.value)]);
    render();
  });
  $("close").addEventListener("click", () => { state.city = null; render(); });
  // The two ends of the trend window keep at least a year between them.
  $("win0").addEventListener("change", (e) => {
    state.win0 = Math.round(Number(e.target.value)) || 2010;
    state.win1 = Math.max(trendWin[1], state.win0 + 1);
    render();
  });
  $("win1").addEventListener("change", (e) => {
    state.win1 = Math.round(Number(e.target.value)) || 2020;
    state.win0 = Math.min(trendWin[0], state.win1 - 1);
    render();
  });
  for (const v of VIEWS) {
    $("view-" + v).addEventListener("click", () => { state.view = v; render(); });
  }
  let resizeTimer = null;
  new ResizeObserver(() => {
    const w = Math.max(240, Math.floor($("chart").clientWidth));
    if (!state.city || !$("chart").clientWidth || w === drawnWidth) return;
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(() => { drawChart(lastChart); if (state.view === "save") drawStarts(); }, 60);
  }).observe($("chart"));
  $("table-toggle").addEventListener("click", () => {
    const wrap = $("table-wrap");
    wrap.hidden = !wrap.hidden;
    $("table-toggle").textContent = wrap.hidden ? "Show table" : "Hide table";
    $("table-toggle").setAttribute("aria-expanded", String(!wrap.hidden));
  });
}

const VIEWS = ["ratio", "index", "tax", "save"];
// Fill a measure menu and its type menu with what this city has, keeping the current choice if it can.
// Census home values are left out: four points, five years apart, are too few to follow savings year by year.
function fillPair(kind, mSel, sSel, mKey, sKey) {
  const hs = DATA.housing.series[state.city] || {};
  // A series with a hole of more than five years cannot be filled in, so it is left out too.
  const has = (m, s) => { const rows = hs[`${m.id}|${s.id}`] || []; return rows.length > 0 && rows.every((r, i) => !i || r[0] - rows[i - 1][0] <= 5); };
  const ms = DATA.housing.measures.filter((m) => m.kind === kind && m.id !== "price_census_median" && m.subs.some((s) => has(m, s)));
  mSel.replaceChildren();
  sSel.replaceChildren();
  if (!ms.length) return;
  if (!ms.some((m) => m.id === state[mKey])) state[mKey] = ms[0].id;
  for (const m of ms) option(mSel, m.id, m.label);
  mSel.value = state[mKey];
  const m = measureById(state[mKey]);
  const subs = m.subs.filter((s) => has(m, s));
  if (!subs.some((s) => s.id === state[sKey])) state[sKey] = (subs.find((s) => s.id === m.default_sub) || subs[0]).id;
  for (const s of subs) option(sSel, s.id, s.label);
  sSel.value = state[sKey];
}

function selectCity(id) {
  state.city = id;
  render();
}

function syncControls() {
  const saveView = state.view === "save";
  $("age").value = ageNow();
  $("gender").value = state.gender;
  $("housing-group").hidden = saveView;
  $("save-rent").hidden = $("save-keep").hidden = $("save-buy").hidden = !saveView;
  if (saveView) {
    // Start from the housing already chosen, where it fits.
    const cur = measureById(state.housing);
    if (!state.rent && cur.kind === "rent") { state.rent = state.housing; state.rentSub = state.sub; }
    if (!state.buy && cur.kind === "price" && cur.id !== "price_census_median") { state.buy = state.housing; state.buySub = state.sub; }
    fillPair("rent", $("rent-measure"), $("rent-sub"), "rent", "rentSub");
    fillPair("price", $("buy-measure"), $("buy-sub"), "buy", "buySub");
    $("save-down").value = state.down;
    $("keep").value = state.keep;
    $("ret").value = state.ret;
  }
  const why = canTax() ? "" : "Not available for the 65+ group";
  if (state.view === "tax" && !canTax()) state.view = "ratio";
  const taxView = state.view === "tax";
  if (taxView) state.tax = true; // that view always counts income tax, so the tiles do too
  for (const k of DEDUCTIONS) {
    $(k).disabled = !canTax() || (k === "tax" && taxView);
    $(k).checked = canTax() && state[k];
    $(k + "-text").textContent = k === "tax" ? "Income tax" : deductionName(k);
  }
  $("deduct").classList.toggle("off", !canTax());
  $("deduct").title = why;
  $("deduct-lead").textContent = taxView ? "Include" : "Subtract";
  $("view-tax").disabled = !canTax();
  $("view-tax").title = why;
  const hs = DATA.housing.series[state.city] || {};
  const hasData = (mid) => Object.keys(hs).some((k) => k.startsWith(mid + "|"));
  for (const o of $("housing-measure").options) {
    const m0 = measureById(o.value);
    o.disabled = !hasData(o.value);
    o.textContent = m0.label + (o.disabled ? " (no data for this city)" : "");
  }
  if (!hasData(state.housing)) {
    state.housing = DATA.housing.measures.find((m0) => hasData(m0.id))?.id ?? state.housing;
    state.sub = measureById(state.housing).default_sub;
  }
  $("housing-measure").value = state.housing;
  const sub = $("housing-sub");
  sub.replaceChildren();
  const m = measureById(state.housing);
  for (const s of m.subs) {
    if (hs[`${m.id}|${s.id}`]?.length) option(sub, s.id, s.label);
  }
  if (![...sub.options].some((o) => o.value === state.sub)) state.sub = sub.options[0]?.value ?? m.default_sub;
  sub.value = state.sub;
  $("mortgage").hidden = m.kind !== "price" || saveView;
  $("mort").value = state.mort;
  $("down").value = state.down;
  $("term").value = state.term;
  $("down").disabled = $("term").disabled = !state.mort;
}

// ---------- render ----------
// Redrawing empties the charts for a moment, which lets the page jump to the top; put the scroll back after.
function render() {
  const panel = $("panel"), top = panel.scrollTop, x = window.scrollX, y = window.scrollY;
  draw();
  panel.scrollTop = top;
  if (window.scrollX !== x || window.scrollY !== y) window.scrollTo(x, y);
}
function draw() {
  highlightMarker();
  writeHash();
  if (!state.city) {
    $("empty").hidden = false;
    $("detail").hidden = true;
    return;
  }
  $("empty").hidden = true;
  $("detail").hidden = false;
  const city = cityById(state.city);
  $("panel").style.setProperty("--city", CITY_STYLE[city.id].color);
  $("city-name").textContent = city.name;
  $("city-badge").innerHTML = glyphSvg(city.id);
  syncControls();
  for (const v of VIEWS) $("view-" + v).setAttribute("aria-pressed", String(state.view === v));
  $("starts").hidden = $("trend-pick").hidden = true;
  if (state.view === "save") { renderSave(); return; }

  const inc = incomeSeries();
  const hou = housingSeries();
  const common = [...inc.keys()].filter((y) => hou.has(y)).sort((a, b) => a - b);
  const base = $("base");
  const tiles = $("tiles");
  const msg = $("message");
  tiles.replaceChildren();
  msg.hidden = true;

  if (!common.length) {
    base.disabled = true;
    $("base-label").textContent = "–";
    msg.textContent = "No years in common. Try another measure.";
    msg.hidden = false;
    lastChart = null;
    drawChart(null);
    $("table-wrap").replaceChildren();
    return;
  }
  base.disabled = false;
  // Start, by default, at the first year that is not an estimate.
  if (state.base == null || !common.includes(state.base)) state.base = nearest(common, state.base ?? (common.find((y) => !hou.get(y).est) ?? common[0]));
  base.min = 0;
  base.max = common.length - 1;
  base.dataset.years = common.join(",");
  base.value = common.indexOf(state.base);
  $("base-label").textContent = state.base;
  writeHash();

  const b = state.base;
  const incBase = inc.get(b).v;
  const houBase = hou.get(b).v;
  const toIdx = (m, bv) => [...m.entries()].filter(([y]) => y >= b).sort((x, y) => x[0] - y[0])
    .map(([y, o]) => ({ year: y, value: o.v, q: o.q, idx: (o.v / bv) * 100, proj: o.proj, est: o.est, m: o }));
  const incPts = toIdx(inc, incBase);
  const houPts = toIdx(hou, houBase);
  const ratioPts = common.filter((y) => y >= b).map((y) => ({
    year: y, y: ratioOf(hou.get(y).v, inc.get(y).v), inc: inc.get(y), hou: hou.get(y), proj: hou.get(y).proj, est: hou.get(y).est,
  }));

  // Tiles compare the base year with the latest year both series share.
  const last = common[common.length - 1];
  const m = measureById(state.housing);
  const incLast = inc.get(last).v, houLast = hou.get(last).v;
  if (last === b) {
    msg.textContent = `${b} is the latest year with both series. Pick an earlier year.`;
    msg.hidden = false;
  } else {
    tiles.append(
      tile(incomeShort(), "var(--series-1)", fmtPct((incLast / incBase - 1) * 100), `${fmtMoney(incBase)} → ${fmtMoney(incLast)}`),
      tile(shortHousing(), "var(--series-2)", fmtPct((houLast / houBase - 1) * 100), `${fmtMoney(houBase)} → ${fmtMoney(houLast)}`),
      tile(m.kind === "rent" ? "Yearly rent ÷ income" : payOn() ? "Yearly payments ÷ income"
        : (mortOn() ? "Total cost" : "Price") + " ÷ yearly income", "var(--city)",
        `${fmtRatio(ratioOf(houBase, incBase))} → ${fmtRatio(ratioOf(houLast, incLast))}`, `${b} → ${last}`),
    );
  }

  $("view-ratio").textContent = ratioShort();
  const firstProj = mortOn() ? common.find((y) => y >= b && hou.get(y).proj) : undefined;
  const notes = [];
  if (hou.get(b).est) notes.push(estNote(common.find((y) => y > b && !hou.get(y).est)));
  if (firstProj !== undefined) notes.push(`Dashed from ${firstProj}: those mortgages run past ${DATA.mortgage.last_year}, and renewals past ${DATA.mortgage.last_year} use ${DATA.mortgage.last_year} rates.`);
  $("chart-note").hidden = !notes.length || state.view === "tax";
  $("chart-note").textContent = notes.join(" ");
  $("view-index").textContent = `Growth since ${b}`;
  // Income tax (plus CPP and EI if ticked) as a share of the median, for every year the tax tables cover
  // from the starting year on.
  const gross = seriesFor(DATA.income.series), ded = canTax() ? deductionSeries() : new Map();
  const parts = taxParts();
  const taxPts = [...ded.keys()].filter((y) => y >= b && gross.has(y)).sort((x, y) => x - y).map((y) => ({
    year: y, y: parts.reduce((s, k) => s + ded.get(y)[k], 0) / gross.get(y).v * 100, gross: gross.get(y), d: ded.get(y),
  }));
  lastChart = { incPts, houPts, ratioPts, taxPts, base: b, freqCensus: m.freq === "census" };
  drawChart(lastChart);
  drawTable(incPts, houPts, ratioPts, taxPts);
}

const estNote = (firstActual) => `Dashed before ${firstActual ?? "the latest year"}: estimates, from price indexes.`;

// ---------- time to save ----------
const fmtShort = (v) => (Math.abs(v) >= 1e6 ? "$" + +(v / 1e6).toFixed(2) + "M" : "$" + Math.round(v / 1000) + "k");
// Years missing between two known ones (five at most) are filled on a straight line and marked as estimates.
function filled(m) {
  const ys = [...m.keys()].sort((a, b) => a - b), out = new Map();
  ys.forEach((y, i) => {
    out.set(y, m.get(y));
    const n = ys[i + 1];
    if (n === undefined || n - y < 2 || n - y > 5) return;
    for (let k = y + 1; k < n; k++) out.set(k, { v: m.get(y).v + (m.get(n).v - m.get(y).v) * (k - y) / (n - y), q: "", est: true });
  });
  return out;
}
// Someone renting in the city saves income left after rent, from the starting year s on. Savings held at the
// start of a year earn the annual return entered. Each year the total saved is set against the down payment on
// a home at that year's price. Past the last year of a series its trend stands in (`trend` marks those years).
// The run stops the year the savings get there (`hit`), after a century, or at a hole in the data (`gap`).
function savePath(s, inc, rent, price) {
  const I = trend(inc), R = trend(rent), P = trend(price), M = DATA.mortgage;
  const at = (T, m, y) => m.get(y) || (y > T.last ? { v: T.at(y), q: "", est: true } : null);
  const out = { pts: [], hit: null, gap: false, end: Math.min(I.last, R.last) };
  let saved = 0;
  for (let y = s; y < s + 100; y++) {
    const i = at(I, inc, y), r = at(R, rent, y), p = at(P, price, y);
    if (!i || !r) { out.gap = true; break; }
    const left = i.v - r.v * 12;
    const flow = left > 0 ? left * state.keep / 100 : left;
    const gain = saved * state.ret / 100;
    saved = Math.max(0, saved + gain + flow); // a year in the red eats savings but leaves no debt
    const ry = Math.min(y, M.last_year);
    const share = p ? Math.max(state.down / 100, M.rules[ry] ? minDown(ry, p.v) : 0) : null;
    const pt = { year: y, inc: i, rent: r, flow, gain, saved, price: p, share, need: p ? p.v * share : null,
                 trend: y > Math.min(I.last, R.last, P.last) };
    out.pts.push(pt);
    if (p && saved >= pt.need) { out.hit = pt; break; }
  }
  return out;
}
// The years the trends are taken from: the window entered, kept inside the years that income, rent and the
// home price all have. Returns those limits.
let trendWin = [2010, 2020];
const winRange = () => trendWin.join("–");
function setTrendWin(...maps) {
  const lo = Math.max(...maps.map((m) => Math.min(...m.keys()))), hi = Math.min(...maps.map((m) => Math.max(...m.keys())));
  const a = Math.min(Math.max(state.win0, lo), Math.max(lo, hi - 1));
  trendWin = [a, Math.min(Math.max(state.win1, a + 1), Math.max(a + 1, hi))];
  return [lo, hi];
}
// A series carried past its last year on a straight line: the least-squares slope of its years in the chosen
// window (its last ten if it has fewer than two of those), continued from the last actual value.
// Every starting year gets the same future this way.
function trend(m) {
  const ys = [...m.keys()].sort((a, b) => a - b), last = ys[ys.length - 1];
  let fit = ys.filter((y) => y >= trendWin[0] && y <= trendWin[1]);
  if (fit.length < 2) fit = ys.filter((y) => y > last - 10);
  const mx = fit.reduce((s, y) => s + y, 0) / fit.length, my = fit.reduce((s, y) => s + m.get(y).v, 0) / fit.length;
  const den = fit.reduce((s, y) => s + (y - mx) ** 2, 0);
  const slope = den ? fit.reduce((s, y) => s + (y - mx) * (m.get(y).v - my), 0) / den : 0;
  return { last, at: (y) => (m.has(y) ? m.get(y).v : y > last ? Math.max(0, m.get(last).v + slope * (y - last)) : null) };
}
function renderSave() {
  const hs = DATA.housing.series[state.city] || {};
  const inc = filled(incomeSeries());
  const rent = filled(toMap(hs[`${state.rent}|${state.rentSub}`]));
  const price = filled(toMap(hs[`${state.buy}|${state.buySub}`]));
  // Starting years: those with income and rent, up to the last year with a home price.
  const lastPrice = Math.max(...price.keys());
  const years = [...inc.keys()].filter((y) => rent.has(y) && y <= lastPrice).sort((a, b) => a - b);
  const base = $("base"), tiles = $("tiles"), msg = $("message");
  tiles.replaceChildren();
  msg.hidden = true;
  $("view-ratio").textContent = ratioShort();
  $("chart-note").hidden = false;
  const saveNote = (state.keep === 100 ? "Every dollar left after rent is saved."
    : `${state.keep}% of income left after rent is saved.`) + (state.ret ? ` Savings earn ${state.ret}% a year.` : " No interest is earned.");
  $("chart-note").textContent = saveNote;
  if (!years.length || !price.size) {
    base.disabled = true;
    $("base-label").textContent = "–";
    $("view-index").textContent = "Growth";
    msg.textContent = "No years in common. Try another measure.";
    msg.hidden = false;
    lastChart = null;
    drawChart(null);
    $("table-wrap").replaceChildren();
    return;
  }
  base.disabled = false;
  const isEst = (y) => !!(rent.get(y).est || price.get(y)?.est);
  if (state.base == null || !years.includes(state.base)) state.base = nearest(years, state.base ?? (years.find((y) => !isEst(y)) ?? years[0]));
  base.min = 0;
  base.max = years.length - 1;
  base.dataset.years = years.join(",");
  base.value = years.indexOf(state.base);
  const b = state.base;
  $("base-label").textContent = b;
  $("view-index").textContent = `Growth since ${b}`;
  writeHash();
  if (isEst(b)) $("chart-note").textContent = saveNote + " " + estNote(years.find((y) => y > b && !isEst(y)));

  const [lo, hi] = setTrendWin(inc, rent, price);
  const path = savePath(b, inc, rent, price), all = path.pts;
  const lastP = all.findLast((p) => !p.trend && p.need != null); // last year with actual figures and a home price
  const hit = lastP ? path.hit : null, real = hit && !hit.trend;
  // The chart runs to the year the savings get there, on trends past the data if it has to (drawn dashed).
  // If a century is not enough it stops at the last year with a home price.
  const stop = hit ? hit.year : lastP ? lastP.year : path.end;
  const pts = all.filter((p) => p.year <= stop);
  const now = real ? hit : lastP || pts[pts.length - 1]; // the tiles stay on actual figures
  const yrs = (n) => n + (n === 1 ? " year" : " years");
  if (hit && !real) $("chart-note").textContent += ` Dashed: estimates, with income, rent and the home price continued on their ${winRange()} trend.`;
  // The window can be changed only where the answer rests on it.
  $("trend-pick").hidden = !lastP || !!real;
  $("win0").value = trendWin[0];
  $("win1").value = trendWin[1];
  $("win0").min = lo;
  $("win0").max = trendWin[1] - 1;
  $("win1").min = trendWin[0] + 1;
  $("win1").max = Math.max(hi, trendWin[1]);
  $("trend-legend").textContent = `Estimate, on the ${winRange()} trend`;
  tiles.append(
    !lastP ? tile("Time to save", "var(--city)", "–", `no price from ${b} on`)
      : real ? tile("Time to save", "var(--city)", yrs(hit.year - b + 1), `${b} → ${hit.year}`)
      : hit ? tile("Time to save", "var(--city)", "About " + yrs(hit.year - b + 1), `estimate · ${b} → ${hit.year}`)
      : tile("Time to save", "var(--city)", path.gap ? "Not yet" : "Over 99 years", `estimate · not there by ${lastP.year}`),
    tile(`Saved by ${now.year}`, "var(--city)", fmtMoney(now.saved), (state.keep === 100 ? "" : state.keep + "% of ") + "income less rent"),
    lastP ? tile(`Down payment, ${now.year}`, "var(--series-2)", fmtMoney(now.need),
        `${Math.round(now.share * 100)}% of ${fmtMoney(now.price.v)}`)
      : tile("Down payment", "var(--series-2)", "–", ""),
  );
  lastChart = { save: pts, hit, base: b, freqCensus: false };
  drawChart(lastChart);
  // The same run from every starting year: how long it took, or an estimate of how long it will take.
  lastStarts = years.map((s) => {
    const run = savePath(s, inc, rent, price), h = run.hit;
    const end = run.pts.findLast((p) => !p.trend && p.need != null);
    if (!end || (run.gap && !h)) return null;
    return { start: s, hit: !!h && !h.trend, n: h ? h.year - s + 1 : Infinity, year: h ? h.year : null, end };
  }).filter(Boolean);
  $("starts").hidden = !lastStarts.length;
  drawStarts();

  const t = document.createElement("table");
  const head = t.createTHead().insertRow();
  for (const h of ["Year", incomeShort(), "Rent for the year", "Saved that year", ...(state.ret ? ["Return that year"] : []), "Saved so far", "Home price", "Down payment"]) {
    const th = document.createElement("th");
    th.textContent = h;
    head.appendChild(th);
  }
  const body = t.createTBody();
  for (const p of pts) {
    const r = body.insertRow();
    for (const v of [p.trend ? p.year + " (estimate)" : p.year, fmtMoney(p.inc.v), fmtMoney(p.rent.v * 12), fmtMoney(p.flow), ...(state.ret ? [fmtMoney(p.gain)] : []), fmtMoney(p.saved),
                     p.price ? fmtMoney(p.price.v) : "–", p.need != null ? fmtMoney(p.need) : "–"]) {
      r.insertCell().textContent = String(v);
    }
  }
  const t2 = document.createElement("table");
  const head2 = t2.createTHead().insertRow();
  for (const h of ["Starting year", "Years to save", "Reached in"]) {
    const th = document.createElement("th");
    th.textContent = h;
    head2.appendChild(th);
  }
  const body2 = t2.createTBody();
  for (const s of lastStarts) {
    const r = body2.insertRow();
    for (const v of [s.start, s.hit ? s.n : s.year ? `about ${s.n} (estimate)` : "over 99 (estimate)", s.year ?? "–"]) r.insertCell().textContent = String(v);
  }
  $("table-wrap").replaceChildren(t, t2);
}

// Years to save by starting year. A solid bar got there; an open bar is an estimate on current trends.
// A bar more than four times the shortest is cut with a break mark and labelled, so the rest stay readable.
let lastStarts = [];
function drawStarts() {
  const host = $("chart2"), tip = $("tooltip2"), d = lastStarts;
  host.replaceChildren();
  tip.hidden = true;
  if (!d.length || !host.clientWidth) return;
  // Bars over four times the shortest are cut short. If no starting year ever gets there, all of them are.
  const fin = d.map((s) => s.n).filter(Number.isFinite);
  const cap = fin.length ? 4 * Math.min(...fin) : 0, cut = (s) => s.n > cap;
  const W = Math.max(240, Math.floor(host.clientWidth)), H = 170, M = { t: d.some(cut) ? 42 : 8, r: 10, b: 24, l: 30 };
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, width: W, height: H, "aria-hidden": "true" });
  host.appendChild(svg);
  const first = d[0].start, count = d[d.length - 1].start - first + 1;
  const bw = (W - M.l - M.r) / count, w = Math.max(2, Math.min(24, bw - 2));
  const top = Math.max(1, ...d.filter((s) => !cut(s)).map((s) => s.n));
  const step = [1, 2, 5, 10, 20].find((s) => top / s <= 4) || 50, yMax = Math.ceil(top / step) * step;
  const cx = (yr) => M.l + (yr - first + 0.5) * bw;
  const Y = (v) => H - M.b - (v / yMax) * (H - M.t - M.b);
  const grid = el("g", { class: "grid" });
  for (let t = 0; t <= (fin.length ? yMax : 0); t += step) {
    grid.appendChild(el("line", { x1: M.l, x2: W - M.r, y1: Y(t), y2: Y(t), class: t ? "" : "base" }));
    svg.appendChild(el("text", { x: M.l - 6, y: Y(t) + 4, "text-anchor": "end", class: "tick" }, String(t)));
  }
  svg.appendChild(grid);
  const stepX = [1, 2, 5, 10, 20].find((s) => s * bw >= 44) || 50;
  for (let yr = Math.ceil(first / stepX) * stepX; yr < first + count; yr += stepX) {
    svg.appendChild(el("text", { x: cx(yr), y: H - 6, "text-anchor": "middle", class: "tick" }, String(yr)));
  }
  for (const s of d) {
    const x = cx(s.start) - w / 2, y = cut(s) ? M.t - 16 : Y(s.n), r = Math.min(4, w / 2, (Y(0) - y) / 2);
    if (s.start === state.base) svg.appendChild(el("rect", { x: cx(s.start) - bw / 2, y: 2, width: bw, height: H - 2 - M.b, class: "sel" }));
    // Rounded at the top, square on the baseline.
    svg.appendChild(el("path", { class: s.hit ? "bar" : "bar open",
      d: `M${x},${Y(0)}V${y + r}Q${x},${y} ${x + r},${y}H${x + w - r}Q${x + w},${y} ${x + w},${y + r}V${Y(0)}Z` }));
    if (cut(s)) {
      // Not to scale: a slanted gap just above the top gridline, and the number over the bar.
      const g = M.t - 4;
      svg.appendChild(el("path", { class: "gap", d: `M${x - 2},${g + 3}L${x + w + 2},${g - 1}V${g - 5}L${x - 2},${g - 1}Z` }));
    }
    const col = el("rect", { x: cx(s.start) - bw / 2, y: 2, width: bw, height: H - 2 - M.b, class: "col" });
    col.addEventListener("click", () => { state.base = s.start; render(); });
    col.addEventListener("pointerenter", (ev) => {
      if (ev.pointerType !== "mouse") return; // a tap picks the year; the tiles above then give the detail
      tip.replaceChildren();
      const head = document.createElement("div");
      head.className = "yr";
      head.textContent = `Starting in ${s.start}`;
      tip.append(head, s.hit
        ? tipRow("var(--city)", s.n + (s.n === 1 ? " year" : " years"), `· reached in ${s.year}`)
        : tipRow("var(--city)", s.year ? `About ${s.n} years` : "Over 99 years", s.year ? `· estimate, reached in ${s.year}` : "· estimate"));
      if (!s.hit) tip.append(tipRow("transparent", `${fmtShort(s.end.saved)} of ${fmtShort(s.end.need)}`, `saved by ${s.end.year}`));
      tip.hidden = false;
      let left = host.offsetLeft + cx(s.start) + 10;
      if (left + tip.offsetWidth > host.offsetLeft + host.clientWidth) left = Math.max(host.offsetLeft, host.offsetLeft + cx(s.start) - tip.offsetWidth - 10);
      tip.style.left = left + "px";
      tip.style.top = (host.offsetTop + 4) + "px";
    });
    col.addEventListener("pointerleave", () => { tip.hidden = true; });
    svg.appendChild(col);
  }
  // Number the cut bars: once across a run of equal neighbours if it fits, else upright over each bar.
  const cuts = d.filter(cut), label = (s) => (s.year ? String(s.n) : "99+"), ly = M.t - 20;
  for (let i = 0, j; i < cuts.length; i = j + 1) {
    for (j = i; j + 1 < cuts.length && cuts[j + 1].start === cuts[j].start + 1 && label(cuts[j + 1]) === label(cuts[i]);) j++;
    const text = label(cuts[i]);
    if ((j - i + 1) * bw >= text.length * 6.5 + 2) {
      svg.appendChild(el("text", { x: (cx(cuts[i].start) + cx(cuts[j].start)) / 2, y: ly, "text-anchor": "middle", class: "tick small" }, text));
    } else if (bw >= 10) {
      for (const s of cuts.slice(i, j + 1)) {
        const x = cx(s.start);
        svg.appendChild(el("text", { x, y: ly, dy: "0.35em", transform: `rotate(-90 ${x} ${ly})`, class: "tick small" }, text));
      }
    }
  }
  const got = d.filter((s) => s.hit).length;
  host.setAttribute("aria-label", `Years to save the down payment, by starting year, in ${cityById(state.city).name}. ` +
    `${got} of ${d.length} starting years from ${first} reached it; the rest are estimates. A table is available below.`);
}

// Housing cost relative to income: a year of rent or mortgage payments as a % of yearly income,
// or the price as a multiple of yearly income.
function ratioOf(housing, income) {
  return monthly() ? (housing * 12) / income * 100 : housing / income;
}
function ratioShort() {
  return (measureById(state.housing).kind === "rent" ? "Rent" : payOn() ? "Payment" : mortOn() ? "Cost" : "Price") + " ÷ income";
}
const fmtTaxPct = (v) => v.toFixed(1) + "%";
// What the "Income tax as % of income" view counts: income tax always, CPP and EI if ticked.
function taxParts() { return DEDUCTIONS.filter((k) => k === "tax" || state[k]); }
function taxPartsLabel() { return taxParts().map((k) => (k === "tax" ? "Income tax" : deductionName(k))).join(" + "); }
function fmtRatio(v) {
  return monthly() ? Math.round(v) + "%" : v.toFixed(1) + "×";
}

function shortHousing() {
  const m = measureById(state.housing);
  return m.kind === "rent" ? "Rent" : payOn() ? "Monthly payment" : mortOn() ? "Total cost" : m.freq === "census" ? "Home value" : "New-home price";
}
function tile(label, color, value, sub) {
  const t = document.createElement("div");
  t.className = "tile";
  const k = document.createElement("div");
  k.className = "k";
  if (color) { const i = document.createElement("i"); i.style.background = color; k.appendChild(i); }
  k.appendChild(document.createTextNode(label));
  const v = document.createElement("div");
  v.className = "v";
  v.textContent = value;
  const s = document.createElement("div");
  s.className = "s";
  s.textContent = sub;
  t.append(k, v, s);
  return t;
}
function nearest(arr, y) { return arr.reduce((best, v) => (Math.abs(v - y) < Math.abs(best - y) ? v : best), arr[0]); }

// ---------- chart ----------
function niceTicks(lo, hi, count = 5) {
  const span = hi - lo || 1;
  const step0 = span / count;
  const mag = Math.pow(10, Math.floor(Math.log10(step0)));
  const step = [1, 2, 2.5, 5, 10].map((f) => f * mag).find((s) => span / s <= count) || 10 * mag;
  const start = Math.floor(lo / step) * step;
  const ticks = [];
  // Always end on a tick at or above the highest value, so no line leaves the plot.
  for (let v = start; ; v += step) {
    ticks.push(Math.round(v * 100) / 100);
    if (v >= hi) break;
  }
  return ticks;
}

let chartCtx = null;
let lastChart = null;
let drawnWidth = 0;

function drawChart(d) {
  const host = $("chart");
  host.replaceChildren();
  hideTip();
  // Draw at the element's real width so text stays at its true size. CSS caps the SVG at the container's width.
  const W = Math.max(240, Math.floor(host.clientWidth) || 520);
  // Shorter on short screens, so the chart fits without scrolling where it can.
  const H = Math.round(Math.max(220, Math.min(400, W * 0.56, window.innerHeight - 490)));
  // The end label is a bare number when there is one line, a name and a number when there are two.
  const saveView = state.view === "save";
  const tight = saveView && W < 400; // phones: name the lines, leave the dollar figures to the tiles
  const M = { t: 14, r: saveView && !tight ? 132 : state.view === "index" ? 112 : 78, b: 30, l: saveView ? 54 : 48 };
  $("chart-title").textContent = "";
  drawnWidth = W;
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, width: W, height: H, "aria-hidden": "true" });
  host.appendChild(svg);
  if (!d) {
    svg.appendChild(el("text", { x: W / 2, y: H / 2, "text-anchor": "middle", class: "message" }, "No overlapping years"));
    host.setAttribute("aria-label", "No data to chart");
    chartCtx = null;
    return;
  }
  const rent = measureById(state.housing).kind === "rent";
  const taxView = state.view === "tax";
  const ratio = state.view === "ratio" || taxView; // one line from zero
  const zero = ratio || saveView;
  const series = saveView
    ? [
        { name: "Saved so far", short: "Saved", pts: d.save.map((p) => ({ ...p, y: p.saved, est: p.inc.est || p.rent.est })), color: "var(--city)" },
        { name: "Down payment needed", short: "Needed", pts: d.save.filter((p) => p.need != null).map((p) => ({ ...p, y: p.need, est: p.price.est })), color: "var(--series-2)" },
        { name: incomeName(), short: "Income", pts: d.save.map((p) => ({ ...p, y: p.inc.v, est: p.inc.est })), color: "var(--series-1)" },
      ]
    : taxView
    ? [{ name: `${taxPartsLabel()} as a share of median employment income`, short: "", pts: d.taxPts, color: "var(--city)" }]
    : ratio
    ? [{ name: rent ? "Yearly rent as a share of yearly income"
           : payOn() ? "A year of mortgage payments as a share of yearly income"
           : (mortOn() ? "Total cost with mortgage" : "Home price") + " as a multiple of yearly income",
         short: "", pts: d.ratioPts, color: "var(--city)" }]
    : [
        { name: incomeName(), short: !deductOn().length ? "Income" : deductOn().join() === "tax" ? "After tax" : "Net", pts: d.incPts.map((p) => ({ ...p, y: p.idx })), color: "var(--series-1)" },
        { name: housingName(), short: rent ? "Rent" : payOn() ? "Payment" : mortOn() ? "Cost" : "Price", pts: d.houPts.map((p) => ({ ...p, y: p.idx })), color: "var(--series-2)" },
      ];
  const fmtY = saveView ? (tight ? () => "" : fmtShort) : taxView ? fmtTaxPct : ratio ? fmtRatio : fmtIdx;
  if (taxView && !d.taxPts.length) {
    svg.appendChild(el("text", { x: W / 2, y: H / 2, "text-anchor": "middle", class: "message" }, "No tax data for these years"));
    host.setAttribute("aria-label", "No data to chart");
    chartCtx = null;
    return;
  }

  const years = [...new Set(series.flatMap((s) => s.pts.map((p) => p.year)))].sort((a, b) => a - b);
  const x0 = d.base, x1 = Math.max(years[years.length - 1], d.base + 1);
  const vals = series.flatMap((s) => s.pts.map((p) => p.y));
  const ticksY = zero ? niceTicks(0, Math.max(...vals)) : niceTicks(Math.min(100, ...vals), Math.max(100, ...vals));
  const y0 = ticksY[0], y1 = ticksY[ticksY.length - 1];
  const X = (y) => M.l + ((y - x0) / (x1 - x0)) * (W - M.l - M.r);
  const Y = (v) => H - M.b - ((v - y0) / (y1 - y0)) * (H - M.t - M.b);
  const baseLine = zero ? 0 : 100;

  const grid = el("g", { class: "grid" });
  for (const t of ticksY) {
    grid.appendChild(el("line", { x1: M.l, x2: W - M.r, y1: Y(t), y2: Y(t), class: t === baseLine ? "base" : "" }));
    svg.appendChild(el("text", { x: M.l - 6, y: Y(t) + 4, "text-anchor": "end", class: "tick" },
      saveView ? fmtShort(t) : taxView ? t + "%" : ratio ? (monthly() ? t + "%" : t + "×") : String(t)));
  }
  svg.insertBefore(grid, svg.firstChild);
  const span = x1 - x0;
  // Year labels: a round step, wide enough apart that they never touch on a narrow chart.
  const stepX = Math.max(span <= 6 ? 1 : span <= 12 ? 2 : span <= 30 ? 5 : 10,
    [1, 2, 5, 10, 20].find((s) => (s / span) * (W - M.l - M.r) >= 44) || 50);
  for (let yr = Math.ceil(x0 / stepX) * stepX; yr <= x1; yr += stepX) {
    if (yr !== x0 && X(yr) - X(x0) < 38) continue; // too close to the starting-year label
    svg.appendChild(el("text", { x: X(yr), y: H - 8, "text-anchor": "middle", class: "tick" }, String(yr)));
  }
  if (Math.ceil(x0 / stepX) * stepX !== x0) {
    svg.appendChild(el("text", { x: X(x0), y: H - 8, "text-anchor": "middle", class: "tick" }, String(x0)));
  }
  $("chart-title").textContent = saveView ? `Savings since ${d.base} and the down payment on a home`
    : ratio ? series[0].name : `Index, ${d.base} = 100`;

  const ends = [];
  for (const s of series) {
    if (!s.pts.length) continue;
    const path = s.pts.map((p, i) => `${i ? "L" : "M"}${X(p.year).toFixed(1)},${Y(p.y).toFixed(1)}`).join("");
    if (ratio) {
      // Soft fill under the single ratio line, down to zero.
      const f = s.pts[0], l = s.pts[s.pts.length - 1];
      svg.appendChild(el("path", { d: `${path}L${X(l.year).toFixed(1)},${Y(0)}L${X(f.year).toFixed(1)},${Y(0)}Z`, class: "area", fill: s.color }));
    }
    // Dashed into and out of any point that is an estimate or rests on an assumed rate; solid elsewhere.
    const seg = (pts) => pts.map((p, i) => `${i ? "L" : "M"}${X(p.year).toFixed(1)},${Y(p.y).toFixed(1)}`).join("");
    const soft = (k) => !!(s.pts[k].proj || s.pts[k].est || s.pts[k + 1].proj || s.pts[k + 1].est);
    for (let k = 0, from = 0; k < s.pts.length - 1; k++) {
      if (k < s.pts.length - 2 && soft(k + 1) === soft(k)) continue;
      svg.appendChild(el("path", { d: seg(s.pts.slice(from, k + 2)), class: soft(k) ? "line projected" : "line", stroke: s.color }));
      from = k + 1;
    }
    if (d.freqCensus || s.pts.length <= 12) {
      for (const p of s.pts.slice(0, -1)) svg.appendChild(el("circle", { cx: X(p.year), cy: Y(p.y), r: 5, fill: s.color, class: "dot" }));
    }
    const lp = s.pts[s.pts.length - 1];
    svg.appendChild(el("circle", { cx: X(lp.year), cy: Y(lp.y), r: 7, fill: s.color, class: "end-dot" }));
    ends.push({ x: X(lp.year), y: Y(lp.y), text: `${s.short} ${fmtY(lp.y)}`.trim() });
  }
  if (saveView && d.hit) {
    // Ring the year the savings first cover the down payment.
    svg.appendChild(el("circle", { cx: X(d.hit.year), cy: Y(d.hit.need), r: 10, class: "hit", stroke: "var(--city)" }));
  }
  // End labels sit in white pills, like the city labels on the map. Keep them apart and inside the plot.
  for (const e of ends) e.ly = Math.min(Math.max(e.y, M.t + 4), H - M.b - 4);
  ends.sort((a, b) => a.ly - b.ly);
  for (let i = 1; i < ends.length; i++) if (ends[i].ly - ends[i - 1].ly < 26) ends[i].ly = ends[i - 1].ly + 26;
  const lx = Math.max(...ends.map((e) => e.x)); // all pills start right of the last point
  for (const e of ends) {
    e.x = lx; e.y = e.ly;
    const text = el("text", { x: e.x + 22, y: e.y + 4.5, class: "end-label" }, e.text);
    svg.appendChild(text);
    const w = text.getComputedTextLength();
    svg.insertBefore(el("rect", { x: e.x + 13, y: e.y - 11, width: w + 18, height: 22, rx: 11, class: "pill" }), text);
  }

  const cross = el("line", { class: "crosshair", y1: M.t, y2: H - M.b, visibility: "hidden" });
  svg.appendChild(cross);
  const overlay = el("rect", { x: M.l, y: 0, width: W - M.l - M.r + 12, height: H, fill: "transparent" });
  svg.appendChild(overlay);

  const last = (s) => s.pts[s.pts.length - 1];
  host.setAttribute("aria-label",
    (saveView ? `Savings after rent since ${d.base}, the down payment needed and yearly income in ${cityById(state.city).name}. ` :
     ratio ? `${series[0].name} in ${cityById(state.city).name}. ` :
      `${series[0].name} and ${series[1].name} in ${cityById(state.city).name}, indexed to ${d.base} = 100. `) +
    series.filter((s) => s.pts.length).map((s) => `${s.short || s.name}: ${(saveView ? fmtShort : fmtY)(last(s).y)} in ${last(s).year}`).join("; ") +
    ". Use left and right arrow keys to read values; a table is available below.");

  chartCtx = { svg, X, years, series, cross, ratio, taxView, saveView, fmtY, idx: null };
  const point = (ev) => {
    const pt = svg.createSVGPoint();
    pt.x = ev.clientX; pt.y = ev.clientY;
    const loc = pt.matrixTransform(svg.getScreenCTM().inverse());
    let best = 0;
    years.forEach((yr, i) => { if (Math.abs(X(yr) - loc.x) < Math.abs(X(years[best]) - loc.x)) best = i; });
    showTip(best);
  };
  overlay.addEventListener("pointerdown", point); // a tap shows the year under the finger
  overlay.addEventListener("pointermove", point);
  // A mouse leaving hides the readout. After a touch it stays until a tap outside the chart.
  overlay.addEventListener("pointerleave", (ev) => { if (ev.pointerType === "mouse") hideTip(); });
}

function tipRow(color, value, label) {
  const row = document.createElement("div");
  row.className = color === "transparent" ? "row sub" : "row";
  const key = document.createElement("i");
  key.style.background = color;
  const val = document.createElement("strong");
  val.textContent = value;
  const lab = document.createElement("span");
  lab.textContent = label;
  row.append(key, val, lab);
  return row;
}

function showTip(i) {
  const c = chartCtx;
  if (!c) return;
  c.idx = i;
  const yr = c.years[i];
  c.cross.setAttribute("x1", c.X(yr));
  c.cross.setAttribute("x2", c.X(yr));
  c.cross.setAttribute("visibility", "visible");
  const tip = $("tooltip");
  tip.replaceChildren();
  const head = document.createElement("div");
  head.className = "yr";
  head.textContent = String(yr);
  tip.appendChild(head);
  const note = (o) => (o.q ? " · grade " + o.q : "") + (o.est ? " · estimate" : "");
  if (c.saveView) {
    const p = c.series[0].pts.find((q) => q.year === yr), none = "transparent";
    tip.appendChild(tipRow("var(--city)", fmtMoney(p.saved), "saved so far" + (p.trend ? " · estimate" : "")));
    tip.appendChild(p.need == null ? tipRow("var(--series-2)", "–", "no home price")
      : tipRow("var(--series-2)", fmtMoney(p.need), `needed · ${Math.round(p.share * 100)}% of ${fmtMoney(p.price.v)}${note(p.price)}`));
    tip.appendChild(tipRow("var(--series-1)", fmtMoney(p.inc.v), incomeShort() + note(p.inc)));
    tip.appendChild(tipRow(none, fmtMoney(p.rent.v * 12), "rent for the year" + (p.rent.est ? " · estimate" : "")));
    tip.appendChild(tipRow(none, fmtMoney(p.flow), "saved that year"));
    if (state.ret) tip.appendChild(tipRow(none, fmtMoney(p.gain), `return that year, at ${state.ret}%`));
  } else if (c.taxView) {
    const p = c.series[0].pts.find((q) => q.year === yr);
    tip.appendChild(tipRow("var(--city)", fmtTaxPct(p.y), "of median income"));
    tip.appendChild(tipRow("var(--series-1)", fmtMoney(p.gross.v), "Median income" + note(p.gross)));
    for (const k of taxParts()) {
      tip.appendChild(tipRow("var(--text-secondary)", fmtMoney(p.d[k]), k === "tax" ? "Income tax" : deductionName(k)));
    }
  } else if (c.ratio) {
    const p = c.series[0].pts.find((q) => q.year === yr);
    tip.appendChild(tipRow("var(--city)", fmtRatio(p.y), payOn() ? "of income on payments" : monthly() ? "of income on rent" : "yearly income"));
    tip.appendChild(tipRow("var(--series-2)", fmtMoney(p.hou.v), shortHousing() + note(p.hou)));
    mortgageRows(tip, p.hou);
    tip.appendChild(tipRow("var(--series-1)", fmtMoney(p.inc.v), incomeShort() + note(p.inc)));
  } else {
    for (const s of c.series) {
      const p = s.pts.find((q) => q.year === yr);
      tip.appendChild(tipRow(s.color, p ? fmtMoney(p.value) : "–",
        p ? `${s.short} · index ${fmtIdx(p.idx)}${note(p)}` : `${s.short} · no data`));
      if (p?.m) mortgageRows(tip, p.m);
    }
  }
  tip.hidden = false;
  const host = $("chart");
  tip.classList.remove("wide");
  tip.style.right = "";
  tip.style.left = "0px"; // measure at full width
  const x = host.offsetLeft + c.X(yr), lo = host.offsetLeft, hi = lo + host.clientWidth - tip.offsetWidth;
  let left = x + 12, top = host.offsetTop + 8;
  if (left > hi) left = x - tip.offsetWidth - 12;
  if (left < lo || matchMedia("(max-width: 520px)").matches) {
    // Phones, or no room beside the crosshair: a full-width strip that ends where the plot begins,
    // over the controls above it, so neither the lines nor a finger on the chart hide it.
    tip.classList.add("wide");
    tip.style.left = tip.style.right = lo + "px"; // set before measuring the height
    left = lo;
    top = host.offsetTop + 8 - tip.offsetHeight;
  }
  tip.style.left = left + "px";
  tip.style.top = top + "px";
}
// What the total cost is made of, for the tooltip.
function mortgageRows(tip, o) {
  if (o.price === undefined) return;
  const none = "transparent";
  tip.appendChild(tipRow(none, fmtMoney(o.price), "price"));
  if (payOn()) tip.appendChild(tipRow(none, o.rate.toFixed(2) + "%", "rate that year"));
  else tip.appendChild(tipRow(none, fmtMoney(o.interest), `interest · ${o.rate.toFixed(2)}% at purchase`));
  if (o.premium) tip.appendChild(tipRow(none, fmtMoney(o.premium), "mortgage insurance"));
  tip.appendChild(tipRow(none, Math.round(o.down * 100) + "%", o.minDown ? "down · the minimum that year" : "down"));
  if (o.proj && !payOn()) tip.appendChild(tipRow(none, "", `renewals past ${DATA.mortgage.last_year} use ${DATA.mortgage.last_year} rates`));
}
function hideTip() {
  if (chartCtx) chartCtx.cross.setAttribute("visibility", "hidden");
  $("tooltip").hidden = true;
}

function drawTable(incPts, houPts, ratioPts, taxPts) {
  const years = [...new Set([...incPts, ...houPts, ...taxPts].map((p) => p.year))].sort((a, b) => a - b);
  const tm = new Map(taxPts.map((p) => [p.year, p]));
  const im = new Map(incPts.map((p) => [p.year, p]));
  const hm = new Map(houPts.map((p) => [p.year, p]));
  const rm = new Map(ratioPts.map((p) => [p.year, p]));
  const t = document.createElement("table");
  const head = t.createTHead().insertRow();
  for (const h of ["Year", incomeShort(), "Index", "Grade", shortHousing(), "Index", "Grade", ratioShort(), ...(taxPts.length ? [taxPartsLabel() + " ÷ income"] : [])]) {
    const th = document.createElement("th");
    th.textContent = h;
    head.appendChild(th);
  }
  const body = t.createTBody();
  for (const y of years) {
    const r = body.insertRow();
    const i = im.get(y), h = hm.get(y), q = rm.get(y);
    for (const v of [y, i ? fmtMoney(i.value) : "–", i ? fmtIdx(i.idx) : "–", i?.q || "",
                     h ? fmtMoney(h.value) : "–", h ? fmtIdx(h.idx) : "–", h?.est ? "estimate" : h?.q || "", q ? fmtRatio(q.y) : "–",
                     ...(taxPts.length ? [tm.has(y) ? fmtTaxPct(tm.get(y).y) : "–"] : [])]) {
      r.insertCell().textContent = String(v);
    }
  }
  $("table-wrap").replaceChildren(t);
}

// ---------- boot ----------
async function boot() {
  [DATA, CANADA] = await Promise.all(["data/data.json", "data/canada.json"].map((u) => fetch(u, { cache: "no-cache" }).then((r) => r.json())));
  initControls();
  initMap();
  readHash();
  $("chart").addEventListener("keydown", (e) => {
    if (!chartCtx) return;
    const n = chartCtx.years.length;
    if (e.key === "ArrowRight" || e.key === "ArrowLeft") {
      e.preventDefault();
      const cur = chartCtx.idx ?? (e.key === "ArrowRight" ? -1 : n);
      showTip(Math.max(0, Math.min(n - 1, cur + (e.key === "ArrowRight" ? 1 : -1))));
    } else if (e.key === "Escape") hideTip();
  });
  $("chart").addEventListener("blur", hideTip);
  document.addEventListener("pointerdown", (e) => { if (!$("chart").contains(e.target)) hideTip(); });
  render();
}
boot().catch((err) => {
  console.error(err);
  document.getElementById("panel").textContent = "Could not load the data. Serve this folder with a web server (see README).";
});
