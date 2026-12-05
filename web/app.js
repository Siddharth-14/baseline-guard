"use strict";

const NAMES = { pjm_dispatch: "PJM dispatch", economic_dispatch: "Economic dispatch",
                site_driven: "Site’s own cause", unclear: "Unclear" };
const SHORT = { pjm_dispatch: "PJM", economic_dispatch: "Econ", site_driven: "Site", unclear: "Unclear" };
const KIND = { "load management": "PJM load management", economic: "Economic dispatch" };
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const WEEKDAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
const REPO = "https://github.com/Siddharth-14/baseline-guard";

let portfolio, sites, evaluation;

const main = document.getElementById("main");
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const mw = (v) => v.toFixed(2);
const signed = (v, digits) => (v > 0 ? "+" : v < 0 ? "−" : "") + (digits === undefined ? mw(Math.abs(v)) : Math.abs(v).toFixed(digits));
const slug = (winter) => winter.replace("/", "-");
const chip = (label, text) => `<span class="chip ${label}">${esc(text ?? NAMES[label])}</span>`;

function parts(iso) {
  const [y, m, d] = iso.split("-").map(Number);
  return { y, m: MONTHS[m - 1], d, wd: WEEKDAYS[new Date(Date.UTC(y, m - 1, d)).getUTCDay()] };
}
const shortDay = (iso) => { const p = parts(iso); return `${p.m} ${p.d}`; };
const longDay = (iso) => { const p = parts(iso); return `${p.wd} ${p.m} ${p.d}, ${p.y}`; };
const stamp = (text) => { const [d, t] = text.split(" "); return `${shortDay(d)}, ${t}`; };

function winterLinks(current, href) {
  return `<div class="seg" role="group" aria-label="Winter">${Object.keys(portfolio.meta.winters).sort().reverse()
    .map((w) => `<a href="${href(w)}"${w === current ? ' aria-current="true"' : ""}>Winter ${w}</a>`).join("")}</div>`;
}

/* ---------- site view ---------- */

function headline(site, w) {
  if (w.new.wpl === null) return `${esc(site.name)} gets no HE9 figure: ${w.new.eligible.length} of five days fall under the 35% test`;
  const pct = w.change.pct;
  if (pct <= -10) return `${esc(site.name)} reads ${Math.round(-pct)}% lower when only the 8 to 9 a.m. hour counts`;
  return `${esc(site.name)} barely moves: ${signed(pct, 0)}% under the HE9 method`;
}

function exclusions(r) {
  if (r.fallback_required) return `${r.eligible.length} days meet the 35% test, so Manual 18 points to other data. All five days average ${mw(r.all_five)} MW, shown for reference only.`;
  if (r.excluded.length) return `Leaves out ${r.excluded.map(shortDay).join(" and ")} under the 35% test. All five days: ${mw(r.all_five)} MW.`;
  return "No day left out under the 35% test.";
}

function figure(kind, title, when, r) {
  const value = r.wpl === null ? "No figure" : `${mw(r.wpl)} <span class="unit">MW</span>`;
  return `<div class="fig ${kind}"><p class="fig-title"><span class="key" aria-hidden="true"></span>${title}</p>
    <p class="value">${value}</p><p class="fig-note">${when}. ${exclusions(r)}</p></div>`;
}

