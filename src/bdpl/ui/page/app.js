"use strict";
{
const D = JSON.parse(document.getElementById("data").textContent);
const C = JSON.parse(document.getElementById("config").textContent);
const REPO = "https://github.com/cschrupp/diesel_pricing/tree/main/";

// ---------------------------------------------------------------- small helpers

// Everything that reaches the page goes in as text, never as markup.
function h(tag, props = {}, ...kids) {
  const [name, ...classes] = tag.split(".");
  const el = document.createElement(name || "div");
  if (classes.length) el.className = classes.join(" ");
  for (const [k, v] of Object.entries(props)) {
    if (v === undefined || v === null || v === false) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "css") for (const [p, x] of Object.entries(v)) el.style.setProperty(p, x);
    else if (k in el && k !== "list") el[k] = v;
    else el.setAttribute(k, v);
  }
  el.append(...kids.flat(9).filter(k => k !== null && k !== undefined && k !== false));
  return el;
}
const formats = {};
function num(x, d = 0) {
  if (x === null || x === undefined) return "—";
  formats[d] ??= new Intl.NumberFormat("es-BO", {minimumFractionDigits: d, maximumFractionDigits: d, useGrouping: "always"});
  return formats[d].format(x).replace("-", "−");
}
const pct = (x, d = 1) => x === null || x === undefined ? "—" : num(x * 100, d) + "%";
const signed = (x, d = 0) => (x > 0 ? "+" : "") + pct(x, d);
const bs = (x, d = 2) => "Bs " + num(x, d);
const millions = bn => "Bs " + num(bn * 1000) + " millones";
const day = iso => { const [y, m, d] = iso.split("-"); return `${+d}/${+m}/${y}`; };
const byId = (list, id) => list.find(x => x.id === id);
const records = t => t.rows.map(r => Object.fromEntries(t.columns.map((c, i) => [c, r[i]])));

const PLANNING = records(D.planning), UNSEEN = records(D.unseen);
const rows = (table, q) => table.filter(r => Object.entries(q).every(([k, v]) => r[k] === v));
const ownName = cap => `Tope propio de Bs ${num(cap, 2)} al mes, con válvula`;
const rule = id => byId(D.rules, id) ?? {id, name: "Tope propio, con válvula", short: "Tope propio", how: "", valve: true};
const [A, B] = D.proposals;
const NONE = "NO CRISIS";
const run = id => byId(D.sources, id).run_id;

// The colour follows the rule: the two proposals keep theirs in every view.
const DASH = ["", "", "7 4", "2 4"];
function colours(ids) {
  const out = {[A]: 0, [B]: 1};
  let free = 2;
  for (const id of ids) if (!(id in out)) out[id] = free++;
  return id => ({c: `var(--s${out[id] + 1})`, dash: DASH[out[id]]});
}
const COST = {c: "var(--soft)", dash: "6 4"};

const tag = (ok, yes, no) => h("span.tag." + (ok ? "ok" : "no"), {}, (ok ? "✓ " : "✕ ") + (ok ? yes : no));

// ---------------------------------------------------------------- tables: one model for the page, the CSV and the report

// table = {caption, head: [text], rows: [[cell]]}; cell = text, number-free, or {t: shown text, v: raw value, tag: true/false}
const shown = c => c !== null && typeof c === "object" ? c.t : c ?? "—";
const raw = c => c !== null && typeof c === "object" ? c.v : c;
const cell = (v, t) => ({v, t});
const verdict = (ok, yes, no) => ({v: ok, t: ok ? yes : no, tag: ok});
function table(t) {
  const put = c => c !== null && typeof c === "object" && "tag" in c ? tag(c.tag, c.t, c.t) : shown(c);
  return h("div.scroll", {tabIndex: 0, role: "region", ariaLabel: t.caption}, h("table", {}, h("caption", {}, t.caption),
    h("thead", {}, h("tr", {}, t.head.map(x => h("th", {scope: "col"}, x)))),
    h("tbody", {}, t.rows.map(r => h("tr", {}, r.map((c, i) => i ? h("td", {}, put(c)) : h("th", {scope: "row"}, put(c))))))));
}

// ---------------------------------------------------------------- downloads

