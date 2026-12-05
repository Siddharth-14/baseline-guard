// Renders every route of web/app.js against web/data with a stub DOM. No browser, no packages.
const assert = require("assert");
const fs = require("fs");
const vm = require("vm");

const read = (path) => fs.readFileSync(path, "utf8");
const element = () => ({ innerHTML: "", textContent: "", focus() {}, addEventListener() {}, querySelectorAll: () => [] });
const main = element();
const context = {
  location: { hash: "" },
  history: { replaceState() {} },
  window: { addEventListener() {}, scrollTo() {} },
  document: {
    getElementById: (id) => (id === "main" ? main : id === "limits-score" ? element() : null),
    querySelector: element,
    querySelectorAll: () => [],
  },
  fetch: async (path) => ({ ok: true, json: async () => JSON.parse(read(`web/${path}`)) }),
};
vm.createContext(context);
vm.runInContext(read("web/app.js"), context);

setImmediate(() => {
  const sites = JSON.parse(read("web/data/sites.json"));
  const routes = ["", "#/eval"];
  for (const winter of ["2024-25", "2025-26"]) {
    routes.push(`#/portfolio/${winter}`);
    for (const id of Object.keys(sites)) routes.push(`#/site/${id}/${winter}`);
  }
  for (const route of routes) {
    context.location.hash = route;
    context.render();
    const html = main.innerHTML;
    assert(html.includes("<h1>"), `${route}: nothing rendered`);
    // The page's security policy blocks inline styles.
    assert(!/\bundefined\b|\bNaN\b|\[object |>null<|style="/.test(html), `${route}: bad output`);
  }
  console.log(`${routes.length} routes render`);
});
