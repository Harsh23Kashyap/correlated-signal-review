import { inspect, covarianceControl } from "./math.mjs";
const $ = (id) => document.getElementById(id),
  letters = "ABCDEF",
  storage = "signal-atlas-review-v1";
let index = null,
  bundle = null,
  activeSize = "all",
  graphPage = 0,
  request = 0,
  step = 3,
  timer = null,
  motionOff = false,
  undo = null;
let state = {
  graph: null,
  mechanism: "signed",
  strength: "075",
  seed: 20261215,
  m: 512,
  k: 5,
  node: 0,
  note: "",
};
const cache = new Map();
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
function syncTheme() { $("theme").setAttribute("aria-pressed", String(document.documentElement.dataset.theme === "dark")); }
const explanation = [
  "Start with a mathematical reference graph and the fixed low-pass filter. No real identities are involved.",
  "Change excitation covariance. A constant common mode and a signed common mode have the same strength but different directions.",
  "Estimate the signal covariance, or use its exact population value. Its eigenvectors need not align with the reference graph.",
  "Read the saved assignment, then check structural ambiguity, known truth and the stronger control. An optimum is not an identity certificate.",
];
const pct = (x) => (x === null ? "Undefined" : (100 * x).toFixed(1) + "%");
const num = (x) => (Math.abs(x) < 1e-4 ? x.toExponential(2) : x.toFixed(4));
function arm() {
  return state.mechanism === "iid" ? "iid" : state.mechanism + state.strength;
}
function palette() {
  const c = getComputedStyle(document.documentElement);
  return Object.fromEntries(
    ["ink", "muted", "action", "surface", "line", "soft", "on-action"].map(
      (k) => [k, c.getPropertyValue("--" + k).trim()],
    ),
  );
}
function stop() {
  if (timer) clearInterval(timer);
  timer = null;
  if ($("stop")) $("stop").disabled = true;
  if ($("play"))
    $("play").textContent =
      step === 3 ? "Replay explanation" : "Play explanation";
}
function message(text) {
  $("review-status").textContent = text;
}
function current() {
  if (!bundle) return null;
  const id = [
    state.graph,
    state.seed,
    arm(),
    state.m === 0 ? "population" : "sample",
    state.m,
  ].join("|");
  const condition = bundle.conditions.find((c) => c.id === id),
    row = bundle.matches.find((r) => r.condition === id && r.k === state.k),
    control = bundle.controls.find((r) => r.condition === id);
  if (!condition || !row || !control)
    throw Error("This registered condition was not found.");
  const result = inspect(bundle.graph, condition, row),
    stronger = covarianceControl(bundle.graph, condition, control);
  return { condition, row, control, result, stronger };
}
function controls() {
  $("motion").setAttribute("aria-pressed", String(motionOff));
  syncTheme();
  document
    .querySelectorAll("[data-mechanism]")
    .forEach((b) =>
      b.setAttribute(
        "aria-pressed",
        String(b.dataset.mechanism === state.mechanism),
      ),
    );
  document
    .querySelectorAll("[data-samples]")
    .forEach((b) =>
      b.setAttribute("aria-pressed", String(+b.dataset.samples === state.m)),
    );
  document
    .querySelectorAll("[data-size]")
    .forEach((b) =>
      b.setAttribute("aria-pressed", String(b.dataset.size === activeSize)),
    );
  $("strength").value = state.strength;
  $("strength").disabled = state.mechanism === "iid";
  $("seed").value = String(state.seed);
  $("k").max = bundle?.graph.n || 6;
  $("k").value = state.k;
  $("k-label").textContent = state.k;
  $("mechanism-note").textContent =
    state.mechanism === "iid"
      ? "Zero correlation: identity excitation covariance."
      : state.mechanism === "constant"
        ? "All vertices share a common direction. Population covariance commutes with the Laplacian."
        : "A balanced signed common direction can change population eigenvectors. It need not commute with the Laplacian.";
  $("note").value = state.note;
  $("undo").disabled = !undo;
}
function graphChoices() {
  if (!index) return;
  const query = $("graph-search").value.trim().toLowerCase();
  const eligible = index.graphs.filter(
    (g) =>
      (activeSize === "all" || g.n === +activeSize) &&
      (!query || g.id.includes(query) || String(g.n) === query),
  );
  graphPage = Math.min(
    graphPage,
    Math.max(0, Math.ceil(eligible.length / 8) - 1),
  );
  const start = graphPage * 8,
    shown = eligible.slice(start, start + 8);
  $("graph-count").textContent = eligible.length
    ? `${start + 1}–${start + shown.length} of ${eligible.length} matching graphs`
    : "0 matching graphs";
  $("previous-graphs").disabled = graphPage === 0;
  $("next-graphs").disabled = start + 8 >= eligible.length;
  $("graph-list").innerHTML = eligible.length
    ? shown
        .map(
          (g) =>
            `<button type="button" data-graph="${g.id}" aria-pressed="${g.id === state.graph}">Atlas ${g.id.slice(5)} · ${g.n} nodes<span>${g.edges} edges · ${g.asymmetric} asymmetric${g.degenerate ? " · repeated spectrum" : ""}</span></button>`,
        )
        .join("")
    : "<p>No graph matches. Clear the search or choose another size. The currently loaded case remains below.</p>";
}
function miniGraph(g, c) {
  const p = Array.from({ length: g.n }, (_, i) => [
    60 + 42 * Math.cos(-Math.PI / 2 + (i * 2 * Math.PI) / g.n),
    60 + 42 * Math.sin(-Math.PI / 2 + (i * 2 * Math.PI) / g.n),
  ]);
  let svg =
    '<svg viewBox="0 0 120 120" role="img" aria-label="Selected reference graph">';
  for (let i = 0; i < g.n; i++)
    for (let j = i + 1; j < g.n; j++)
      if (g.adjacency[i][j])
        svg += `<path d="M${p[i]}L${p[j]}" fill="none" stroke="${c.line}" stroke-width="2"/>`;
  p.forEach(
    ([x, y], i) =>
      (svg += `<circle cx="${x}" cy="${y}" r="9" fill="${g.asymmetric.includes(i) ? c.action : c.surface}" stroke="${c.ink}" stroke-width="2"/>`),
  );
  $("mini-graph").innerHTML = svg + "</svg>";
}
function mapping(g, c, match) {
  const color = palette(),
    n = g.n,
    y = (i) => 70 + i * (260 / (n - 1));
  let svg = `<svg viewBox="0 0 600 390" role="img" aria-labelledby="mapping-title mapping-desc"><title id="mapping-title">Saved anonymous-to-reference assignment</title><desc id="mapping-desc">${match.assignment.map((j, i) => letters[i] + " maps to " + j + ", known synthetic truth " + c.order[i]).join("; ")}. Structural orbits ${g.orbits.map((o) => "{" + o.join(",") + "}").join(" ")}.</desc><defs><pattern id="ambiguity-hatch" width="8" height="8" patternUnits="userSpaceOnUse"><path d="M0 8L8 0" stroke="${color.line}" stroke-width="1" opacity=".4"/></pattern></defs><text class="diagram-heading" x="80" y="25" fill="${color.muted}" text-anchor="middle" font-size="23">Anonymous</text><text class="diagram-heading" x="520" y="25" fill="${color.muted}" text-anchor="middle" font-size="23">Reference</text>`;
  for (let i = 0; i < n; i++) {
    const chosen = i === state.node,
      j = match.assignment[i];
    svg += `<path class="match-path" d="M110 ${y(i)}C250 ${y(i)} 350 ${y(j)} 490 ${y(j)}" fill="none" stroke="${chosen ? color.action : color.line}" stroke-width="${chosen ? 5 : 2}" opacity="${step === 3 ? (chosen ? 1 : 0.45) : 0.18}"/>`;
  }
  if (step === 3) {
    const target = c.order[state.node];
    svg += `<path d="M110 ${y(state.node) + 8}C240 ${y(state.node) + 8} 360 ${y(target) + 8} 490 ${y(target) + 8}" fill="none" stroke="${color.ink}" stroke-width="3" stroke-dasharray="9 7"/>`;
  }
  for (let i = 0; i < n; i++) {
    const ambiguous = !g.asymmetric.includes(i),
      selected = i === state.node;
    svg += `<circle cx="80" cy="${y(i)}" r="22" fill="${selected ? color.action : color.surface}" stroke="${color.action}" stroke-width="3"/><text class="node-label" x="80" y="${y(i) + 9}" font-size="28" text-anchor="middle" fill="${selected ? color["on-action"] : color.ink}">${letters[i]}</text><circle cx="520" cy="${y(i)}" r="22" fill="${color.surface}" stroke="${color.ink}" stroke-width="2"/>${ambiguous ? `<circle cx="520" cy="${y(i)}" r="21" fill="url(#ambiguity-hatch)"/>` : ""}<text class="node-label" x="520" y="${y(i) + 9}" font-size="28" text-anchor="middle" fill="${color.ink}">${i}</text>`;
  }
  svg += "</svg>";
  $("mapping").classList.toggle("playing", !!timer);
  $("mapping").innerHTML = svg;
}
function render() {
  if (!bundle) return;
  const { condition: c, row, result: r, control } = current(),
    g = bundle.graph;
  $("case-title").textContent = `Atlas ${g.atlas_index} · ${g.n} vertices`;
  $("case-key").textContent =
    `${c.phase === "population" ? "Exact population covariance" : c.m.toLocaleString() + " synthetic samples"} · ${arm()} · seed ${state.seed} · K=${state.k}`;
  miniGraph(g, palette());
  mapping(g, c, row);
  $("node-buttons").innerHTML = Array.from(
    { length: g.n },
    (_, i) =>
      `<button type="button" data-node="${i}" aria-label="Inspect anonymous row ${letters[i]}" aria-pressed="${i === state.node}">${letters[i]}</button>`,
  ).join("");
  const value = r.asymmetric_total
      ? `${r.asymmetric_correct}/${r.asymmetric_total}`
      : "Undefined",
    strong = control.asymmetric_total
      ? `${control.asymmetric_correct}/${control.asymmetric_total}`
      : "Undefined";
  $("metrics").innerHTML =
    `<div class="metric">Asymmetric correct<strong>${value}</strong><span>${r.asymmetric_total ? pct(r.asymmetric_accuracy) : "No asymmetric vertices"}</span></div><div class="metric">Orbit compatible<strong>${r.orbit_compatible}/${g.n}</strong><span>Does not prove unique labels</span></div><div class="metric">Known-filter control<strong>${strong}</strong><span>Uses extra information</span></div>`;
  const predicted = row.assignment[state.node],
    truth = c.order[state.node],
    fixed = g.asymmetric.includes(truth);
  $("case-interpretation").textContent =
    `Row ${letters[state.node]} is assigned to reference ${predicted}; its known synthetic origin is ${truth}. ${fixed ? (predicted === truth ? "This structurally asymmetric vertex is correct in this saved case." : "This structurally asymmetric vertex is mismatched in this saved case.") : "The origin shares a structural orbit, so a raw label match alone does not establish unique identifiability."}`;
  const warnings = [];
  if (g.reference_degenerate || c.observed_degenerate)
    warnings.push(
      "Repeated eigenvalues: absolute eigenvectors remain basis dependent.",
    );
  if (row.assignment_gap <= 1e-10)
    warnings.push("The assignment objective is tied or nearly tied.");
  warnings.push(
    "Graph-only ambiguity can be broken by a known correlated prior or other side information.",
  );
  $("ambiguity-note").textContent = warnings.join(" ");
  $("step-count").textContent = `${step + 1} / 4`;
  $("step-copy").textContent = explanation[step];
  $("stop").disabled = !timer;
  $("play").textContent = timer
    ? "Playing…"
    : step === 3
      ? "Replay explanation"
      : "Play explanation";
  $("row-explanation").textContent =
    `Selected row ${letters[state.node]}: saved target ${predicted} has score ${num(r.score[state.node][predicted])}. Known truth ${truth} has score ${num(r.score[state.node][truth])}. These are matching scores, not calibrated probabilities.`;
  $("score-matrix").innerHTML =
    `<table class="score"><caption>Absolute-eigenvector inner products · outlined cell is the saved assignment</caption><thead><tr><th scope="col">Row</th>${Array.from({ length: g.n }, (_, i) => `<th scope="col">${i}</th>`).join("")}</tr></thead><tbody>${r.score.map((values, i) => `<tr class="${i === state.node ? "active-row" : ""}"><th scope="row">${letters[i]}</th>${values.map((value, j) => `<td class="${row.assignment[i] === j ? "assigned" : ""}" style="--alpha:${0.18 * Math.min(1, value)}" title="${value}">${value.toFixed(3)}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
  const full = bundle.matches.find((x) => x.condition === c.id && x.k === g.n);
  $("exact-details").innerHTML =
    `<p>Graph-only orbits: <b>${g.orbits.map((o) => "{" + o.join(", ") + "}").join(" ")}</b><br>Exact asymmetric vertices: ${g.asymmetric.join(", ") || "none"}<br>Single-swap estimate of asymmetric vertices: ${g.single_swap_asymmetric.join(", ") || "none"}</p><p>Oracle row margin: ${row.oracle_row_margin === null ? "undefined" : num(row.oracle_row_margin)} (uses truth)<br>Global assignment gap: ${num(row.assignment_gap)} (uniqueness of this objective only)<br>Excitation/Laplacian commutator norm: ${num(c.commutator_frobenius)}</p><p>Full-K source-inspired control: ${pct(full.asymmetric_accuracy)}. Known-filter covariance control: ${pct(control.asymmetric_accuracy)}. The latter knows filter values and the iid scale, and is misspecified under correlation.</p>`;
  $("export").disabled = false;
}
async function loadGraph(id, restoreK = null) {
  if (!index) return;
  const record = index.graphs.find((g) => g.id === id);
  if (!record) throw Error("Unknown graph.");
  const generation = ++request;
  stop();
  bundle = null;
  state.graph = id;
  for (const key of [
    "mini-graph",
    "mapping",
    "metrics",
    "node-buttons",
    "score-matrix",
    "exact-details",
  ])
    $(key).innerHTML = "";
  $("node-buttons").innerHTML = Array.from({length: record.n}, (_,i) => `<button type="button" disabled>${letters[i]}</button>`).join("");
  $("row-explanation").textContent = "";
  $("ambiguity-note").textContent = "";
  $("case-title").textContent = "Loading " + id;
  $("case-key").textContent = "No result shown until this graph is verified";
  $("case-interpretation").textContent = "";
  $("calculation").setAttribute("aria-busy", "true");
  $("export").disabled = true;
  controls();
  graphChoices();
  $("load-status").textContent = "Loading " + id + "…";
  $("retry").hidden = true;
  try {
    let data = cache.get(id);
    if (!data) {
      const response = await fetch(record.file);
      if (!response.ok) throw Error("HTTP " + response.status);
      const bytes = await response.arrayBuffer();
      const digest = await crypto.subtle.digest("SHA-256", bytes);
      const hex = [...new Uint8Array(digest)]
        .map((v) => v.toString(16).padStart(2, "0"))
        .join("");
      if (hex !== record.sha256)
        throw Error("Saved graph integrity check failed.");
      data = JSON.parse(new TextDecoder().decode(bytes));
      if (
        data.graph.id !== id ||
        data.conditions.length !== 60 ||
        data.matches.length !== 60 * record.n
      )
        throw Error("Incomplete saved graph.");
      cache.set(id, data);
    }
    if (generation !== request) return;
    bundle = data;
    state.k = restoreK ?? record.n - 1;
    state.k = Math.min(record.n, Math.max(1, state.k));
    state.node = Math.min(state.node, record.n - 1);
    step = 3;
    controls();
    graphChoices();
    render();
    $("load-status").textContent =
      "Saved graph verified · 60 covariance conditions · all K retained";
    $("calculation").setAttribute("aria-busy", "false");
    return true;
  } catch (e) {
    if (generation !== request) return;
    $("load-status").textContent =
      "Graph data could not load: " + e.message + " Retry to recover.";
    $("retry").hidden = false;
    $("case-title").textContent = "Graph not loaded";
    $("mapping").innerHTML = "";
    $("metrics").innerHTML = "";
    $("case-interpretation").textContent =
      "No result is shown for this missing graph.";
    $("calculation").setAttribute("aria-busy", "false");
    return false;
  }
}
function refresh() {
  if (!bundle) return;
  stop();
  step = 3;
  controls();
  render();
}
async function useExample(i) {
  if (!index) return;
  activeSize = "all";
  graphPage = 0;
  $("graph-search").value = "";
  const e = index.examples[i];
  state.mechanism =
    e.arm === "iid"
      ? "iid"
      : e.arm.startsWith("signed")
        ? "signed"
        : "constant";
  state.strength = e.arm === "iid" ? "075" : e.arm.slice(-3);
  state.seed = 20261215;
  state.m = 512;
  state.node = 0;
  await loadGraph(e.graph);
  if (bundle) {
    const { condition, row } = current();
    const candidates = condition.order
      .map((ref, i) => ({ ref, i }))
      .filter((x) => bundle.graph.asymmetric.includes(x.ref));
    state.node = (
      candidates.find((x) => row.assignment[x.i] !== x.ref) ||
      candidates[0] || { i: 0 }
    ).i;
    render();
  }
}
function exportJson(name, value) {
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(value, null, 2) + "\n"], {
      type: "application/json",
    }),
  );
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
function review() {
  const selected = current();
  if (!selected) throw Error("Load a case first.");
  return {
    schema: "signal-atlas-review-v1",
    scope:
      "Anonymous mathematical graph / synthetic signals; not a real identity or privacy certificate",
    protocol_commit: "cb2dd01",
    first_outcome_commit: "5d99e22",
    graph_sha256: index.graphs.find((g) => g.id === state.graph).sha256,
    input: structuredClone(state),
    graph: bundle.graph,
    ...selected,
    note: state.note,
  };
}
function validateSaved(s) {
  if (
    !s ||
    !index.graphs.some((g) => g.id === s.graph) ||
    !["iid", "constant", "signed"].includes(s.mechanism) ||
    !["025", "075"].includes(s.strength) ||
    ![20261215, 20261216, 20261217].includes(s.seed) ||
    ![0, 64, 512, 4096].includes(s.m) ||
    !Number.isInteger(s.k) ||
    s.k < 1 ||
    s.k > index.graphs.find((g) => g.id === s.graph).n ||
    !Number.isInteger(s.node) ||
    s.node < 0 ||
    s.node >= index.graphs.find((g) => g.id === s.graph).n ||
    typeof s.note !== "string" ||
    s.note.length > 2000
  )
    throw Error("Saved review has invalid inputs.");
  return s;
}
function results() {
  if (!index) return;
  const s = index.summary,
    c = palette(),
    labels = [
      ["iid", "Independent"],
      ["constant025", "Constant .25"],
      ["constant075", "Constant .75"],
      ["signed025", "Signed .25"],
      ["signed075", "Signed .75"],
    ];
  let bars = `<svg viewBox="0 0 600 330" role="img" aria-label="Primary K, 512 samples, mean asymmetric-node accuracy by excitation arm">`;
  labels.forEach(([key, label], i) => {
    const v = s.table[`sample/512/${key}/primary`].mean_asymmetric_accuracy;
    bars += `<text x="0" y="${28 + i * 60}" fill="${c.ink}" font-size="18">${label}</text><rect x="0" y="${38 + i * 60}" width="470" height="12" rx="6" fill="${c.soft}"/><rect x="0" y="${38 + i * 60}" width="${470 * v}" height="12" rx="6" fill="${key === "signed075" ? c.action : c.ink}"/><text x="575" y="${48 + i * 60}" text-anchor="end" fill="${c.ink}" font-size="21">${pct(v)}</text>`;
  });
  bars += "</svg>";
  let lines = `<svg viewBox="0 0 600 330" role="img" aria-label="Primary K accuracy at64,512 and4096 samples, iid versus signed.75">`;
  for (const value of [0, 0.5, 1])
    lines += `<line x1="65" x2="550" y1="${270 - 220 * value}" y2="${270 - 220 * value}" stroke="${c.line}" stroke-width="1"/><text x="50" y="${277 - 220 * value}" text-anchor="end" fill="${c.muted}" font-size="17">${100 * value}%</text>`;
  for (const [key, color] of [
    ["iid", c.ink],
    ["signed075", c.action],
  ]) {
    const pts = [64, 512, 4096].map((m, i) => [
      95 + i * 210,
      270 -
        220 * s.table[`sample/${m}/${key}/primary`].mean_asymmetric_accuracy,
    ]);
    lines += `<polyline points="${pts.map((p) => p.join(",")).join(" ")}" fill="none" stroke="${color}" stroke-width="4"/>`;
    pts.forEach(
      ([x, y]) =>
        (lines += `<circle cx="${x}" cy="${y}" r="6" fill="${c.surface}" stroke="${color}" stroke-width="3"/>`),
    );
  }
  [64, 512, 4096].forEach(
    (m, i) =>
      (lines += `<text x="${95 + i * 210}" y="305" text-anchor="middle" fill="${c.muted}" font-size="18">${m.toLocaleString()}</text>`),
  );
  lines += "</svg>";
  $("results-content").innerHTML =
    `<div class="chart-layout"><section class="chart-block"><h3>Same strength, different direction</h3><p class="fine">512 samples · K=n−1 · all 93 eligible graphs</p>${bars}</section><section class="chart-block"><h3>More samples leave a mismatch</h3><p class="fine">Dark: iid · copper: signed .75 · sample count on x-axis</p>${lines}</section></div><div class="results-note"><p><b>Registered difference: ${(100 * s.primary.mean_difference).toFixed(2)} percentage points.</b> Across graph means, ${s.primary.graph_win_tie_loss[0]} improved, ${s.primary.graph_win_tie_loss[1]} tied and ${s.primary.graph_win_tie_loss[2]} declined. These are outcomes of a fixed constructed family, not estimates of real-world prevalence.</p><p>The full-K control reaches ${pct(s.table["sample/512/signed075/full"].mean_asymmetric_accuracy)} under signed .75. The stronger known-filter covariance control reaches ${pct(s.privileged_covariance_control["sample/512/signed075"].mean_asymmetric_accuracy)}. It uses extra information; this project does not introduce a better matching algorithm.</p><p>${s.graphs_where_single_swap_overestimates_asymmetry} of 139 graphs have asymmetric sets overestimated by isolated-swap detection. The paper already acknowledges that approximation. ${s.reference_degenerate_graphs} reference graphs have repeated spectra; raw eigenvector assignments can depend on their basis.</p></div><details><summary>Posthoc nondegenerate sensitivity and all registered groups</summary><p>On ${index.sensitivity.graphs} primary-eligible graphs without repeated reference eigenvalues, the descriptive sensitivity is ${pct(index.sensitivity.iid_mean_accuracy)} iid versus ${pct(index.sensitivity.signed075_mean_accuracy)} signed .75. This is posthoc and does not replace the primary.</p><div class="matrix-scroll" role="region" aria-label="All registered result groups" tabindex="0"><table><caption>All primary/full-K groups; undefined-accuracy graphs remain saved</caption><thead><tr><th>Group</th><th>Eligible rows</th><th>Mean accuracy</th></tr></thead><tbody>${Object.entries(
      s.table,
    )
      .map(
        ([key, v]) =>
          `<tr><th scope="row">${key}</th><td>${v.eligible_rows}</td><td>${pct(v.mean_asymmetric_accuracy)}</td></tr>`,
      )
      .join("")}</tbody></table></div></details>`;
  $("export-summary").disabled = false;
}
async function loadIndex() {
  $("retry").hidden = true;
  $("load-status").textContent = "Loading the study index…";
  try {
    const response = await fetch("index.json");
    if (!response.ok) throw Error("HTTP " + response.status);
    const data = await response.json();
    if (data.graphs.length !== 139 || data.summary.matching_rows !== 48060)
      throw Error("Incomplete index.");
    index = data;
    $("examples").innerHTML = data.examples
      .map(
        (e, i) =>
          `<button type="button" data-example="${i}">${e.title}</button>`,
      )
      .join("");
    $("examples").setAttribute("aria-busy", "false");
    graphChoices();
    results();
    await useExample(0);
  } catch (e) {
    $("load-status").textContent = "Study index could not load: " + e.message;
    $("retry").hidden = false;
    $("examples").textContent = "Saved examples unavailable.";
    $("examples").setAttribute("aria-busy", "false");
  }
}
document.addEventListener("click", async (e) => {
  const b = e.target.closest("button");
  if (!b) return;
  if (b.dataset.tab) {
    stop();
    ["inspect", "results", "source"].forEach(
      (t) => ($(t + "-panel").hidden = t !== b.dataset.tab),
    );
    document
      .querySelectorAll("[data-tab]")
      .forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    return;
  }
  if (b.dataset.graph) {
    await loadGraph(b.dataset.graph);
    return;
  }
  if (b.dataset.example !== undefined) {
    await useExample(+b.dataset.example);
    return;
  }
  if (b.dataset.size) {
    activeSize = b.dataset.size;
    graphPage = 0;
    controls();
    graphChoices();
    return;
  }
  if (b.dataset.mechanism) {
    state.mechanism = b.dataset.mechanism;
    refresh();
    return;
  }
  if (b.dataset.samples !== undefined) {
    state.m = +b.dataset.samples;
    refresh();
    return;
  }
  if (b.dataset.node !== undefined) {
    state.node = +b.dataset.node;
    stop();
    render();
    document.querySelector(`[data-node="${state.node}"]`).focus();
    return;
  }
  switch (b.id) {
    case "previous-graphs":
      graphPage = Math.max(0, graphPage - 1);
      graphChoices();
      break;
    case "next-graphs":
      graphPage++;
      graphChoices();
      break;
    case "retry":
      if (index) {
        if (await loadGraph(state.graph, state.k)) message("Selected graph loaded. Review inputs are unchanged.");
      } else await loadIndex();
      break;
    case "theme":
      document.documentElement.dataset.theme =
        document.documentElement.dataset.theme === "dark" ? "light" : "dark";
      syncTheme();
      render();
      results();
      break;
    case "next":
      if (bundle) {
        stop();
        step = (step + 1) % 4;
        render();
      }
      break;
    case "play":
      if (!bundle) break;
      stop();
      step = 0;
      if (motionOff || reducedMotion.matches) {
        render();
        $("step-copy").textContent =
          explanation[0] + " Motion is off; use Next step.";
        break;
      }
      timer = setInterval(() => {
        step++;
        if (step >= 3) {
          step = 3;
          stop();
        }
        render();
      }, 1400);
      render();
      break;
    case "stop":
      stop();
      render();
      break;
    case "motion":
      motionOff = !motionOff;
      stop();
      document.body.classList.toggle("motion-off", motionOff);
      b.setAttribute("aria-pressed", String(motionOff));
      render();
      break;
    case "save":
      if (!bundle) {
        message("Load a graph before saving.");
        break;
      }
      try {
        localStorage.setItem(storage, JSON.stringify(state));
        message("Review saved in this browser.");
      } catch (err) {
        message("Browser storage is unavailable. Export this case instead.");
      }
      break;
    case "restore":
      if (!index) {
        message("Load the study index first.");
        break;
      }
      try {
        const raw = localStorage.getItem(storage);
        if (!raw) {
          message("No saved review yet. Save a case first.");
          break;
        }
        const saved = validateSaved(JSON.parse(raw));
        undo = structuredClone(state);
        state = structuredClone(saved);
        const loaded = await loadGraph(state.graph, state.k);
        message(loaded
          ? "Saved review restored. Undo returns to the previous case."
          : "Saved inputs selected, but graph data did not load. Retry to load results or Undo to return to the previous inputs.");
      } catch (err) {
        message("Review could not be restored: " + err.message);
      }
      break;
    case "undo":
      if (undo) {
        state = undo;
        undo = null;
        const loaded = await loadGraph(state.graph, state.k);
        message(loaded ? "Previous case restored." : "Previous inputs selected, but graph data did not load. Retry to load results.");
      }
      break;
    case "clear":
      try {
        localStorage.removeItem(storage);
        message("Saved review cleared. Current inputs remain.");
      } catch (err) {
        message("Browser storage could not be cleared.");
      }
      break;
    case "export":
      if (bundle) {
        exportJson("signal-atlas-review.json", review());
        message(
          "Case download prepared with the selected inputs, matrices and saved results.",
        );
      }
      break;
    case "export-summary":
      if (index)
        exportJson("signal-atlas-summary.json", {
          summary: index.summary,
          sensitivity: index.sensitivity,
        });
      break;
    case "edit-copy":
      stop();
      if (typeof window.openEditor === "function") window.openEditor();
      break;
  }
});
document.addEventListener("input", (e) => {
  if (e.target.id === "graph-search") {
    graphPage = 0;
    graphChoices();
  }
  if (e.target.id === "note") state.note = e.target.value;
  if (e.target.id === "k") {
    state.k = +e.target.value;
    stop();
    step = 3;
    $("k-label").textContent = state.k;
    render();
  }
});
document.addEventListener("change", (e) => {
  if (e.target.id === "strength") {
    state.strength = e.target.value;
    refresh();
  }
  if (e.target.id === "seed") {
    state.seed = +e.target.value;
    refresh();
  }
});
reducedMotion.addEventListener("change", () => { if (reducedMotion.matches) { stop(); render(); } });
window.addEventListener("presentation-edit-open", stop);
document.addEventListener("focusin", event => { if (event.target.closest("button,input,select,textarea,a,summary")) stop(); });
document.addEventListener("visibilitychange", () => {
  if (document.hidden) stop();
});
new IntersectionObserver((entries) => {
  if (!entries[0].isIntersecting) stop();
}).observe($("calculation"));
const content = $("ui-content");
new MutationObserver((records) => {
  if (!records.some((r) => r.target === content)) return;
  stop();
  controls();
  graphChoices();
  render();
  results();
  new IntersectionObserver((entries) => {
    if (!entries[0].isIntersecting) stop();
  }).observe($("calculation"));
}).observe(content, { childList: true });
document.body.insertAdjacentHTML(
  "beforeend",
  '<div class="cur-dot" aria-hidden="true"></div><div class="cur-ring" aria-hidden="true"></div>',
);
let cursorTimeout;
document.addEventListener(
  "pointermove",
  (e) => {
    if (e.pointerType === "touch") return;
    document.body.classList.add("cursor-active");
    for (const c of document.querySelectorAll(".cur-dot,.cur-ring")) {
      c.style.left = e.clientX + "px";
      c.style.top = e.clientY + "px";
    }
    clearTimeout(cursorTimeout);
    cursorTimeout = setTimeout(
      () => document.body.classList.remove("cursor-active"),
      1800,
    );
  },
  { passive: true },
);
document.addEventListener("pointerleave", () =>
  document.body.classList.remove("cursor-active"),
);
controls();
loadIndex();

document.addEventListener("keydown", event => {
  if ((event.metaKey || event.ctrlKey) && event.key === "e") { event.preventDefault(); window.openEditor(); }
  if (event.key === "Escape") {
    if ($("ui-editor-modal").style.display !== "none") window.closeSourceEditor();
    else if ($("ui-edit-bar").style.display !== "none") window.cancelEdits();
  }
  if ((event.metaKey || event.ctrlKey) && event.key === "0") { event.preventDefault(); window.adjSize(1 - Number(document.documentElement.style.getPropertyValue("--font-scale") || 1)); }
});
