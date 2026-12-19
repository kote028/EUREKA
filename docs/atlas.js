"use strict";
const byId = (id) => document.getElementById(id);
function add(parent, tag, label) {
  const el = document.createElement(tag);
  if (label !== undefined) el.textContent = label;
  parent.append(el);
  return el;
}
function start(data) {
  const lookup = new Map(data.papers.map((p) => [p.id, p]));
  const query = byId("query"),
    year = byId("year");
  const title = (p) => [p.title, ...p.topics].join(" ").toLowerCase();
  const incoming = new Map();
  for (const p of data.papers) {
    for (const id of p.references) {
      if (!incoming.has(id)) incoming.set(id, []);
      incoming.get(id).push(p.id);
    }
  }
  byId("stats").textContent = [
    ["papers", data.papers.length],
    ["nodes", data.nodes],
    ["relationships", data.edges],
    ["proposals", data.leads.length],
  ]
    .map(([name, n]) => n.toLocaleString("en-US") + " " + name)
    .join("  ·  ");
  for (const n of [...new Set(data.papers.map((p) => p.year))].sort(
    (a, b) => b - a,
  ))
    add(year, "option", String(n));
  function paperLink(parent, p) {
    const a = add(parent, "a", p.title + " ↗");
    const url = new URL(p.url);
    if (["arxiv.org", "openalex.org"].includes(url.hostname)) {
      url.protocol = "https:";
      a.href = url.toString();
      a.target = "_blank";
      a.rel = "noopener noreferrer";
    }
  }
  function artwork(card, n, year) {
    const frame = add(card, "div");
    frame.className = "cover";
    const art = add(frame, "img");
    art.src = "./art/" + (n % 8) + ".svg";
    art.alt = "";
    art.loading = n < 4 ? "eager" : "lazy";
    add(frame, "small", year);
  }
  byId("search").onsubmit = (e) => {
    e.preventDefault();
    byId("count").scrollIntoView({ behavior: "smooth" });
  };
  let term = "",
    limit = 12;
  function topic(parent, t, count) {
    const button = add(parent, "button", t);
    button.type = "button";
    if (count) add(button, "span", count);
    button.setAttribute("aria-pressed", String(term === t));
    button.onclick = () => {
      term = term === t ? "" : t;
      reset();
      byId("query").scrollIntoView({ block: "center" });
    };
  }
  function draw() {
    const words = query.value.trim().toLowerCase().split(/\s+/);
    const rows = data.papers.filter(
      (p) =>
        (!year.value || String(p.year) === year.value) &&
        (!term || p.topics.includes(term)) &&
        words.every((word) => title(p).includes(word)),
    );
    rows.sort(
      (a, b) =>
        (incoming.get(b.id)?.length || 0) - (incoming.get(a.id)?.length || 0) ||
        b.year - a.year,
    );
    const counts = new Map();
    for (const p of rows)
      for (const t of p.topics) counts.set(t, (counts.get(t) || 0) + 1);
    const concepts = byId("concepts");
    concepts.replaceChildren();
    if (term) topic(concepts, term, rows.length);
    [...counts]
      .filter(([t]) => t !== term)
      .sort((a, b) => b[1] - a[1])
      .filter(([name]) => name.length < 27)
      .slice(0, 5)
      .forEach(([t, n]) => topic(concepts, t, n));
    byId("count").textContent =
      rows.length + " matching papers" + (term ? " · " + term : "");
    const results = byId("papers");
    results.replaceChildren();
    for (const [idx, p] of rows.slice(0, limit).entries()) {
      const card = add(results, "article");
      artwork(card, idx, p.year);
      paperLink(card, p);
      p.topics.slice(0, 3).forEach((t) => topic(card, t));
      for (const [label, ids] of [
        ["References", p.references],
        ["Cited by", incoming.get(p.id) || []],
      ]) {
        if (!ids.length) continue;
        const details = add(card, "details");
        add(
          details,
          "summary",
          label + " in this collection (" + ids.length + ")",
        );
        ids.forEach((id) => paperLink(details, lookup.get(id)));
      }
    }
    byId("more").hidden = limit >= rows.length;
  }
  function reset() {
    limit = 12;
    draw();
  }
  query.value =
    new URLSearchParams(location.search).get("q")?.slice(0, 200) || "";
  query.oninput = reset;
  year.onchange = reset;
  byId("clear").onclick = () => {
    term = query.value = year.value = "";
    reset();
  };
  byId("more").onclick = () => {
    limit += 12;
    draw();
  };
  function tab(ideas) {
    byId("explore").hidden = ideas;
    byId("proposals").hidden = !ideas;
    byId("ideas").setAttribute("aria-pressed", String(ideas));
    byId("library").setAttribute("aria-pressed", String(!ideas));
  }
  byId("library").onclick = () => tab(false);
  byId("ideas").onclick = () => tab(true);
  for (const [i, g] of data.leads.entries()) {
    const card = add(byId("questions"), "article");
    artwork(card, i + 2, "Proposal " + (i + 1));
    add(
      card,
      "small",
      g.signals.co_mentions +
        " joint mentions · " +
        g.signals.bridges +
        " citation bridges",
    );
    add(card, "h2", g.question);
    add(card, "p", g.hypothesis);
    const d = add(card, "details");
    add(d, "summary", "Inspect evidence and protocol");
    [g.method, g.task].forEach((t, i) => {
      add(d, "h3", t);
      g.sources[i].forEach((id) => paperLink(d, lookup.get(id)));
    });
    if (g.joint.length) {
      add(d, "h3", "Existing joint coverage");
      g.joint.forEach((id) => paperLink(d, lookup.get(id)));
    }
    add(d, "pre", JSON.stringify(g.plan, null, 2));
  }
  draw();
}
fetch("./atlas.json")
  .then((r) => {
    if (!r.ok) throw Error();
    return r.json();
  })
  .then(start)
  .catch(() => {
    byId("stats").textContent = "Unable to load the snapshot. Reload to retry.";
  });

const themeButton = byId("theme");
function setAppearance(dark) {
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  themeButton.textContent = dark ? "☀" : "☾";
  themeButton.title = dark ? "Switch to light mode" : "Switch to dark mode";
  themeButton.setAttribute("aria-label", themeButton.title);
}
let preference;
try {
  preference = localStorage.getItem("eureka-theme");
} catch {}
setAppearance(
  preference
    ? preference === "dark"
    : matchMedia("(prefers-color-scheme: dark)").matches,
);
themeButton.onclick = () => {
  setAppearance(document.documentElement.dataset.theme !== "dark");
  try {
    localStorage.setItem(
      "eureka-theme",
      document.documentElement.dataset.theme,
    );
  } catch {}
};