function panel(d, w, max) {
  const top = 8, base = 126;
  const y = (v) => +(base - (v / max) * (base - top)).toFixed(1);
  const windowLoad = d.load.slice(6, 21);
  const peak = Math.max(...windowLoad);
  const peakHe = 7 + windowLoad.indexOf(peak);
  const bars = d.load.map((v, i) => `<rect class="bar${i === 8 ? " nine" : ""}" x="${i * 10 + 1.5}" y="${y(v)}" width="7" height="${(base - y(v)).toFixed(1)}"/>`).join("");
  const level = (cls, v) => v === null ? "" : `<line class="${cls}" x1="0" x2="240" y1="${y(v)}" y2="${y(v)}"/>`;
  const spans = d.dispatch.map((e) => {
    const from = parseInt(e.start, 10) * 10, to = parseInt(e.end, 10) * 10;
    return `<rect class="span ${e.type === "economic" ? "econ" : "pjm"}" x="${from}" y="${base + 19}" width="${to - from}" height="8" rx="2"/>`;
  }).join("");
  const svg = `<svg viewBox="0 0 240 155" aria-hidden="true" focusable="false">
    <rect class="window" x="60" y="${top}" width="150" height="${base - top}"/>
    <rect class="slit" x="80" y="0" width="10" height="${base}"/>
    ${bars}${level("wpl-earlier", w.earlier.wpl)}${level("wpl-new", w.new.wpl)}
    <circle class="peak" cx="${(peakHe - 1) * 10 + 5}" cy="${y(peak)}" r="3.6"/>
    <line class="axis" x1="0" x2="240" y1="${base}" y2="${base}"/>
    <text x="65" y="${base + 14}">7</text><text class="nine" x="85" y="${base + 14}">9</text><text x="205" y="${base + 14}">21</text>
    ${spans}</svg>`;
  const logged = d.dispatch.map((e) => `${KIND[e.type]}, ${e.start}–${e.end} as logged`).join("; ") || "No dispatch logged";
  const notes = [];
  if (w.earlier.excluded.includes(d.date)) notes.push("Left out of the daily-peak figure");
  if (w.new.excluded.includes(d.date)) notes.push("Left out of the HE9 figure");
  if (w.new.fallback_required && w.new.eligible.includes(d.date)) notes.push("Under the 35% test at HE9");
  const inner = `<span class="panel-head"><strong>${parts(d.date).wd} ${shortDay(d.date)}</strong>${d.low ? chip(d.result.label) : ""}</span>
    ${svg}
    <span class="reads"><span>HE9 <b class="nine">${mw(d.he9)}</b> MW</span><span>Peak <b>${mw(peak)}</b> at HE${peakHe}</span></span>
    <span class="logged">${logged}</span>${notes.map((n) => `<span class="logged">${n}</span>`).join("")}`;
  const spoken = `${longDay(d.date)}: HE9 ${mw(d.he9)} megawatts, peak ${mw(peak)} at hour ending ${peakHe}. ${logged}.`;
  return d.low
    ? `<button type="button" class="panel low" data-day="${d.date}" aria-label="${esc(`${spoken} Low reading, labeled ${NAMES[d.result.label]}. Show the evidence.`)}">${inner}</button>`
    : `<div class="panel" role="img" aria-label="${esc(spoken)}">${inner}</div>`;
}

function marked(text, quotes) {
  let html = esc(text);
  for (const q of quotes) {
    const needle = esc(q.text);
    if (needle && html.includes(needle)) html = html.replace(needle, `<mark>${needle}</mark>`);
  }
  return html;
}

function records(entries, notes, result, missed) {
  const by = (id) => result.quotes.filter((q) => q.source === id);
  const log = entries.map((e) => {
    const line = `${KIND[e.type]}, ${e.start}–${e.end} as logged. Entered ${stamp(e.logged_at)}.`;
    return `<li><span class="meta">${e.id}, dispatch log</span><p>${by(e.id).length ? `<mark>${esc(line)}</mark>` : esc(line)}</p></li>`;
  });
  const said = notes.map((n) => `<li${n.id === missed ? ' class="missed"' : ""}>
    <span class="meta">${n.id}, ${esc(n.author)}, ${stamp(n.written_at)}${n.id === missed ? " <b>Not used by the model</b>" : ""}</span>
    <p>${marked(n.text, by(n.id))}</p></li>`);
  const all = [...log, ...said];
  return all.length ? `<ul class="records">${all.join("")}</ul>` : "<p>No log entry and no note for this day.</p>";
}