const IDS = {panel: D.id};
function csv(head, body) {
  const q = x => { x = x === null || x === undefined ? "" : String(x); return /[",\n]/.test(x) ? `"${x.replaceAll('"', '""')}"` : x; };
  return [head, ...body].map(r => r.map(q).join(",")).join("\n") + "\n";
}
async function save(filename, text, type) {
  if (window.claude?.use) {  // inside a claude.ai page the browser's own download is blocked
    const downloads = await window.claude.use("downloads");
    if (!downloads) return say("Esta vista no permite descargas.");
    try { await downloads.save({filename, data: new Blob([text], {type})}); say(`${filename} guardado.`); } catch { say("La descarga no se completó."); }
    return;
  }
  const url = URL.createObjectURL(new Blob([text], {type}));
  const a = h("a", {href: url, download: filename});
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  say(`${filename} descargado.`);
}
const saveCsv = (name, head, body) => save(name + ".csv", "\ufeff" + csv(head, body), "text/csv");
const saveJson = (name, data) => save(name + ".json", JSON.stringify(data, null, 1) + "\n", "application/json");
let live;
const say = text => { live.textContent = text; };

// A report is the tables on screen, their origin and the warnings, as one HTML file.
function report(name, {title, origin, tables, notes = []}) {
  const e = x => String(x).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
  const one = t => `<h2>${e(t.caption)}</h2><table><tr>${t.head.map(x => `<th>${e(x)}</th>`).join("")}</tr>${t.rows.map(r => `<tr>${r.map(c => `<td>${e(shown(c))}</td>`).join("")}</tr>`).join("")}</table>`;
  const list = xs => `<ul>${xs.map(x => `<li>${e(x)}</li>`).join("")}</ul>`;
  save(name + ".html", `<!DOCTYPE html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>${e(title)}</title>
<style>body{font:16px/1.5 system-ui,sans-serif;max-width:960px;margin:32px auto;padding:0 16px}table{border-collapse:collapse;width:100%;font-size:14px}td,th{border:1px solid #bbb;padding:6px 8px;text-align:left}h2{font-size:18px;margin-top:28px}</style>
<h1>${e(title)}</h1><p>${e(origin)}</p><p>Panel ${e(D.id)}. Laboratorio de Precios del Diésel de Bolivia.</p>${tables.map(one).join("")}${notes.length ? list(notes) : ""}
<h2>Antes de usar estas cifras</h2>${list(D.caveats)}<h2>Lo que falta</h2>${list(D.gaps.map(g => `${g[0]}. ${g[1]}`))}</html>\n`, "text/html");
}
const actions = (...bs) => h("div.actions", {}, bs.map(([label, act, id]) => h("button", {type: "button", onclick: act, id}, label)));

// ---------------------------------------------------------------- charts

const NS = "http://www.w3.org/2000/svg";
const s = (tag, attrs, text) => { const el = document.createElementNS(NS, tag); for (const k in attrs) if (attrs[k] !== "") el.setAttribute(k, attrs[k]); if (text !== undefined) el.textContent = text; return el; };
function ticks(lo, hi) {
  const step0 = (hi - lo) / 4 || 1, p = 10 ** Math.floor(Math.log10(step0)), step = [1, 2, 5, 10].map(k => k * p).find(x => x >= step0);
  const out = [];
  for (let v = Math.floor(lo / step + 1e-9) * step; ; v += step) { out.push(+v.toFixed(9)); if (v >= hi - 1e-9) return out; }
}

// c = {title, sub, x: [values], xName, xText, series: [{name, y, c, dash, band}], fmt, zero, limit: {y, name}, shade: [[from, to]], height}
function chart(c) {
  const plot = h("div.plot"), box = h("figure", {}, h("figcaption", {}, h("strong", {}, c.title), c.sub));
  const legend = () => h("ul.legend", {}, c.series.map(q => h("li", {}, h("span.key" + (q.dash ? ".dash" : ""), {css: {"--c": q.c}}), q.name)));
  if (c.series.length > 1 && !c.bare) box.append(legend());
  const tip = h("div.tip", {hidden: true}), n = c.x.length;
  const svg = s("svg", {tabindex: 0, role: "img", "aria-label": `${c.title}. ${c.sub ?? ""} Use las flechas para leer cada valor.`});
  plot.append(svg, tip);
  box.append(plot, h("details", {}, h("summary", {}, "Ver los datos"), table({caption: c.title, head: [c.xName, ...c.series.map(q => q.name)], rows: c.x.map((x, i) => [c.xText(x), ...c.series.map(q => c.fmt(q.y[i]))])})));
  let at = -1, guide, px;
  const show = i => {
    at = i;
    guide.setAttribute("visibility", i < 0 ? "hidden" : "visible");
    tip.hidden = i < 0;
    if (i < 0) return;
    guide.setAttribute("x1", px(i)); guide.setAttribute("x2", px(i));
    tip.replaceChildren(h("div", {}, `${c.xName} ${c.xText(c.x[i])}`), ...c.series.map(q => h("div", {}, h("span.key" + (q.dash ? ".dash" : ""), {css: {"--c": q.c, "margin-right": 0}}), h("b", {}, c.fmt(q.y[i])), h("span.soft", {}, q.name))));
    const w = plot.clientWidth, tw = tip.offsetWidth;
    tip.style.left = Math.max(0, Math.min(w - tw, px(i) > w / 2 ? px(i) - tw - 12 : px(i) + 12)) + "px";
  };
  const draw = () => {
    const W = svg.clientWidth, H = c.height ?? 240;
    if (!W) return;
    const all = c.series.flatMap(q => [...q.y, ...(q.band ? [...q.band[0], ...q.band[1]] : [])]).concat(c.limit ? [c.limit.y] : []).filter(v => v !== null);
    const t = ticks(c.zero ? Math.min(0, ...all) : Math.min(...all), Math.max(...all, c.least ?? -Infinity)), lo = t[0], hi = t.at(-1);
    const left = 12 + Math.max(...t.map(v => c.fmt(v).length)) * 7, right = 12, top = 10, bottom = 34;
    const span = c.x.at(-1) - c.x[0], X = v => left + (v - c.x[0]) / span * (W - left - right), Y = v => top + (hi - v) / (hi - lo) * (H - top - bottom);
    px = i => X(c.x[i]);
    svg.setAttribute("height", H); svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    const parts = [];
    for (const [a, b] of c.shade ?? []) parts.push(s("rect", {x: X(a), y: top, width: Math.max(2, X(Math.min(b, c.x.at(-1))) - X(a)), height: H - top - bottom, fill: "var(--wash)"}));
    for (const v of t) parts.push(s("line", {x1: left, x2: W - right, y1: Y(v), y2: Y(v), stroke: v === 0 ? "var(--soft)" : "var(--line)"}), s("text", {x: left - 6, y: Y(v) + 4, "text-anchor": "end"}, c.fmt(v)));
    let last = -99;
    c.x.forEach((v, i) => { const show = c.every ? v % c.every === 0 : true; if (show && X(v) - last > 34) { last = X(v); parts.push(s("text", {x: X(v), y: H - 16, "text-anchor": "middle"}, c.xText(v))); } });
    parts.push(s("text", {x: (left + W - right) / 2, y: H - 2, "text-anchor": "middle"}, c.xAxis ?? c.xName));
    for (const q of c.series) if (q.band) parts.push(s("path", {d: "M" + q.band[1].map((v, i) => `${px(i)},${Y(v)}`).join("L") + "L" + q.band[0].map((v, i) => `${px(i)},${Y(v)}`).reverse().join("L") + "Z", fill: q.c, opacity: .12}));
    if (c.limit) parts.push(s("line", {x1: left, x2: W - right, y1: Y(c.limit.y), y2: Y(c.limit.y), stroke: "var(--soft)", "stroke-width": 1.5, "stroke-dasharray": "6 4"}), s("text", {x: W - right, y: Y(c.limit.y) - 5, "text-anchor": "end"}, c.limit.name));
    for (const q of [...c.series].reverse()) {
      parts.push(s("path", {d: "M" + q.y.map((v, i) => `${px(i)},${Y(v)}`).join("L"), fill: "none", stroke: q.c, "stroke-width": 2, "stroke-linejoin": "round", "stroke-dasharray": q.dash ?? ""}));
      if (c.dots) q.y.forEach((v, i) => parts.push(s("circle", {cx: px(i), cy: Y(v), r: 4, fill: q.c, stroke: "var(--bg)", "stroke-width": 2})));
    }
    guide = s("line", {y1: top, y2: H - bottom, stroke: "var(--ink)", visibility: "hidden"});
    svg.replaceChildren(...parts, guide);
  };
  const near = ev => { const x = ev.clientX - svg.getBoundingClientRect().left; let best = 0; for (let i = 1; i < n; i++) if (Math.abs(px(i) - x) < Math.abs(px(best) - x)) best = i; return best; };
  svg.addEventListener("pointermove", ev => px && show(near(ev)));
  svg.addEventListener("pointerleave", () => show(-1));
  svg.addEventListener("blur", () => show(-1));
  svg.addEventListener("keydown", ev => {
    const to = {ArrowRight: Math.min(n - 1, at + 1), ArrowLeft: Math.max(0, at - 1), Home: 0, End: n - 1, Escape: -1}[ev.key];
    if (to !== undefined) { ev.preventDefault(); show(to); }
  });
  new ResizeObserver(() => { draw(); }).observe(svg);
  return box;
}
// list = [[label, value, text, colour]]
function bars(list, max = Math.max(...list.map(r => r[1]))) {
  return h("div.bars", {}, list.map(([label, v, text, c]) => [h("div", {}, label), h("div.bar", {}, h("i", {css: {width: `calc((100% - 74px) * ${Math.max(v, 0) / max})`, ...(c ? {"--c": c} : {})}}), h("b", {}, text))]));
}

// ---------------------------------------------------------------- form pieces

let made = 0;
function field(label, input, hint) {
  input.id ||= "c" + ++made;
  const err = h("span.err", {id: input.id + "-err", role: "alert"});
  input.setAttribute("aria-describedby", err.id);
  return h("div.field", {}, h("label", {htmlFor: input.id}, label), input, hint && h("span.note", {}, hint), err);
}
const select = (id, options, value, onchange) => h("select", {id, onchange}, options.map(([v, t]) => Array.isArray(t) ? h("optgroup", {label: v}, t.map(([a, b]) => h("option", {value: a, selected: a === value}, b))) : h("option", {value: v, selected: v === value}, t)));
const number = (id, value, min, max, step = "any") => h("input", {id, type: "number", inputMode: "decimal", value, min, max, step});
function fault(input, text) {
  document.getElementById(input.id + "-err").textContent = text;
  if (text) input.setAttribute("aria-invalid", "true"); else input.removeAttribute("aria-invalid");
}
// Returns the number, or null after saying what is wrong. Nothing is corrected for the visitor.
function check(input, {whole = false, empty} = {}) {
  const t = input.value.trim(), x = Number(t), lo = +input.min, hi = +input.max;
  if (t === "" && !input.validity.badInput && empty !== undefined) { fault(input, ""); return empty; }
  const bad = t === "" || !Number.isFinite(x) ? "Escribe un número." : whole && !Number.isInteger(x) ? "Debe ser un número entero." : x < lo || x > hi ? `Debe estar entre ${num(lo, lo % 1 ? 2 : 0)} y ${num(hi, hi % 1 ? 2 : 0)}.` : "";
  fault(input, bad);
  return bad ? null : x;
}
function ruleChecks(ids, chosen, onchange, extra) {
  const note = h("span.err", {role: "alert"});
  return h("fieldset", {}, h("legend", {}, `Reglas para comparar (hasta ${C.max_rules})`), h("div.checks", {}, ids.map(id => h("label", {}, h("input", {type: "checkbox", id: "regla-" + (extra ?? "") + id, checked: chosen.includes(id), onchange: ev => {
    const now = ev.target.checked ? [...chosen, id] : chosen.filter(x => x !== id);
    if (!now.length || now.length > C.max_rules) { ev.target.checked = !ev.target.checked; note.textContent = now.length ? `Se comparan hasta ${C.max_rules} reglas. Quita una antes de añadir otra.` : "Deja al menos una regla."; return; }
    note.textContent = "";
    chosen.splice(0, chosen.length, ...now);
    onchange();
  }}), rule(id).name))), note);
}
const AMOUNTS = D.amounts.map(x => [String(x), millions(x)]);
const CASES = [["Casos del estudio", D.cases.map(c => ["c:" + c.id, c.name])], ["Crisis reales e hipotéticas", D.crises.filter(c => c.id !== NONE).map(c => ["u:" + c.id, c.name])]];
const caseName = v => byId(v[0] === "c" ? D.cases : D.crises, v.slice(2)).name;
const caseRows = v => rows(v[0] === "c" ? PLANNING : UNSEEN, {case: v.slice(2)});
const caseRun = v => v[0] === "c" ? "PLANNING" : "UNSEEN";
const origin = id => { const q = byId(D.sources, id); return `Resultado registrado: ${q.title.toLowerCase()}, corrida ${q.run_id}.`; };
const feasible = r => r.pays && r.supplies;
const why = r => feasible(r) ? "Cumple" : !r.pays && !r.supplies ? "No paga ni abastece" : r.pays ? "No abastece" : "No paga a tiempo";
const passed = (t, id, bn) => rows(t, {rule: id, fund_bn: bn}).filter(r => r.case !== NONE && feasible(r)).length;
const COUNT = {cases: D.cases.length, crises: D.crises.length - 1}, REAL = D.crises.filter(c => /^H\d/.test(c.id)).length;

// ---------------------------------------------------------------- views

const MONTHS = [...Array(37).keys()];
const eventShade = events => events.map(e => [e.start, e.start + e.lasts]);
function crisisCharts(series, cost, shade, sub) {
  const base = {x: MONTHS, xName: "Mes", xText: String, xAxis: "Meses desde el inicio", every: 6, shade};
  return [
    chart({...base, title: "Precio en el surtidor y costo", sub: "Bs por litro. " + sub, fmt: v => num(v, 1), series: [...series.map(q => ({...q, y: q.price, band: q.priceBand})), {name: "Costo del litro", y: cost, ...COST}], height: 300}),
    h("div.half", {},
      chart({...base, title: "Dinero en el fondo", sub: "Miles de millones de Bs", fmt: v => num(v, 1), zero: true, series: series.map(q => ({...q, y: q.fund})), height: 220}),
      chart({...base, title: "Diésel importado que no llega al surtidor", sub: "Parte de lo pedido cada mes. Si las líneas coinciden, se ve una sola.", fmt: v => pct(v, 0), zero: true, least: .1, series: series.map(q => ({...q, y: q.short})), height: 220})),
  ];
}
const recorded = (id, ids) => { const col = colours(ids); return ids.map(r => { const m = D.months[id][r]; return {name: rule(r).short, ...col(r), price: m.price, fund: m.fund_bn, short: m.imports_unserved}; }); };

function resumen() {
  const at = id => rows(PLANNING, {case: "ORDINARY", rule: id, fund_bn: D.shown_bn})[0];
  const both = f => D.proposals.map(id => f(at(id), id));
  const gulf = "H04 Gulf oil shock", col = colours([]);
  const t = {caption: `Las dos propuestas con un fondo de ${millions(D.shown_bn)}, en años normales salvo donde se indica`, head: ["", ...D.proposals.map(id => rule(id).short)], rows: [
    ["Alzas de más de Bs 1 en un mes, por año", ...both(r => cell(r.big_rises, num(r.big_rises, 1)))],
    ["Alza mensual más grande en tres años, caso típico", ...both(r => cell(r.largest_rise_p50, bs(r.largest_rise_p50)))],
    ["Precio promedio pagado", ...both(r => cell(r.average_price, bs(r.average_price)))],
    ["Error al planificar seis meses, ocho de cada diez planes", ...both(r => cell(r.plan6_p90, `${signed(r.plan6_p10)} a ${signed(r.plan6_p90)}`))],
    [`Casos del estudio que cumple, de ${COUNT.cases}`, ...both((r, id) => String(passed(PLANNING, id, D.shown_bn)))],
    [`Crisis que cumple, de ${COUNT.crises}`, ...both((r, id) => String(passed(UNSEEN, id, D.shown_bn)))],
    ["Precio 7 meses después de la guerra del Golfo (costo: " + bs(D.months[gulf][A].cost[27]) + ")", ...both((r, id) => cell(D.months[gulf][id].price[27], bs(D.months[gulf][id].price[27])))],
  ]};
  const total = D.cost.price;
  const worst = rows(UNSEEN, {rule: B, fund_bn: D.shown_bn}).sort((a, b) => b.unserved_share - a.unserved_share)[0], calm = rows(UNSEEN, {case: NONE, rule: B, fund_bn: D.shown_bn})[0];
  return [
    h("div.two", {},
      h("div", {}, h("h1", {tabIndex: -1}, "Un fondo hace el precio más previsible, pero no evita las crisis"),
        h("p.lead", {}, `El fondo recibe ${millions(D.shown_bn)} una sola vez. Paga la diferencia cuando el diésel sube de golpe y se recupera cuando baja.`),
        h("p", {}, "Hay dos reglas en estudio para fijar el precio cada mes. Ninguna está elegida ni recomendada."),
        h("ul", {}, D.proposals.map(id => h("li", {}, h("strong", {}, rule(id).short + ": "), rule(id).how))),
        h("p", {}, "Las dos llevan una válvula de seguridad: si al fondo le queda poco, el precio puede subir más rápido, con siete días de aviso.")),
      chart({title: "Una crisis como la guerra del Golfo de 1990", sub: "El diésel sube 66% por cinco meses. Precio típico, Bs por litro.", x: MONTHS, xName: "Mes", xText: String, xAxis: "Meses desde el inicio", every: 6, fmt: v => num(v, 0), height: 330,
        shade: eventShade(byId(D.crises, gulf).events), series: [...D.proposals.map(id => ({name: rule(id).short, y: D.months[gulf][id].price, ...col(id)})), {name: "Costo del litro", y: D.months[gulf][A].cost, ...COST}]})),
    h("h2", {}, "Las dos propuestas, lado a lado"), table(t),
    h("p.note", {}, `${origin("PLANNING")} Crisis: corrida ${run("UNSEEN")}, con las mismas reglas. “Cumple” quiere decir que el fondo paga a tiempo en más de 99% de los caminos simulados y que la regla deja casi el mismo diésel sin entregar que la mejor.`),
    actions(["Descargar informe", () => report("informe-propuestas", {title: "Dos reglas para el precio del diésel", origin: `${origin("PLANNING")} ${origin("UNSEEN")}`, tables: [t]}), "informe-resumen"]),
    h("div.half", {},
      h("div", {}, h("h2", {}, "Lo que el fondo no arregla"),
        h("p", {}, `Guarda bolivianos, y el diésel se paga en dólares. En la crisis más dura de las probadas (${byId(D.crises, worst.case).name.toLowerCase()}) queda sin entregar ${pct(worst.unserved_share, 0)} del diésel en tres años. Sin crisis es ${pct(calm.unserved_share, 0)}.`),
        h("p", {}, "Tampoco evita alzas grandes en una crisis grave: el fondo sobrevive porque el precio sube."), h("p", {}, h("a", {href: "#crisis"}, "Ver cada crisis mes a mes"))),
      h("div", {}, h("h2", {}, `De qué se compone el precio de ${bs(total)}`), h("p.note", {}, `Bs por litro, desglose informado por el Gobierno el ${day(D.cost.date)}. No es el precio de hoy. No incluye el IEHD.`),
        bars([...D.cost.lines.map(l => [l.name, l.bob, num(l.bob, 2)]), ["IVA", D.cost.vat, num(D.cost.vat, 2)]]),
        h("p.note", {}, `Cálculo propio con una referencia aproximada (diésel del Golfo de EE. UU., agosto de 2026): ${bs(D.cost.proxy_price)}. No reproduce el cálculo oficial de la ANH, porque faltan sus datos.`))),
    h("h2", {}, "Antes de usar estas cifras"), h("ul", {}, D.caveats.map(x => h("li", {}, x))),
  ];
}

const pick = {case: "c:ORDINARY", fund: D.shown_bn, rules: [...D.proposals]};
const RAW = ["case", "rule", "fund_bn", "broken_share", "broken_high", "unserved_share", "big_rises", "largest_rise_p50", "average_price", "end_position_p50", "pays", "supplies"];
function comparar() {
  const out = h("div", {ariaLive: "polite"});
  const draw = () => {
    const here = caseRows(pick.case), now = pick.rules.map(id => here.find(r => r.rule === id && r.fund_bn === pick.fund)), col = colours(pick.rules);
    const line = (name, f) => [name, ...now.map(f)];
    const t = {caption: `${caseName(pick.case)}, fondo de ${millions(pick.fund)}`, head: ["", ...pick.rules.map(id => rule(id).short)], rows: [
      line("Resultado", r => verdict(feasible(r), why(r), why(r))),
      line("Caminos en que el fondo no paga a tiempo", r => cell(r.broken_share, pct(r.broken_share, 2))),
      line("Diésel no entregado", r => cell(r.unserved_share, pct(r.unserved_share))),
      line("Alzas de más de Bs 1 en un mes, por año", r => cell(r.big_rises, num(r.big_rises, 2))),
      line("Alza mensual más grande, caso típico", r => cell(r.largest_rise_p50, bs(r.largest_rise_p50))),
      line("Precio promedio pagado", r => cell(r.average_price, bs(r.average_price))),
      line("Fondo al final de tres años, caso típico", r => cell(r.end_position_p50, millions(r.end_position_p50 / 1e9))),
    ]};
    const all = {caption: `Las ${D.rules.length} reglas con ${millions(pick.fund)}: todas las probadas, también las que fallan`, head: ["Regla", "En este caso", "No paga a tiempo", "Diésel no entregado", `Casos que cumple, de ${COUNT.cases}`, `Crisis que cumple, de ${COUNT.crises}`],
      rows: D.rules.map(q => { const r = here.find(r => r.rule === q.id && r.fund_bn === pick.fund); return [q.name, verdict(feasible(r), why(r), why(r)), cell(r.broken_share, pct(r.broken_share, 2)), cell(r.unserved_share, pct(r.unserved_share)), String(passed(PLANNING, q.id, pick.fund)), String(passed(UNSEEN, q.id, pick.fund))]; })};
    const good = all.rows.filter(r => r[1].tag).length;
    const by = (title, sub, k, fmt, more) => chart({title, sub, x: D.amounts, xName: "Fondo", xText: v => num(v, v % 1 ? 1 : 0), xAxis: "Fondo inicial, miles de millones de Bs", fmt, dots: true, bare: true, height: 220, ...more,
      series: pick.rules.map(id => ({name: rule(id).short, ...col(id), y: D.amounts.map(a => here.find(r => r.rule === id && r.fund_bn === a)[k])}))});
    out.replaceChildren(
      !good ? h("div.box.no", {role: "note"}, h("strong", {}, "Ninguna regla cumple los dos límites en este caso con este fondo.")) : h("p", {}, h("strong", {}, `${good} de ${D.rules.length} reglas`), " cumplen los dos límites en este caso con este fondo."),
      table(t),
      h("h2", {}, "Qué cambia con un fondo más grande"),
      h("ul.legend", {}, pick.rules.map(id => h("li", {}, h("span.key" + (col(id).dash ? ".dash" : ""), {css: {"--c": col(id).c}}), rule(id).short))),
      h("div.three", {}, by("Alzas bruscas", "De más de Bs 1 en un mes, por año", "big_rises", v => num(v, 1), {zero: true}), by("Precio promedio", "Bs por litro", "average_price", v => num(v, 1)),
        by("Diésel no entregado", "Parte de lo pedido. Si coinciden, se ve una línea.", "unserved_share", v => pct(v, 0), {zero: true})),
      h("h2", {}, "Todas las reglas"), table(all),
      h("p.note", {}, `${origin(caseRun(pick.case))} Límites: el fondo no paga a tiempo en menos de ${pct(D.limits.broken_share_max, 0)} de los caminos, con 95% de confianza, y el diésel no entregado supera al de la mejor regla en no más de ${num(D.limits.extra_unserved_max * 100, 1)} puntos. El orden de la lista no es una recomendación.`),
      actions(["Descargar tabla (CSV)", () => saveCsv("comparacion", ["panel", "corrida", ...RAW], here.map(r => [D.id, run(caseRun(pick.case)), ...RAW.map(k => r[k])])), "csv-comparar"],
        ["Descargar informe", () => report("informe-comparacion", {title: `Comparación de reglas: ${caseName(pick.case)}`, origin: origin(caseRun(pick.case)), tables: [t, all]}), "informe-comparar"]));
  };
  draw();
  return [h("h1", {tabIndex: -1}, "Comparar reglas"), h("p.lead", {}, "Todas las reglas enfrentan los mismos 5.000 caminos de precios. Elige un caso, el tamaño del fondo y hasta cuatro reglas."),
    h("div.controls", {}, field("Caso", select("caso", CASES, pick.case, ev => { pick.case = ev.target.value; draw(); })), field("Fondo inicial", select("fondo", AMOUNTS, String(pick.fund), ev => { pick.fund = +ev.target.value; draw(); })),
      ruleChecks(D.rules.map(r => r.id), pick.rules, draw)), out];
}

let crisisNow = "H01 1973 oil embargo";
const time = d => d >= 60 ? `${num(d / 30.44)} meses` : `${num(d)} días`;
function crisis() {
  const out = h("div", {ariaLive: "polite"}), ids = [...D.proposals, "CAP_060_SAFE"];
  const find = (id, r) => rows(UNSEEN, {case: id, rule: r, fund_bn: D.shown_bn})[0];
  const all = {caption: `Las ${COUNT.crises} crisis con un fondo de ${millions(D.shown_bn)}`, head: ["Crisis", ...D.proposals.flatMap(r => [rule(r).short, "Precio más alto", "No entregado"])],
    rows: D.crises.map(c => [c.name, ...D.proposals.flatMap(r => { const q = find(c.id, r); return [verdict(feasible(q), why(q), why(q)), cell(q.peak_price, bs(q.peak_price, 0)), cell(q.unserved_share, pct(q.unserved_share, 0))]; })])};
  const draw = () => {
    const c = byId(D.crises, crisisNow), series = recorded(c.id, D.proposals);
    const t = {caption: `${c.name}: qué pasa con cada regla`, head: ["", ...ids.map(r => rule(r).short)], rows: [
      ["Resultado", ...ids.map(r => { const q = find(c.id, r); return verdict(feasible(q), why(q), why(q)); })],
      ["Caminos en que el fondo no paga a tiempo", ...ids.map(r => { const q = find(c.id, r); return cell(q.broken_share, pct(q.broken_share, 2)); })],
      ["Primer pago atrasado, si falla", ...ids.map(r => { const q = find(c.id, r); return q.first_missed_month === null ? "Nunca falla" : cell(q.first_missed_month, `mes ${num(q.first_missed_month)}`); })],
      ["Tiempo con deuda, si falla", ...ids.map(r => { const q = find(c.id, r); return q.missed_days === null ? "—" : cell(q.missed_days, time(q.missed_days)); })],
      ["Lo más que debe, si falla", ...ids.map(r => { const q = find(c.id, r); return q.owed_most === null ? "—" : cell(q.owed_most, millions(q.owed_most / 1e9)); })],
      ["Sigue debiendo a los tres años", ...ids.map(r => { const q = find(c.id, r); return cell(q.owing_at_the_end, pct(q.owing_at_the_end, 2)); })],
      ["Precio más alto, caso típico", ...ids.map(r => { const q = find(c.id, r); return cell(q.peak_price, bs(q.peak_price)); })],
      ["Diésel no entregado en tres años", ...ids.map(r => { const q = find(c.id, r); return cell(q.unserved_share, pct(q.unserved_share)); })],
    ]};
    const lost = c.events.some(e => e.lost > 0);
    out.replaceChildren(h("p.lead", {}, c.what), ...(lost ? [h("div.box", {}, "El simulador repone la carga perdida cinco días después. En la realidad este cierre dolería más: sin reposición, faltarían entre 1 y 2 puntos más de diésel.")] : []),
      ...crisisCharts(series, D.months[c.id][A].cost, eventShade(c.events), "Mitad de los casos por encima y mitad por debajo; la franja marca la crisis."),
      table(t),
      actions(["Descargar mes a mes (CSV)", () => saveCsv("crisis-mes-a-mes", ["panel", "corrida", "crisis", "regla", "mes", "precio_bs", "costo_bs", "fondo_miles_de_millones_bs", "importado_no_entregado"], ids.flatMap(r => MONTHS.map(m => { const q = D.months[c.id][r]; return [D.id, run("UNSEEN"), c.id, r, m, q.price[m], q.cost[m], q.fund_bn[m], q.imports_unserved[m]]; }))), "csv-crisis"],
        ["Descargar informe", () => report("informe-crisis", {title: `Crisis: ${c.name}`, origin: `${origin("UNSEEN")} ${c.what}`, tables: [t, all]}), "informe-crisis"]));
  };
  draw();
  const word = {ORDINARY: "Años normales", WAR_AND_DOLLARS: "Guerra y escasez de dólares"};
  const breaks = {caption: `Sin válvula, el fondo de ${millions(3)} falla a menudo`, head: ["Regla y caso", "Falla en", "Mes típico", "Llega a deber", "Meses con deuda", "Días extra sin diésel"],
    rows: D.breaks.map(b => [`${b.rule === "CAP_100_SAFE" ? "Tope Bs 1, con válvula" : rule(b.rule).short}. ${word[b.case]}`, cell(b.share, pct(b.share, b.share < .01 ? 2 : 0)), cell(b.month_p50, num(b.month_p50)), cell(b.peak_arrears_p50, millions(b.peak_arrears_p50 / 1e9)), cell(b.months_owing_p50, num(b.months_owing_p50)), cell(b.extra_days_without_fuel_mean, num(Math.abs(b.extra_days_without_fuel_mean)))])};
  return [h("h1", {tabIndex: -1}, "Quince crisis, mes a mes"), h("p.lead", {}, `${REAL} crisis se inspiran en hechos reales y ${COUNT.crises - REAL} son hipotéticas. Las reglas quedaron fijadas antes de probarlas y no se cambiaron después.`),
    h("div.controls", {}, field("Crisis", select("crisis-elegida", D.crises.map(c => [c.id, c.name]), crisisNow, ev => { crisisNow = ev.target.value; draw(); }))), out,
    h("h2", {}, "Las quince crisis"), h("p", {}, `Ninguna de las dos las cumple todas. Más dinero no lo arregla: con ${millions(6)} cumplen ${passed(UNSEEN, A, 6)} y ${passed(UNSEEN, B, 6)}, porque el precio se mantiene bajo más tiempo y se gastan más dólares.`), table(all), h("p.note", {}, origin("UNSEEN")),
    h("h2", {}, "Cuándo falla el fondo y qué pasa después"),
    h("p", {}, "Con la válvula, falla en pocos casos: cuando el costo salta en un solo mes y el precio tarda siete días en seguirlo. Hasta entonces el fondo paga la diferencia. Casi siempre termina de pagar en semanas o en pocos meses."),
    h("p", {}, "Sin válvula, la deuda dura más de un año, los proveedores dejan de despachar y los surtidores se quedan sin diésel."),
    table(breaks), h("p.note", {}, `${origin("S11")} Los días extra son promedios de los caminos en que el fondo falla.`)];
}

const plan = {case: "ORDINARY", fund: D.shown_bn, price: 18.86, litres: 10000};
function planificar() {
  const out = h("div", {ariaLive: "polite"});
  const price = number("precio-plan", plan.price, 5, 100), litres = number("litros", plan.litres, 1, 100000000);
  const draw = () => {
    const p = check(price), l = check(litres);
    if (p === null || l === null) return out.replaceChildren(h("div.box.no", {}, "Corrige los datos marcados para ver el presupuesto."));
    plan.price = p; plan.litres = l;
    const col = colours([]), now = D.proposals.map(id => rows(PLANNING, {case: plan.case, rule: id, fund_bn: plan.fund})[0]);
    const lo = p * (1 + Math.min(...now.map(r => r.plan12_p10), 0)), hi = p * (1 + Math.max(...now.map(r => r.plan12_p90), 0)), X = v => 4 + (v - lo) / (hi - lo) * 92;
    const t = {caption: `Presupuesto para ${num(l)} litros, si el plan prevé ${bs(p)} por litro`, head: ["Plazo y regla", "Precio, ocho de cada diez casos", "Presupuesto", "Planes que se quedan cortos por más de 10%"],
      rows: [3, 6, 12].flatMap(m => now.map(r => { const a = p * (1 + r[`plan${m}_p10`]), b = p * (1 + r[`plan${m}_p90`]); return [`${m} meses. ${rule(r.rule).short}`, `${bs(a)} a ${num(b, 2)}`, `${bs(a * l, 0)} a ${num(b * l)}`, cell(r[`plan${m}_over_10`], pct(r[`plan${m}_over_10`], 0))]; }))};
    out.replaceChildren(
      h("div.three", {}, [3, 6, 12].map(m => h("div", {}, h("h3", {}, `${m} meses`), now.map(r => { const a = p * (1 + r[`plan${m}_p10`]), b = p * (1 + r[`plan${m}_p90`]); return h("div", {}, h("div", {}, h("span.key", {css: {"--c": col(r.rule).c}}), rule(r.rule).short),
        h("div.range", {role: "img", ariaLabel: `${rule(r.rule).short}, ${m} meses: de ${bs(a)} a ${bs(b)}`}, h("i", {css: {"--c": col(r.rule).c, left: X(a) + "%", width: X(b) - X(a) + "%"}}), h("u", {css: {left: X(p) + "%"}}), h("span", {css: {left: Math.max(X(a), 8) + "%"}}, num(a, 1)), h("span", {css: {left: Math.min(X(b), 92) + "%"}}, num(b, 1)))); })))),
      h("p.note", {}, "Bs por litro, promedio pagado durante el plazo. La barra cubre ocho de cada diez casos; la línea vertical es el precio del plan."),
      table(t),
      h("p.note", {}, `${origin("PLANNING")} Caso: ${byId(D.cases, plan.case).name.toLowerCase()}. Fondo: ${millions(plan.fund)}.`),
      actions(["Descargar informe", () => report("informe-planificacion", {title: "Presupuesto de diésel", origin: `${origin("PLANNING")} Caso: ${byId(D.cases, plan.case).name}. Fondo: ${millions(plan.fund)}.`, tables: [t], notes: ["El rango supone que el precio del plan se calculó con el costo publicado y el tamaño del fondo, no con el precio de hoy."]}), "informe-plan"]));
  };
  price.oninput = litres.oninput = draw;
  queueMicrotask(draw);
  return [h("h1", {tabIndex: -1}, "Planificar una compra de diésel"), h("p.lead", {}, "Para quien fija hoy el costo de una cosecha, un viaje o una obra: cuánto puede alejarse el precio de lo previsto."),
    h("form", {onsubmit: ev => ev.preventDefault()}, field("Precio que prevé el plan (Bs por litro)", price), field("Litros que comprará", litres),
      field("Caso", select("caso-plan", D.cases.map(c => [c.id, c.name]), plan.case, ev => { plan.case = ev.target.value; draw(); })), field("Fondo inicial", select("fondo-plan", AMOUNTS, String(plan.fund), ev => { plan.fund = +ev.target.value; draw(); }))), out,
    h("h2", {}, "Cómo leerlo"), h("ul", {}, h("li", {}, "El precio del plan debe salir del costo publicado y del estado del fondo, no del precio de hoy. Suponer que el precio de hoy se mantiene da errores mayores."),
      h("li", {}, "La regla ayuda a tres y seis meses. A un año casi no hay diferencia, porque el costo mismo ya cambió."), h("li", {}, "Los rangos salen del modelo. No son una garantía ni un pronóstico."))];
}

const FIELDS = [["diesel", "Precio del diésel, %"], ["crude", "Precio del petróleo, %"], ["freight", "Flete y prima, %"], ["fx", "Dólar, %"], ["outflow", "Dólares que salen, millones al mes"], ["need", "Necesidad de diésel, %"], ["neighbour", "Precio en países vecinos, %"], ["lost", "Cargas perdidas, %"], ["delay", "Demora de las cargas, días"]];
const STAYS = [["0", "Vuelve a lo normal"], ["0.5", "Queda la mitad"], ["1", "Queda todo"]];
const BLANK = {start: 4, lasts: 6, stays: 0, fx_stays: 0};
const ask = {fund_bn: D.shown_bn, levy_max: .25, own_cap: .8, rules: [...D.proposals], events: byId(D.crises, "H04 Gulf oil shock").events.map(e => ({...e}))};
let result = null;
function escenario() {
  const out = h("div", {}), events = h("div"), form = {}, problems = h("div", {role: "alert"});
  const drawEvents = () => {
    form.events = ask.events.map((e, i) => {
      const f = {start: number(`e${i}-start`, e.start, ...C.limits.start, 1), lasts: number(`e${i}-lasts`, e.lasts, ...C.limits.lasts, 1), stays: select(`e${i}-stays`, STAYS, String(e.stays ?? 0)), fx_stays: select(`e${i}-fx_stays`, STAYS, String(e.fx_stays ?? 0))};
      for (const [k] of FIELDS) f[k] = number(`e${i}-${k}`, e[k] || "", ...C.limits[k]);
      return f;
    });
    events.replaceChildren(...form.events.map((f, i) => h("fieldset.event", {}, h("legend", {}, `Evento ${i + 1}`), h("div.grid", {},
      field("Empieza en el mes", f.start), field("Dura (meses)", f.lasts), FIELDS.map(([k, t]) => field(t, f[k])), field("Precios mundiales después", f.stays), field("Dólar después", f.fx_stays)),
      actions(["Quitar evento", () => { ask.events = keep(); ask.events.splice(i, 1); drawEvents(); }, `quitar-${i}`]))),
      actions(...(ask.events.length < C.max_events ? [["Añadir evento", () => { ask.events = [...keep(), {...BLANK}]; drawEvents(); }, "anadir"]] : [])));
  };
  const keep = () => form.events.map(f => Object.fromEntries(Object.entries(f).map(([k, el]) => [k, el.value === "" ? 0 : +el.value])));
  // The scenario, or null after marking every wrong field.
  const read = () => {
    let good = true;
    const need = v => { if (v === null) good = false; return v; };
    problems.replaceChildren();
    const s = {schema_version: 1, fund_bn: need(check(form.fund)), rules: [...ask.rules], levy_max: need(check(form.levy)), events: form.events.map(f => ({start: need(check(f.start, {whole: true})), lasts: need(check(f.lasts, {whole: true})), stays: +f.stays.value, fx_stays: +f.fx_stays.value,
      ...Object.fromEntries(FIELDS.map(([k]) => [k, need(check(f[k], {empty: 0}))]))}))};
    if (ask.rules.includes(C.own_cap)) s.own_cap = need(check(form.cap)); else fault(form.cap, "");
    const idle = s.events.findIndex(e => FIELDS.every(([k]) => !e[k]));
    if (good && idle >= 0) { good = false; tell([{message: `El evento ${idle + 1} no cambia nada. Escribe al menos un cambio o quítalo.`}]); }
    if (!good) { document.querySelector("#form-escenario [aria-invalid]")?.focus(); return null; }
    ask.fund_bn = s.fund_bn; ask.levy_max = s.levy_max; ask.own_cap = s.own_cap ?? ask.own_cap; ask.events = s.events;
    return s;
  };
  const tell = list => problems.replaceChildren(h("div.box.no", {}, h("strong", {}, "No se puede calcular. "), list.map(p => p.message).join(" ")));
  const button = h("button.main", {type: "submit", id: "calcular", disabled: !C.live}, "Calcular");
  const go = async ev => {
    ev.preventDefault();
    if (!C.live) return;
    const s = read();
    result = null;
    out.replaceChildren();  // never leave an old result beside a refused or new request
    if (!s) return;
    button.disabled = true;
    out.replaceChildren(h("p", {role: "status"}, `Calculando 5.000 caminos para ${s.rules.length} ${s.rules.length === 1 ? "regla" : "reglas"}. Tarda unos segundos.`));
    try {
      const r = await fetch(C.api, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(s)}), got = await r.json();
      out.replaceChildren();
      if (r.ok) { result = got; show(); } else tell(got.problems.map(p => ({message: (p.field ? p.field + ": " : "") + p.message + "."})));
    } catch {
      out.replaceChildren();
      tell([{message: "El programa local no responde. Revisa que siga abierto y vuelve a intentar."}]);
    }
    button.disabled = false;
  };
  const show = () => {
    const r = result, ids = r.rows.map(q => q.rule), col = colours(ids), name = id => id === C.own_cap ? `Tope propio ${num(r.scenario.own_cap, 2)}` : rule(id).short, best = Math.min(...r.rows.map(q => q.unserved_share));
    const line = (label, f) => [label, ...r.rows.map(f)];
    const t = {caption: `Tu escenario, fondo de ${millions(r.scenario.fund_bn)}`, head: ["", ...ids.map(name)], rows: [
      line("¿El fondo paga a tiempo?", q => verdict(q.pays, "Paga", "No paga a tiempo")),
      line("Caminos en que no paga a tiempo", q => cell(q.broken.share, pct(q.broken.share, 2))),
      line("Primer pago atrasado, si falla", q => q.first_missed_month === null ? "Nunca falla" : cell(q.first_missed_month, `mes ${num(q.first_missed_month)}`)),
      line("Tiempo con deuda, si falla", q => q.missed_days === null ? "—" : cell(q.missed_days, time(q.missed_days))),
      line("Diésel no entregado", q => cell(q.unserved_share, pct(q.unserved_share))),
      ...(ids.length > 1 ? [line("Puntos más que la mejor de estas reglas", q => cell(q.unserved_share - best, num((q.unserved_share - best) * 100, 1)))] : []),
      line("Alzas de más de Bs 1 en un mes, por año", q => cell(q.big_rises, num(q.big_rises, 2))),
      line("Precio más alto, caso típico", q => cell(q.peak_price, bs(q.peak_price))),
      line("Precio promedio pagado", q => cell(q.average_price, bs(q.average_price))),
      line("Fondo al final, caso típico", q => cell(q.end_position_p50, millions(q.end_position_p50 / 1e9))),
      ...[3, 6, 12].map((m, i) => line(`Error al planificar ${m} meses, ocho de cada diez planes`, q => cell(q.planning[i].p90, `${signed(q.planning[i].p10)} a ${signed(q.planning[i].p90)}`))),
    ]};
    out.replaceChildren(h("h2", {id: "resultado", tabIndex: -1}, "Resultado de tu escenario"),
      h("p", {}, h("span.tag.mid", {}, "Exploratorio"), " ", h("span", {id: "corrida"}, `Corrida ${r.run_id}`), `, con el simulador fijado ${r.locked_run_id}. No forma parte de la evidencia registrada.`),
      ...crisisCharts(r.rows.map(q => ({name: name(q.rule), ...col(q.rule), price: q.months.price.p50, priceBand: [q.months.price.p10, q.months.price.p90], fund: q.months.fund_bn.p50, short: q.months.imports_unserved})), r.rows[0].months.cost.p50, eventShade(r.scenario.events), "Línea: caso típico. Franja de color: ocho de cada diez casos."),
      table(t),
      h("p.note", {}, "No se dice si la regla “abastece”: esa prueba compara las catorce reglas y los siete fondos, y aquí solo están las que elegiste."),
      actions(["Descargar escenario (JSON)", () => saveJson(`escenario-${r.run_id}`, r.scenario), "json-escenario"], ["Descargar resultado (JSON)", () => saveJson(`resultado-${r.run_id}`, r), "json-resultado"],
        ["Descargar mes a mes (CSV)", () => saveCsv(`escenario-${r.run_id}`, ["corrida", "simulador", "regla", "mes", "precio_p10", "precio_p50", "precio_p90", "costo_p50", "fondo_p10", "fondo_p50", "fondo_p90", "importado_no_entregado"],
          r.rows.flatMap(q => MONTHS.map(m => { const x = q.months; return [r.run_id, r.locked_run_id, q.rule, m, x.price.p10[m], x.price.p50[m], x.price.p90[m], x.cost.p50[m], x.fund_bn.p10[m], x.fund_bn.p50[m], x.fund_bn.p90[m], x.imports_unserved[m]]; }))), "csv-escenario"],
        ["Descargar informe", () => report(`informe-${r.run_id}`, {title: "Escenario exploratorio", origin: `Corrida ${r.run_id}, con el simulador fijado ${r.locked_run_id}. Exploratorio: no forma parte de la evidencia registrada.`, tables: [t], notes: ["Escenario: " + JSON.stringify(r.scenario)]}), "informe-escenario"]));
    document.getElementById("resultado")?.focus();
  };
  form.fund = number("fondo-propio", ask.fund_bn, .5, 6); form.levy = number("aporte", ask.levy_max, 0, 1); form.cap = number("tope-propio", ask.own_cap, .1, 5);
  drawEvents();
  if (result) queueMicrotask(show);
  const preset = select("ejemplo", D.crises.map(c => [c.id, c.name]), "H04 Gulf oil shock", ev => { ask.events = byId(D.crises, ev.target.value).events.map(e => ({...e})); drawEvents(); });
  return [h("h1", {tabIndex: -1}, "Probar un escenario"), h("p.lead", {}, "Arma tu propia crisis y mira qué hace cada regla. Los caminos de precios y el simulador son los mismos de los resultados registrados."),
    !C.live && h("div.box", {id: "solo-lectura"}, h("strong", {}, "Esta copia es de solo lectura. "), "Puedes armar el escenario y descargarlo, pero no calcularlo aquí. Para calcular hace falta el programa local: ", h("code", {}, "uv run python -m bdpl ui serve"), ". Las quince crisis ya calculadas están en ", h("a", {href: "#crisis"}, "Crisis"), "."),
    h("form", {id: "form-escenario", noValidate: true, onsubmit: go}, field("Empezar desde", preset, "Copia los eventos de una crisis registrada"), field("Fondo inicial, miles de millones de Bs", form.fund, "Entre 0,5 y 6"), field("Aporte máximo al fondo, Bs por litro", form.levy, "Entre 0 y 1; registrado: 0,25"),
      field("Tope propio, Bs por litro al mes", form.cap, "Solo si eliges la regla de tope propio"), ruleChecks([...D.rules.map(r => r.id), C.own_cap], ask.rules, () => {}, "e-"), h("fieldset", {}, h("legend", {}, `Eventos (hasta ${C.max_events})`), events), problems,
      h("div.actions", {}, button, h("button", {type: "button", id: "bajar-escenario", onclick: () => { const s = read(); if (s) saveJson("escenario", s); }}, "Descargar este escenario"))), out];
}

function estudios() {
  const S = D.studies, N = D.names;
  const block = (id, title, text, ...rest) => h("section", {css: {"margin-top": "40px"}}, h("h2", {}, title), h("p", {}, text), ...rest, h("p.note", {}, origin(id)));
  const geo = {caption: "Litros no entregados, promedio, según el evento", head: ["Regla", ...Object.values(N.event)], rows: Object.keys(N.controller).map(c => [N.controller[c], ...Object.keys(N.event).map(e => { const v = S.geo.find(x => x.event === e && x.rule === c).unserved; return cell(v, pct(v, 0)); })])};
  const fc = {caption: "Suponer que el precio no cambia: cuánto se equivoca", head: ["Plazo", "Error promedio, USD por litro", "El rango de 80% acertó"], rows: S.forecast.map(f => [`${f.months} ${f.months === 1 ? "mes" : "meses"}`, cell(f.miss_usd, num(f.miss_usd, 3)), cell(f.coverage_80, pct(f.coverage_80, 0))])};
  const hg = {caption: "El mismo dinero, USD 128 millones, usado de varias formas (traspaso mensual)", head: ["Uso", "El fondo no paga a tiempo", "Litros no entregados"], rows: S.hedge.map(x => [N.hedge[x.use], cell(x.missed, pct(x.missed, 0)), cell(x.unserved, pct(x.unserved))])};
  const buy = {caption: "Formas de comprar, con ofertas inventadas", head: ["Opción", "Cambio en el costo, Bs por litro sin IVA", "No entregado, años normales", "No entregado, guerra y escasez de dólares"], rows: S.purchases.map(x => [N.purchase[x.option], cell(x.cost, (x.cost > 0 ? "+" : "") + num(x.cost, 2)), cell(x.ordinary, pct(x.ordinary)), cell(x.both, pct(x.both, 0))])};
  const help = {caption: "De cada Bs 100 gastados, cuánto llega a personas vulnerables", head: ["Medida", "Caso medio", "Rango"], rows: S.support.map(x => [N.support[x.instrument], cell(x.middle, "Bs " + num(x.middle * 100)), `${num(x.low * 100)} a ${num(x.high * 100)}`])};
  const vat = S.vat.map(v => num(v.cut, 2));
  return [h("h1", {tabIndex: -1}, "Otros estudios"), h("div.box", {}, h("strong", {}, "No compares estas cifras con las de las demás secciones. "), "Estos estudios son anteriores. Usan otro simulador, otro fondo y otra demanda. Sirven para comparar opciones dentro de cada tabla."),
    block("S08-GEO", "Guerra y escasez de dólares", "Las dos juntas dañan más que la suma de cada una: la guerra encarece el diésel y gasta los dólares que ya faltan. Se supone que el evento ocurre; no se le asigna probabilidad.", table(geo)),
    block("S10", "Comprar distinto", "Bajar unos centavos el costo casi no mejora el abastecimiento en una crisis. Tener más diésel en tanques es lo que más ayuda, y cuesta.", table(buy)),
    block("S10", "Impuestos y apoyo", `Quitar el IVA un año baja el precio hasta en Bs ${vat[0]} por litro, o solo Bs ${vat.at(-1)} si se pierde el IVA pagado en frontera. Cuando vuelve, el precio sube de golpe hasta ${pct(S.vat[0].rise_when_it_ends, 0)}. Los grupos y sus consumos son inventados, así que el orden de la tabla no es seguro.`, table(help)),
    block("S09", "Coberturas y dólares apartados", "Con precios de cobertura hipotéticos, ninguna cobertura fue mejor en todo que guardar el mismo dinero. Apartar dólares resultó lo más estable para que el fondo pague.", table(hg)),
    block("S07", "Pronosticar el diésel", "Ningún modelo probado superó de forma clara a suponer que el precio de mañana será el de hoy. La serie es una aproximación: el diésel del Golfo de EE. UU., con datos revisados después.", table(fc))];
}

function evidencia() {
  const status = {caption: "Datos y su estado", head: ["Serie", "Tipo", "Datos", "Período"], rows: D.data.map(q => [D.names.series[q.id], q.observations ? {v: q.evidence_class, t: q.evidence_class === "PROXY" ? "Aproximación" : "Observación"} : verdict(false, "", "No está en el repositorio"), num(q.observations), q.first ? `${day(q.first)} a ${day(q.last)}` : "—"])};
  const src = {caption: "Corridas que alimentan este panel", head: ["Estudio", "Corrida", "Huella del archivo (SHA-256)"], rows: D.sources.map(q => [q.title, q.run_id, q.sha256.slice(0, 16) + "…"])};
  const flat = (t, name, id) => [`${name} (CSV)`, () => saveCsv(id, ["panel", "corrida", ...t.columns], t.rows.map(r => [D.id, run(id === "resultados-casos" ? "PLANNING" : "UNSEEN"), ...r])), "csv-" + id];
  return [h("h1", {tabIndex: -1}, "Evidencia y descargas"), h("p.lead", {}, "Cada cifra del panel sale de una corrida guardada en el repositorio público. El panel comprueba las huellas de los archivos antes de abrir."),
    h("h2", {}, "Descargar"), actions(flat(D.planning, "Todas las reglas y casos", "resultados-casos"), flat(D.unseen, "Todas las reglas y crisis", "resultados-crisis"), ["Todo el contenido del panel (JSON)", () => saveJson(`panel-${D.id}`, D), "json-panel"]),
    table(src), h("ul", {}, D.sources.map(q => h("li", {}, h("a", {href: REPO + q.path, rel: "noopener"}, q.title)))),
    h("h2", {}, "Datos usados"), table(status), h("p", {}, "La réplica exacta del precio oficial y la de la propuesta de Chávez están bloqueadas: faltan datos y textos legales. Por eso todo precio de este panel es un escenario."),
    h("h2", {}, "Lo que falta para poder publicar"), h("dl", {}, D.gaps.map(([a, b]) => [h("dt", {}, a), h("dd", {}, b)])),
    h("h2", {}, "Supuestos principales"), h("ul", {}, h("li", {}, `El país necesita ${num(D.setting.need_l_per_day / 1e6, 1)} millones de litros al día y produce ${num(D.setting.home_l_per_day / 1e6, 1)}.`), h("li", {}, `Los proveedores dan crédito por USD ${num(D.setting.credit_limit_usd / 1e6)} millones a ${D.setting.credit_term_days} días.`), h("li", {}, `Hay ${D.setting.stock_days} días de reserva en tanques.`), h("li", {}, `${num(D.paths)} caminos de 36 meses, semilla ${D.seed}.`)),
    h("h2", {}, "Repetir los resultados"), h("p", {}, "Con el repositorio descargado:"),
    h("pre", {tabIndex: 0}, "uv sync --locked\nuv run python -m bdpl.planning run          # casos del estudio, unos 15 minutos\nuv run python -m bdpl.planning unseen experiments/planning/unseen/crises.csv\nuv run python -m bdpl ui serve              # este panel, con escenarios\nuv run python -m bdpl ui scenario escenario.json"),
    h("h2", {}, "Glosario"), h("dl", {}, D.glossary.map(([a, b]) => [h("dt", {}, a), h("dd", {}, b)]))];
}

// ---------------------------------------------------------------- start

const VIEWS = {resumen: ["Resumen", resumen], comparar: ["Comparar", comparar], crisis: ["Crisis", crisis], planificar: ["Planificar", planificar], escenario: ["Probar un escenario", escenario], estudios: ["Otros estudios", estudios], evidencia: ["Evidencia", evidencia]};
const main = document.getElementById("contenido"), nav = document.getElementById("nav");
nav.replaceChildren(...Object.entries(VIEWS).map(([id, [name]]) => h("li", {}, h("a", {href: "#" + id}, name))));
document.getElementById("status").textContent = "Investigación en curso. Resultados de un modelo, no probabilidades ni recomendaciones.";
live = h("p", {role: "status"});
document.getElementById("foot").append(h("p", {id: "panel-id"}, `Panel ${IDS.panel}. ${C.live ? "Programa local, con escenarios." : "Copia de solo lectura."} Precio de referencia del ${day(D.cost.date)}.`), live);
function go(first) {
  const id = location.hash.slice(1);
  if (id === "contenido") return;
  const key = id in VIEWS ? id : "resumen";
  main.replaceChildren(h("section", {id: "v-" + key}, ...VIEWS[key][1]().flat(9).filter(Boolean)));
  for (const a of nav.querySelectorAll("a")) if (a.getAttribute("href") === "#" + key) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
  live.textContent = "";
  if (first !== true) { scrollTo(0, 0); main.querySelector("h1").focus({preventScroll: true}); }
}
addEventListener("hashchange", go);
go(true);
}