function quoteList(result, notes) {
  if (!result.quotes.length) return "<p>No quote given.</p>";
  return result.quotes.map((q) => {
    const note = notes.find((n) => n.id === q.source);
    const from = note ? `${note.author}, ${stamp(note.written_at)}` : "dispatch log";
    const status = q.source ? `Found word for word in ${q.source} (${esc(from)})` : "Not found in the records";
    return `<blockquote${q.source ? "" : ' class="unfound"'}><p>“${esc(q.text)}”</p><footer>${status}</footer></blockquote>`;
  }).join("");
}

function dayEvidence(d) {
  const r = d.result;
  const verdict = !d.hand ? '<span class="verdict">Not hand-labeled</span>'
    : d.hand.label === r.label ? '<span class="verdict ok">Matches the hand label</span>'
    : `<span class="verdict miss">Wrong: hand label is ${NAMES[d.hand.label]}</span>`;
  const peek = r.problems.length ? `Label withheld: ${r.problems.join(" and ")}.`
    : r.quotes.length ? `“${r.quotes[0].text}”` : "No quote: the model could not name a cause.";
  return `<details class="day-ev" id="d-${d.date}">
    <summary><span class="when">${longDay(d.date)}</span><span class="read">${mw(d.he9)} MW at HE9</span>
      ${chip(r.label)}${verdict}<span class="peek">${esc(peek)}</span></summary>
    <div class="ev-body">
      <div><h3>Quoted by the model</h3>${quoteList(r, d.notes)}
        <p class="reason"><b>Model’s reason, not checked:</b> ${esc(r.reason || "none")}</p>
        ${d.hand ? `<p class="reason"><b>Hand label ${NAMES[d.hand.label]}:</b> ${esc(d.hand.why)}</p>` : ""}</div>
      <div><h3>Records it was given</h3>${records(d.dispatch, d.notes, r)}
        <h3>Worked out by code</h3><ul class="facts">${d.facts.map((f) => `<li>${esc(f)}</li>`).join("")}</ul></div>
    </div></details>`;
}

function memoBlock(text) {
  const body = text.split("\n").slice(1).filter(Boolean).map((line) => {
    if (/^Winter \d{4}\/\d\d$/.test(line) || line === "Low HE9 readings") return `<h3>${line}</h3>`;
    if (line.startsWith("  ")) return `<p class="memo-quote">${esc(line.trim())}</p>`;
    return `<p>${esc(line)}</p>`;
  }).join("");
  return `<section class="memo"><h2>Site memo</h2>
    <p class="sub">Assembled by code from computed readings and quotes that passed the check.</p>${body}</section>`;
}

function siteView(route) {
  const site = sites[route.site];
  const w = site.winters[route.winter];
  const max = 1.04 * Math.max(...Object.values(site.winters).flatMap((x) => x.days.flatMap((d) => d.load)));
  const low = w.days.filter((d) => d.low);
  const options = portfolio.sites.map((s) => `<option value="${s.id}"${s.id === route.site ? " selected" : ""}>${esc(s.name)}${s.id === portfolio.meta.worst ? " (largest drop)" : ""}</option>`).join("");
  const change = w.change.mw === null ? ""
    : `<div class="fig delta"><p class="fig-title">Change on the same load</p><p class="value">${signed(w.change.mw)} <span class="unit">MW</span></p><p class="fig-note">${signed(w.change.pct, 0)}%. A reading, not a registration value.</p></div>`;
  const isWorst = route.site === portfolio.meta.worst && route.winter === portfolio.meta.focus;
  return `
    <div class="controls"><label for="pick">Site</label><select id="pick">${options}</select>
      ${winterLinks(route.winter, (x) => `#/site/${route.site}/${slug(x)}`)}</div>
    <h1>${headline(site, w)}</h1>
    <p class="sub">${esc(site.kind[0].toUpperCase() + site.kind.slice(1))}. Winter ${route.winter}, same synthetic load under both methods.${isWorst ? ` Largest drop of the ${portfolio.meta.sites} sites.` : ""}</p>
    <div class="figures">
      ${figure("earlier", "Each day’s peak in HE7–21", "Method through delivery year 2026/27", w.earlier)}
      ${figure("new", "HE9 only, 8 to 9 a.m.", "Method from delivery year 2027/28", w.new)}
      ${change}
    </div>
    <div class="strip">${w.days.map((d) => panel(d, w, max)).join("")}</div>
    <ul class="legend">
      <li><i class="sw nine"></i>HE9 load</li><li><i class="sw dot"></i>Day’s peak in HE7–21 (shaded)</li>
      <li><i class="sw dash"></i>Daily-peak figure</li><li><i class="sw line"></i>HE9 figure</li>
      <li><i class="sw pjm"></i>PJM load management, as logged</li><li><i class="sw econ"></i>Economic dispatch, as logged</li>
    </ul>
    <section class="evidence"><h2>Why each low HE9 reading happened</h2>
      <p class="sub">${low.length ? `Low means HE9 under 70% of this site’s typical ${mw(site.typical_he9)} MW. Open a day to see the records.` : `No low day this winter: every HE9 reading is at least 70% of this site’s typical ${mw(site.typical_he9)} MW.`}</p>
      ${low.map(dayEvidence).join("")}</section>
    ${memoBlock(site.memo)}`;
}

/* ---------- portfolio view ---------- */

function portfolioView(route) {
  const rows = portfolio.sites.map((s) => ({ ...s, w: s.winters[route.winter] }))
    .sort((a, b) => (a.w.change.mw ?? Infinity) - (b.w.change.mw ?? Infinity));
  const moved = rows.filter((r) => r.w.change.pct !== null && r.w.change.pct <= -10).length;
  const none = rows.filter((r) => r.w.change.mw === null).length;
  const value = (r) => r.wpl === null ? "No figure" : `${mw(r.wpl)} MW`;
  const body = rows.map((r) => {
    const causes = Object.entries(r.w.causes).filter(([, n]) => n).map(([label, n]) => chip(label, `${n} ${SHORT[label]}`)).join("");
    const change = r.w.change.mw === null ? "Needs other data" : `${signed(r.w.change.mw)} MW <small>${signed(r.w.change.pct, 0)}%</small>`;
    return `<tr><th scope="row"><a href="#/site/${r.id}/${slug(route.winter)}">${esc(r.name)}</a><small>${esc(r.kind)}</small></th>
      <td data-label="Daily peak">${value(r.w.earlier)}</td><td data-label="HE9">${value(r.w.new)}</td>
      <td data-label="Change" class="change">${change}</td><td data-label="Low HE9 days" class="causes">${causes || "None"}</td></tr>`;
  }).join("");
  return `
    <div class="controls">${winterLinks(route.winter, (x) => `#/portfolio/${slug(x)}`)}</div>
    <h1>${moved} of ${rows.length} sites read at least 10% lower under HE9${none ? `, and ${none} gets no figure` : ""}</h1>
    <p class="sub">Winter ${route.winter}, same load under both methods, largest drop first. Labels are the local model’s.</p>
    <table class="portfolio"><thead><tr><th scope="col">Site</th><th scope="col">Daily peak</th><th scope="col">HE9</th><th scope="col">Change</th><th scope="col">Low HE9 days by label</th></tr></thead>
      <tbody>${body}</tbody></table>`;
}

/* ---------- evaluation view ---------- */

function matrix(title, confusion) {
  const labels = Object.keys(NAMES);
  const rows = labels.map((t) => `<tr><th scope="row">${SHORT[t]}</th>${labels.map((p) => {
    const n = confusion[t][p];
    return `<td class="h${Math.min(3, Math.ceil(n / 3))}${t === p ? " diag" : ""}">${n}</td>`;
  }).join("")}</tr>`).join("");
  return `<figure><figcaption>${title}</figcaption><table class="matrix"><thead><tr><th scope="col"><span class="hidden">Hand label</span></th>${labels.map((p) => `<th scope="col">${SHORT[p]}</th>`).join("")}</tr></thead><tbody>${rows}</tbody></table></figure>`;
}

function evalView() {
  const { model: m, rules: k, paired, failure: f, by_trap: traps } = evaluation;
  const pctOf = (a, b) => `${a} of ${b}`;
  const range = (s) => `${pctOf(s.correct, s.n)} <small>95% interval ${Math.round(100 * s.accuracy_95[0])}–${Math.round(100 * s.accuracy_95[1])}%</small>`;
  const title = k.correct > m.correct ? `Keyword rules outscored the local model: ${k.correct} of ${m.n} against ${m.correct}`
    : m.correct > k.correct ? `The local model outscored keyword rules: ${m.correct} of ${m.n} against ${k.correct}`
    : `The local model and keyword rules tie at ${m.correct} of ${m.n}`;
  const saidSite = Object.values(m.confusion).reduce((sum, row) => sum + row.site_driven, 0);
  const wereSite = Object.values(m.confusion.site_driven).reduce((sum, n) => sum + n, 0);
  const metric = (name, a, b) => `<tr><th scope="row">${name}</th><td data-label="Local model">${a}</td><td data-label="Keyword rules">${b}</td></tr>`;
  return `
    <h1>${title}</h1>
    <p class="sub">${m.n} hand-labeled synthetic site-days. The model is ${esc(evaluation.model_name)} (Apache-2.0), run on a laptop at temperature 0, followed by a check that every quote exists in the records.</p>
    <table class="metrics"><thead><tr><th scope="col">Measure</th><th scope="col">Local model + quote check</th><th scope="col">Keyword rules</th></tr></thead><tbody>
      ${metric("Right label", range(m), range(k))}
      ${metric("Real PJM dispatch days found", pctOf(m.pjm_found, m.pjm_days), pctOf(k.pjm_found, k.pjm_days))}
      ${metric("Other days wrongly called PJM dispatch", pctOf(m.false_pjm, m.not_pjm), pctOf(k.false_pjm, k.not_pjm))}
      ${metric("Quotes not found in the records", pctOf(m.unsupported_quotes, m.quotes), pctOf(k.unsupported_quotes, k.quotes))}
      ${metric("Labels withheld by the quote check", m.labels_withheld, k.labels_withheld)}
    </tbody></table>
    <div class="reading">
      <p>The gap is too small to call: only the model is wrong on ${paired.only_model_wrong} days and only the rules on ${paired.only_rules_wrong} (exact McNemar p = ${paired.mcnemar_p.toFixed(2)}).</p>
      <p>The model errs away from PJM. It answered “site’s own cause” on ${saidSite} days when ${wereSite} were, so a low count of false PJM calls comes with missed real ones.</p>
    </div>

    <section class="failure"><h2>One real failure: ${esc(f.headline.toLowerCase())}</h2>
      <p class="verdicts"><span>${esc(f.site)}, ${longDay(f.date)}</span><span>Hand label ${chip(f.truth)}</span><span>Model ${chip(f.result.label)}</span><span>Rules ${chip(f.rules)}</span></p>
      <p class="what">${esc(f.what)}</p>
      <p class="reason"><b>Why the hand label says ${NAMES[f.truth]}:</b> ${esc(f.why_label)}</p>
      <div class="ev-body">
        <div><h3>Records it was given</h3>${records(f.entries, f.notes, f.result, f.missed_record)}</div>
        <div><h3>What it quoted</h3>${quoteList(f.result, f.notes)}<p class="reason"><b>Its reason:</b> ${esc(f.result.reason)}</p></div>
      </div>
      <p class="what">${esc(f.lesson)}</p>
      <p><a href="#/site/${f.site_id}/${slug(portfolio.meta.focus)}/${f.date}">Open this day on the site view</a></p>
    </section>

    <section><h2>Where the answers went</h2>
      <p class="sub">Rows are the hand label, columns the answer. Boxed cells are correct.</p>
      <div class="matrices">${matrix("Local model + quote check", m.confusion)}${matrix("Keyword rules", k.confusion)}</div></section>

    <section><h2>By planted trap</h2><p class="sub">Counts this small show behavior, not rates.</p>
      <table class="traps"><thead><tr><th scope="col">What the day tests</th><th scope="col">Days</th><th scope="col">Model right</th><th scope="col">Rules right</th></tr></thead><tbody>
      ${Object.entries(traps).sort((a, b) => b[1].n - a[1].n).map(([t, v]) => `<tr><th scope="row">${esc(t.replaceAll("_", " "))}</th><td>${v.n}</td><td>${v.model}</td><td>${v.rules}</td></tr>`).join("")}
      </tbody></table></section>

    <section class="method"><h2>How it was scored</h2>
      <ul><li>Labels were written by hand and committed before the keyword rules and before any model run.</li>
        <li>One author made the data, the notes, the labels, the prompt and the rules: the AI assistant that built this. Read the scores with that in mind.</li>
        <li>One sentence was added to the prompt after a format fault on 10 unlabeled days. Nothing changed after scoring.</li>
        <li>A second run over all ${portfolio.meta.low_days} low days gave identical labels and quotes.</li></ul>
      <details><summary>The model’s instructions</summary><pre>${esc(evaluation.system_prompt)}</pre></details>
      <p><a href="${REPO}/tree/main/eval">Results, answers and validation notes in the repository</a></p></section>`;
}

/* ---------- routing ---------- */

function parseRoute() {
  const [view, a, b, c] = location.hash.replace(/^#\/?/, "").split("/");
  const winter = (s) => Object.keys(portfolio.meta.winters).find((w) => slug(w) === s) || portfolio.meta.focus;
  if (view === "eval") return { view };
  if (view === "portfolio") return { view, winter: winter(a) };
  const known = view === "site" && Object.hasOwn(sites, a);
  return { view: "site", site: known ? a : portfolio.meta.worst, winter: winter(known ? b : ""), day: known ? c : "" };
}

function openDay(date, scroll) {
  const box = document.getElementById(`d-${date}`);
  if (!box) return;
  box.open = true;
  if (scroll) {
    const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
    box.scrollIntoView({ behavior: calm ? "auto" : "smooth", block: "start" });
    box.querySelector("summary").focus({ preventScroll: true });
  }
}

function render() {
  const route = parseRoute();
  main.innerHTML = { site: siteView, portfolio: portfolioView, eval: evalView }[route.view](route);
  for (const link of document.querySelectorAll("nav a")) {
    if (link.dataset.view === route.view) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  document.getElementById("pick")?.addEventListener("change", (e) => { location.hash = `#/site/${e.target.value}/${slug(route.winter)}`; });
  for (const button of main.querySelectorAll("button.panel")) {
    button.addEventListener("click", () => {
      history.replaceState(null, "", `#/site/${route.site}/${slug(route.winter)}/${button.dataset.day}`);
      openDay(button.dataset.day, true);
    });
  }
  if (route.day) openDay(route.day, true);
  else window.scrollTo(0, 0);
}

async function start() {
  try {
    [portfolio, sites, evaluation] = await Promise.all(["portfolio", "sites", "eval"].map(async (name) => {
      const response = await fetch(`data/${name}.json`);
      if (!response.ok) throw new Error(`${name}: ${response.status}`);
      return response.json();
    }));
  } catch (error) {
    main.innerHTML = `<p>The readings did not load (${esc(error.message)}). Reload the page to try again.</p>`;
    return;
  }
  document.getElementById("limits-score").textContent =
    `Labels come from a small local model that matched the hand label on ${evaluation.model.correct} of ${evaluation.model.n} days.`;
  // The skip link moves focus without changing the route.
  document.querySelector(".skip").addEventListener("click", (e) => { e.preventDefault(); main.focus(); });
  window.addEventListener("hashchange", render);
  render();
}

start();
