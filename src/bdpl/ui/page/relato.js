// ---------------------------------------------------------------- the story, the formulas and the methods: written for a reader who knows nothing about the project

const F = D.formula, L = D.cost.lines.map(l => l.bob), LOCAL = D.cost.lines.find(l => l.id === "MARGIN").bob, ABROAD = L.reduce((a, b) => a + b, 0) - LOCAL, KEEP = 1 - F.vat;
const GULF = "H04 Gulf oil shock", OIL73 = "H01 1973 oil embargo";
const SRI = "H08 Sri Lanka FX crisis", USD0 = inUsd(D.shown_bn), FLOOR_USD = inUsd(F.floor_bn);
const ofHundred = x => num(x * 100);
const chapter = (n, title, ...kids) => h("section.chapter", {}, h("p.count", {ariaHidden: "true"}, String(n)), h("div", {}, h("h2", {}, title), ...kids));
const wide = (...kids) => h("div.wide", {}, ...kids);
const say2 = (...kids) => h("p", {}, ...kids);
const b = text => h("strong", {}, text);
const example = (title, ...kids) => h("div.example", {}, h("p.kicker", {}, title), ...kids);
// Steps of an account: [[what, amount, total?]]
const account = lines => h("dl.account", {}, lines.map(([what, amount, total]) => h("div" + (total ? ".total" : ""), {}, h("dt", {}, what), h("dd", {}, amount))));
const square = (n, label, c) => h("figure.hundred", {}, h("div", {role: "img", ariaLabel: `${n} de cada 100. ${label}`}, [...Array(100).keys()].map(i => h("i", {css: i < n ? {"--c": c} : {}}))), h("figcaption", {}, h("strong", {}, n ? `${n} de cada 100` : "Menos de 1 de cada 100"), label));

// The price of a litre when the world price and the dollar move: the first two formulas.
const litre = (diesel, dollar) => { const parts = D.cost.lines.map(l => l.id === "MARGIN" ? l.bob : l.bob * (1 + dollar / 100) * (l.id === "BENCHMARK" ? 1 + diesel / 100 : 1)), cost = parts.reduce((a, b) => a + b, 0); return {parts, cost, price: cost / KEEP}; };

const move = {diesel: 0, dollar: 0};
function calculator() {
  const out = h("div", {ariaLive: "polite"});
  const slide = (key, label, min, max) => {
    const shown = h("output", {}, signed(move[key] / 100));
    const input = h("input", {type: "range", id: "mover-" + key, min, max, step: 5, value: move[key], oninput: ev => { move[key] = +ev.target.value; shown.textContent = signed(move[key] / 100); draw(); }});
    return h("div.slide", {}, h("label", {htmlFor: input.id}, label), shown, input);
  };
  const draw = () => {
    const now = litre(move.diesel, move.dollar), most = Math.max(...litre(80, 0).parts, ...now.parts), diff = now.price - litre(0, 0).price;
    out.replaceChildren(h("p.price", {id: "precio-litro"}, h("strong", {}, bs(now.price)), h("span", {}, Math.abs(diff) < .005 ? "por litro, como el 30 de noviembre" : `por litro: ${diff > 0 ? "sube" : "baja"} ${bs(Math.abs(diff))}`)),
      bars([...D.cost.lines.map((l, i) => [l.name, now.parts[i], num(now.parts[i], 2)]), ["IVA (13% del precio)", now.price - now.cost, num(now.price - now.cost, 2)]], most));
  };
  draw();
  return h("div.play", {}, h("p.kicker", {}, "Pruébalo"), h("div.slides", {}, slide("diesel", "Diésel en el mundo", -40, 80), slide("dollar", "Precio del dólar en Bolivia", -20, 60)), out);
}

function pair(title, cost, price, text) {
  const bar = (name, v, c) => h("div.meter", {}, h("span", {}, name), h("i", {css: {width: v / 26 * 100 + "%", "--c": c}}), h("b", {}, bs(v, 0)));
  return h("div.card", {}, h("h3", {}, title), bar("Costo", cost, "var(--soft)"), bar("Precio", price, "var(--s1)"), h("p", {}, text));
}

const caseChart = (id, title, sub, more) => { const col = colours([]); return chart({title, sub, x: MONTHS, xName: "Mes", xText: String, xAxis: "Meses desde que empieza el fondo", every: 6, fmt: v => num(v, 0), height: 330, shade: eventShade(byId(D.crises, id).events), ...more,
  series: [...D.proposals.map(r => ({name: rule(r).short, y: D.dollar_months[id][r].price, ...col(r)})), {name: "Lo que cuesta el litro", y: D.dollar_months[id][A].cost, ...COST}]}); };

function historia() {
  // a, c: the two rules with the fund in dollars. now, sa, sc: the study of today's rule, with daily prices and the fund in dollars.
  const a = fund(A), c = fund(B), now = beside(HOY), sa = beside(A), sc = beside(B), three = [now, sa, sc], loose = fund("CAP_100"), hist = D.history, m = D.dollar_months[GULF], last = 20;
  const need = D.setting.need_l_per_day, days = D.shown_bn * 1e9 / (need * D.price_now.bob);
  const home = D.setting.home_l_per_day / need;
  const wins = (id, main) => rows(TODAY, {link: "FITTED", rule: id}).filter(r => D.main_cases.includes(r.case) === main && r.useful).length, late = beside(HOY, "FITTED", "NOW"), later = D.proposals.map(id => beside(id, "FITTED", "NOW")), least = (id, c) => pct(fund(id, c).broken_share, 2);
  const planned = 10000 * D.price_now.bob, round = x => Math.round(x / 1000) * 1000, reach = r => `entre ${bs(round(planned * (1 + r.plan6_p10)), 0)} y ${num(round(planned * (1 + r.plan6_p90)))}`;
  const steady = lab("Lo mismo, si los dólares siempre escasean", "El supuesto en que el fondo en dólares sale peor");
  const design = {caption: `Las dos reglas con el fondo en dólares, de ${usdm(USD0)}, en años normales`, head: ["", ...D.proposals.map(id => rule(id).short)], rows: [
    ["Alzas de más de Bs 1 en un mes, por año", ...[a, c].map(r => cell(r.big_rises, num(r.big_rises, 1)))],
    ["La mayor alza mensual en tres años, caso típico", ...[a, c].map(r => cell(r.largest_rise_p50, bs(r.largest_rise_p50)))],
    ["Precio promedio pagado, por litro", ...[a, c].map(r => cell(r.average_price, bs(r.average_price)))],
    ["Cuánto se aleja el precio de un plan a seis meses", ...[a, c].map(r => cell(r.plan6_p90, `${signed(r.plan6_p10)} a ${signed(r.plan6_p90)}`))],
    ["Futuros normales en que el fondo se atrasa en pagar", ...[a, c].map(r => cell(r.broken_share, pct(r.broken_share, 2)))],
    [lab("Lo que vale el fondo a los tres años, millones de USD", "Caso típico. Suma los dólares y los bolivianos por cambiar"), ...[a, c].map(r => cell(r.end_position_usd_p50, num(r.end_position_usd_p50)))],
    [`Crisis en que el fondo paga a tiempo, de ${COUNT.crises}`, ...D.proposals.map(id => String(paid(id, {crises: true})))],
    [steady, ...D.proposals.map(id => String(paidIn(id, "STEADY", "USD", true)))],
  ]};
  const t = {caption: `La regla de hoy y las dos con el fondo en dólares, de ${usdm(USD0)}, en años normales y con precios diarios`, head: ["", "Regla de hoy", ...D.proposals.map(id => rule(id).short)], rows: [
    ["Alzas de más de Bs 1 en un mes, por año", ...three.map(r => cell(r.big_rises, num(r.big_rises, 1)))],
    ["La mayor alza mensual en tres años, caso típico", ...three.map(r => cell(r.largest_rise_p50, bs(r.largest_rise_p50)))],
    ["Precio promedio pagado, por litro", ...three.map(r => cell(r.average_price, bs(r.average_price)))],
    ["Cuánto se aleja el precio de un plan a seis meses", ...three.map(r => cell(r.plan6_p90, `${signed(r.plan6_p10)} a ${signed(r.plan6_p90)}`))],
    ["Futuros normales en que el fondo se atrasa en pagar", "No hay fondo", ...[sa, sc].map(r => cell(r.broken_share, pct(r.broken_share, 2)))],
    [lab(`Situaciones en que mejora lo suficiente a la regla de hoy, de ${D.main_cases.length}`, "Quita al menos la mitad de las alzas bruscas, permite un presupuesto más certero y un fondo que paga"), "—", ...D.proposals.map(id => String(wins(id, true)))],
    [`Lo mismo en las ${COUNT.crises} crisis`, "—", ...D.proposals.map(id => String(wins(id, false)))],
  ]};
  return [
    h("div.hero", {}, h("h1", {tabIndex: -1}, "¿Se puede evitar que el diésel suba de golpe?"),
      h("p.lead", {}, "Bolivia dejó de subsidiar el diésel y ahora su precio se mueve con el mundo. Este trabajo estudia una idea: un fondo que haga esos cambios más lentos y más fáciles de prever. Aquí se cuenta, desde cero, cómo funcionaría, qué lograría y qué no."),
      h("div.three.facts", {}, h("div", {}, h("h3", {}, "El problema"), say2("El precio puede subir varios bolivianos de un mes a otro. Quien siembra, transporta o construye no sabe cuánto va a gastar.")),
        h("div", {}, h("h3", {}, "La idea"), say2(`Poner ${usdm(USD0)} una sola vez en un fondo guardado en dólares. Cuando el costo salta, el fondo paga una parte. Cuando el costo baja, se vuelve a llenar.`)),
        h("div", {}, h("h3", {}, "Lo que se encontró"), say2(`En años normales habría ${num(a.big_rises, 1)} o ${num(c.big_rises, 1)} alzas bruscas al año, según cómo se use el fondo. Con la regla de hoy serían ${num(now.big_rises, 1)}. En una crisis grave el precio sube igual.`)))),

    chapter(1, "El problema: un precio difícil de prever",
      say2(`Bolivia compra en el exterior más de ${num(Math.floor((1 - home) * 10))} de cada 10 litros de diésel que usa, y los paga en dólares. Durante unos veinte años el litro costó casi lo mismo, porque el Estado pagaba la diferencia. Eso terminó en diciembre de 2025.`),
      wide(h("figure", {}, h("figcaption", {}, h("strong", {}, "Precio del diésel en el surtidor"), `Bs por litro. El último cambio es del ${day(D.price_now.date)}`), bars(hist.map(q => [q.when, q.bob, num(q.bob, 2)])), h("p.note", {}, "Fuentes: ", D.press.map(([name, url], i) => [i ? ", " : "", h("a", {href: url, rel: "noopener"}, name)]), "."))),
      say2("Además del precio, cambió la forma de calcularlo. En septiembre se usaba la cotización internacional de un día. En octubre, el promedio de 7. En noviembre se pasó a 100 y pocos días después otra vez a 7. Promediar más o menos días da precios distintos, aunque el mercado sea el mismo."),
      say2(b("La regla de hoy "), "promedia las últimas siete cotizaciones del diésel. Si ese promedio se mueve 5% o más, el precio cambia al día siguiente. Es una regla clara, pero sigue muy de cerca al mercado: en las simulaciones, el precio sube más de Bs 1 en un mes ", `${num(now.big_rises, 1)} veces al año.`),
      say2(b("Para planificar hace falta una regla que todos conozcan de antemano."), " El fondo da el dinero para que esa regla pueda cumplirse.")),

    chapter(2, `De qué está hecho un litro de ${bs(D.cost.price)}`,
      say2(`Es el precio del ${day(D.cost.date)}, el último con un desglose completo en este estudio. El del ${day(D.price_now.date)} es más bajo, ${bs(D.price_now.bob)}, pero se arma igual. De cada Bs 10, unos 6 son el diésel mismo, al precio de Estados Unidos.`),
      wide(calculator()),
      say2(`Todo, menos los márgenes y el impuesto, se paga en dólares. Por eso el precio sube si sube el diésel en el mundo y también si sube el dólar. Con las dos cosas a la vez, el golpe se multiplica.`),
      h("p.note", {}, "Falta el impuesto especial a los hidrocarburos (IEHD), cuyo monto no se conoce."),
      say2(h("a", {href: "#formulas"}, "Ver la cuenta paso a paso"))),

    chapter(3, "La idea: un fondo en dólares que paga cuando sube y guarda cuando baja",
      say2(`El fondo es como una alcancía del país, guardada en dólares. Recibe ${usdm(USD0)} una sola vez, unos ${millions(D.shown_bn)}. Es lo que Bolivia gasta en diésel en ${num(days)} días. Salen de las reservas del Banco Central, que tiene ${num(D.bank.start_musd)} millones en divisas y se quedaría con ${num(D.bank.start_musd - USD0)}. Después el fondo no recibe más dinero público ni préstamos.`),
      wide(h("div.three", {}, pair("El costo salta", 24, 21, "El precio sube menos que el costo. El fondo paga la diferencia."), pair("El costo se queda alto", 24, 24, "El precio ya alcanzó al costo. El fondo no paga ni recibe."), pair("El costo baja", 19, 22, "El precio baja despacio. Lo que sobra vuelve al fondo."))),
      h("p.note", {}, "Ejemplo inventado, en Bs por litro."),
      h("h3", {}, "Cómo se mueve el dinero"),
      h("ol.steps", {id: "dinero"}, h("li", {}, b("El surtidor cobra en bolivianos. "), "Con eso se pagan los gastos dentro del país: almacenaje, márgenes e impuestos."),
        h("li", {}, b("Si el precio no alcanza, el fondo paga en dólares. "), "Le paga la diferencia directamente al proveedor del exterior."),
        h("li", {}, b("Si el precio sobra, el fondo cobra en bolivianos. "), "El Banco Central se los cambia por dólares, al precio del día. No regala dinero, solo cambia. Cuando faltan dólares en el país deja de cambiar, y los bolivianos esperan."),
        h("li", {}, b("Si al importador le faltan dólares, el fondo le vende de los suyos. "), `Pero siempre guarda ${usdm(FLOOR_USD)} para sus propios pagos.`)),
      h("h3", {}, "¿Por qué en dólares?"),
      say2(`Porque el diésel se paga en dólares. Un fondo en bolivianos pierde valor justo cuando el dólar salta. Si el dólar subiera 81%, como en Sri Lanka en 2022, el fondo se atrasaría en pagar en esta parte de los futuros:`),
      wide(h("figure", {id: "por-que-dolares"}, h("figcaption", {}, h("strong", {}, "Futuros en que el fondo se atrasa si el dólar sube 81%"), `Mismo dinero inicial. El límite del estudio es ${pct(D.limits.broken_share_max, 0)}`), bars(D.proposals.flatMap((id, i) => [["BOB", "en bolivianos"], ["USD", "en dólares"]].map(([held, name]) => { const v = fund(id, SRI, {held}).broken_share; return [`${rule(id).short}, ${name}`, v, pct(v, 2), held === "USD" ? `var(--s${i + 1})` : "var(--soft)"]; }))))),
      say2("Esta ventaja aparece en tres de los cuatro supuestos que se probaron sobre los dólares del país. ", b("Si los dólares siempre escasean, guardar dólares no protege más: "), "el fondo se los vende al importador y no los recupera. ", h("a", {href: "#metodo"}, "Ver los cuatro supuestos")),
      h("h3", {}, "Las dos reglas"), say2("¿Qué tan despacio debe moverse el precio? Se estudian dos reglas:"),
      h("ul", {}, h("li", {}, b("Promedio 6 meses. "), "El precio de cada mes es el promedio de lo que costó el litro en los últimos seis meses."), h("li", {}, b("Tope Bs 1. "), "El precio sigue al costo, pero no puede subir ni bajar más de Bs 1 por litro cada mes.")),
      say2("Las dos tienen una ", b("válvula de seguridad"), `: si en el fondo van a quedar menos de ${usdm(FLOOR_USD)}, el precio puede subir más rápido, con ${F.notice_days} días de aviso. Así el fondo no se vacía.`),
      say2("La válvula es lo que más importa. Con el mismo dinero, esto pasa en tres años normales:"),
      wide(h("div.half", {}, square(Math.round(loose.broken_share * 100), "Tope Bs 1 sin válvula: el fondo se queda sin dinero para pagar a tiempo.", "var(--s2)"), square(0, `Tope Bs 1 con válvula: falla en ${num(c.broken_share * D.paths)} de ${num(D.paths)} futuros simulados.`, "var(--s2)")))),

    chapter(4, "Qué pasa en una crisis",
      say2("Imagina que en el mes 15 el diésel sube 66% de golpe, como en la guerra del Golfo de 1990, y que cinco meses después vuelve a bajar."),
      wide(caseChart(GULF, "El precio del diésel en una crisis como la de 1990", "Bs por litro, caso típico. La franja marca la crisis.", {notes: [15, 16, last, 27]})),
      h("ol.steps", {}, h("li", {}, b("El golpe. "), `El costo salta de ${bs(m[A].cost[14], 0)} a ${bs(m[A].cost[15], 0)}. Ese mes el precio sube solo a ${bs(Math.min(m[A].price[15], m[B].price[15]), 0)} o ${num(Math.max(m[A].price[15], m[B].price[15]))}, porque el fondo paga el resto. Sus dólares bajan de ${num(m[A].fund_musd[14])} o ${num(m[B].fund_musd[14])} millones a ${num(m[A].fund_musd[15])} o ${num(m[B].fund_musd[15])}.`),
        h("li", {}, b("Se abre la válvula. "), `Al mes siguiente el precio ya está en ${bs(m[A].price[16], 0)}. El fondo dio un mes de tiempo, no evitó el alza.`),
        h("li", {}, b("El costo baja. "), `Vuelve a ${bs(m[A].cost[last], 0)}. El precio baja más despacio y lo que sobra entra al fondo, en bolivianos.`),
        h("li", {}, b("De vuelta a lo normal. "), `Siete meses después, con el promedio de seis meses el litro cuesta ${bs(m[A].price[27], 0)}. Con el tope de Bs 1 todavía cuesta ${num(m[B].price[27])}, y el fondo cobra más. Pero buena parte sigue en bolivianos: esperan cambio ${millions(Math.round(m[A].waiting_mbob[27] / 100) / 10)} con el promedio y ${num(Math.round(m[B].waiting_mbob[27] / 100) * 100)} con el tope, porque el Banco Central no los cambia mientras faltan dólares.`)),
      say2(`Cuántos dólares faltan es un supuesto, así que esas cifras del fondo son un ejemplo. Se probaron ${COUNT.crises} crisis así. Con el fondo, el país gana tiempo y paga sus cuentas, pero `, b("si el diésel se encarece mucho y para siempre, el precio termina subiendo"), ". ", h("a", {href: "#crisis"}, "Ver las quince crisis"))),

    chapter(5, "Qué gana quien tiene que planificar",
      say2(`Una productora de soya calcula hoy el diésel de su cosecha: 10.000 litros dentro de seis meses. Si espera pagar ${bs(D.price_now.bob)}, aparta ${bs(planned, 0)}. ¿Cuánto puede equivocarse?`),
      wide(h("div.half", {}, [[a, rule(A).short], [c, rule(B).short]].map(([r, name], i) => { const lo = -.16, hi = .16, X = v => (v - lo) / (hi - lo) * 100; return h("div", {}, h("h3", {}, name),
        h("div.range", {role: "img", ariaLabel: `${name}: ${signed(r.plan6_p10)} a ${signed(r.plan6_p90)}`}, h("i", {css: {"--c": `var(--s${i + 1})`, left: X(r.plan6_p10) + "%", width: X(r.plan6_p90) - X(r.plan6_p10) + "%"}}), h("u", {css: {left: X(0) + "%"}}), h("span", {css: {left: X(r.plan6_p10) + "%"}}, signed(r.plan6_p10)), h("span", {css: {left: X(r.plan6_p90) + "%"}}, signed(r.plan6_p90))), h("p", {}, `Gastará ${reach(r)}.`)); }))),
      h("p.note", {}, "En ocho de cada diez futuros normales el gasto cae dentro de la barra. La línea vertical es lo que se planeó."),
      say2(`¿Y con la regla de hoy? Se comparó aparte, con precios diarios. En esa prueba, el gasto se aleja entre ${signed(now.plan6_p10)} y ${signed(now.plan6_p90)} con la regla de hoy, entre ${signed(sa.plan6_p10)} y ${signed(sa.plan6_p90)} con el promedio y entre ${signed(sc.plan6_p10)} y ${signed(sc.plan6_p90)} con el tope.`),
      say2("La mejora es real pero moderada. A tres y seis meses la regla ayuda. A un año casi no hay diferencia, porque en ese tiempo el costo mismo ya cambió."),
      say2(b("Hay una condición. "), `Alguien tiene que publicar cada mes un precio previsto, hecho con la regla, el costo y el dinero del fondo. Quien solo supone que el precio de hoy seguirá igual casi no gana nada. En la misma prueba se equivoca entre ${signed(now.flat6_p10)} y ${signed(now.flat6_p90)} con la regla de hoy, y entre ${signed(sa.flat6_p10)} y ${signed(sa.flat6_p90)} o entre ${signed(sc.flat6_p10)} y ${signed(sc.flat6_p90)} con el fondo. `, h("a", {href: "#planificar"}, "Hacer mi propio presupuesto"))),

    chapter(6, "Lo que el fondo no puede hacer",
      h("ul.limits", {}, h("li", {}, b("No trae dólares nuevos. "), `Los del fondo salen de las reservas del Banco Central: lo que gana el fondo, lo pierde el banco. Si al país le faltan dólares, falta diésel con cualquier regla, también con la de hoy. Cuánto faltaría no se sabe; abajo se explica.`),
        h("li", {}, b("No siempre está lleno de dólares. "), `En años normales, el fondo está casi todo en dólares (90% o más) solo ${pct(a.filled_time, 0)} o ${pct(c.filled_time, 0)} del tiempo. El resto espera a que el Banco Central cambie sus bolivianos, unos USD ${num(Math.min(a.refilled_musd_year, c.refilled_musd_year))} millones al año. Esperar cuesta: los bolivianos pierden valor, unos ${usdm(Math.round(a.waiting_loss_musd))} en tres años.`),
        h("li", {}, b("No abarata el diésel. "), `Con el fondo se paga en promedio un poco más: ${bs(sa.average_price)} o ${bs(sc.average_price)} por litro, contra ${bs(now.average_price)} con la regla de hoy. La mayor parte no se pierde. Con la regla de hoy, a quien importa el diésel le faltan unos ${millions(Math.round(-now.end_gap_mean / 1e8) / 10)} en tres años, porque el precio reacciona tarde. Con el fondo ese costo se cubre.`),
        h("li", {}, b("No aguanta todo. "), `De ${COUNT.crises} crisis, el fondo paga a tiempo en ${paid(A, {crises: true})} con las dos reglas. Falla en una como la de 1973, cuando el petróleo salta 207% de golpe: se atrasa en cerca de 1 de cada 100 futuros, unos ${num(fund(A, OIL73).broken_days_p50)} días. En la prueba con precios diarios, más exigente, son ${num(beside(B, "FITTED", OIL73).broken_share * 100)} o ${num(beside(A, "FITTED", OIL73).broken_share * 100)} de cada 100. Si los dólares siempre escasean, falla también en otra. Con ${usdm(inUsd(4))} pasa las ${paid(A, {crises: true, bn: 4})}, con el supuesto principal.`),
        h("li", {}, b("No funciona si alguien frena la válvula. "), "Si el precio se congela por decisión política, el fondo se vacía, también en dólares.")),
      h("h3", {}, "¿Cuánto diésel faltaría?"),
      say2("Depende de cuántos dólares haya para comprarlo, y eso nadie lo sabe. El mismo modelo, con los mismos años normales, da tres respuestas muy distintas:"),
      wide(h("figure", {id: "cuanto-falta"}, h("figcaption", {}, h("strong", {}, "Diésel que faltaría en años normales, según los dólares que haya"), "Parte de lo que el país pide en tres años"), bars(D.links.map(l => { const v = beside(B, l.id).unserved_share; return [l.short, v, small(v)]; })))),
      say2("Se comparó cada supuesto con lo que Bolivia gastó en diésel de 2022 a 2025. Los tres se parecen a lo que pasó, así que el pasado no dice cuál es el correcto. ", b("Ninguna de estas cifras es un pronóstico."), ` Si se repite el embargo petrolero de 1973, el rango va de ${missingText(OIL73)}. `, h("a", {href: "#metodo"}, "Cómo se comparó"))),

    chapter(7, "Las dos reglas, lado a lado",
      say2(`Ninguna está elegida ni recomendada. Con el promedio de seis meses se planifica algo mejor y el precio baja antes después de una crisis. Con el tope de Bs 1 hay menos alzas bruscas y el fondo termina con más dinero. Las dos suavizan muchos cambios pequeños, pero cuando se abre la válvula el salto puede ser grande: ${bs(a.largest_rise_p50, 0)} en un mes con el promedio y ${num(c.largest_rise_p50)} con el tope, en el caso típico.`),
      wide(table(design)), h("p.note", {}, `${origin("DOLLAR")} Las crisis son las mismas quince de la página “Crisis”.`),
      h("h3", {}, "Frente a la regla de hoy"), say2("Para comparar bien, las tres enfrentan los mismos futuros, con precios diarios. Por eso las cifras difieren un poco de la tabla de arriba. Frente a la regla de hoy, las dos tienen menos alzas bruscas y permiten planificar mejor, y las dos cuestan un poco más. Con el promedio, la mayor alza típica es incluso más alta que con la regla de hoy. Con el fondo guardado en bolivianos salió casi lo mismo."),
      wide(table(t)), say2(`El límite para decir que una regla “mejora lo suficiente” se fijó antes de calcular: quitar al menos la mitad de las alzas bruscas. El tope quita ${pct(1 - sc.big_rises / now.big_rises, 0)} y el promedio ${pct(1 - sa.big_rises / now.big_rises, 0)}, casi la mitad. Por eso el promedio pasa en pocas situaciones, aunque planifique mejor.`),
      say2(`Estas cifras parten de los costos del ${day(D.cost.date)}. Con los precios del 22 de diciembre el orden es el mismo: ${num(late.big_rises, 1)} alzas bruscas al año con la regla de hoy, ${num(later[0].big_rises, 1)} con el promedio y ${num(later[1].big_rises, 1)} con el tope.`),
      h("p.note", {}, origin("TODAY_DOLLAR")),
      actions(["Descargar informe", () => report("informe-propuestas", {title: "Dos reglas para el precio del diésel", origin: `${origin("DOLLAR")} ${origin("TODAY_DOLLAR")}`, tables: [design, t]}), "informe-resumen"])),

    chapter(8, "¿Qué tan seguro es todo esto?",
      say2(`Nadie sabe cuánto costará el diésel. Por eso no se hizo un pronóstico: se simularon ${num(D.paths)} futuros posibles y se vio cómo le va a cada regla en todos. Los resultados valen dentro de ese modelo.`),
      h("h3", {}, "Antes de usar estas cifras"), h("ul", {}, D.caveats.map(x => h("li", {}, x))),
      h("div.three.next", {}, [["#formulas", "Las fórmulas", "Cada cuenta en palabras, con un ejemplo en bolivianos."], ["#metodo", "Cómo se hizo", "De dónde salen los datos, qué se supuso y cómo se probó."], ["#explorar", "Explorar", "Compara reglas, mira cada crisis y haz tu presupuesto."]].map(([to, title, text]) => h("a.card", {href: to}, b(title), h("span", {}, text))))),
  ];
}

// ---------------------------------------------------------------- the formulas

// A formula in words: "[left] = [pieces]". A piece {over: [top, bottom]} is a fraction.
const formula = (left, ...right) => h("p.formula", {}, h("b", {}, left), " = ", right.map(x => typeof x === "string" || x instanceof Node ? x : h("span.over", {}, h("span", {}, x.over[0]), h("span.hidden", {}, " dividido entre "), h("span", {}, x.over[1]))));
const law = (n, title, plain, ...rest) => h("section.law", {}, h("h2", {}, `${n}. ${title}`), h("p", {}, plain), ...rest);

// Twelve months with one jump in cost, month by month. The same rules as the simulator, without the charge, demand, dollars or seven-day notice; the page says so.
const TOY = {rise: 4, lasts: 6, months: 12};
function toy(which, rise, lasts) {
  const start = D.cost.price, litres = (D.setting.need_l_per_day - D.setting.home_l_per_day) * 30, floor = F.floor_bn * 1e9, cost = Array(F.average_months).fill(start), out = [{month: 0, cost: start, price: start, fund: D.shown_bn * 1e9, valve: false}];
  let fund = D.shown_bn * 1e9, price = start;
  for (let i = 1; i <= TOY.months; i++) {
    const now = i <= lasts ? start + rise : start;
    const wanted = which === A ? cost.slice(-F.average_months).reduce((x, y) => x + y, 0) / F.average_months : Math.min(Math.max(cost.at(-1), price - F.cap), price + F.cap);
    const needed = now + (floor - fund) / (litres * KEEP), opened = Math.min(needed, now + F.surcharge);
    const valve = opened > wanted + 1e-9;
    price = valve ? opened : wanted;
    fund += litres * KEEP * (price - now);
    cost.push(now);
    out.push({month: i, cost: now, price, fund, valve});
  }
  return out;
}

const test = {rise: TOY.rise, lasts: TOY.lasts};
function workshop() {
  const out = h("div", {ariaLive: "polite"}), rise = number("alza", test.rise, 0, 20), lasts = number("dura", test.lasts, 1, 12, 1);
  const draw = () => {
    const r = check(rise), l = check(lasts, {whole: true});
    if (r === null || l === null) return out.replaceChildren(h("div.box.no", {}, "Corrige los datos marcados para ver la cuenta."));
    test.rise = r; test.lasts = l;
    const got = D.proposals.map(id => toy(id, r, l)), col = colours([]), x = got[0].map(q => q.month), base = {x, xName: "Mes", xText: String, height: 240};
    const opened = got.map(g => g.filter(q => q.valve).map(q => q.month));
    out.replaceChildren(h("div.half", {},
      chart({...base, title: "Precio en el surtidor", sub: "Bs por litro", fmt: v => num(v, 1), series: [...D.proposals.map((id, i) => ({name: rule(id).short, y: got[i].map(q => q.price), ...col(id)})), {name: "Lo que cuesta el litro", y: got[0].map(q => q.cost), ...COST}]}),
      chart({...base, title: "Dinero en el fondo", sub: "Millones de USD", fmt: v => num(v), zero: true, limit: {y: FLOOR_USD, name: "nivel que protege la válvula"}, series: D.proposals.map((id, i) => ({name: rule(id).short, y: got[i].map(q => q.fund / 1e6 / D.cost.fx), ...col(id)}))})),
      h("p", {id: "valvula-taller"}, D.proposals.map((id, i) => `${rule(id).short}: ${opened[i].length ? `la válvula se abre en ${opened[i].length === 1 ? "el mes" : "los meses"} ${opened[i].join(", ")}` : "la válvula no se abre"}. `)),
      h("details", {}, h("summary", {}, "Ver la cuenta mes a mes"), D.proposals.map((id, i) => table({caption: rule(id).name, head: ["Mes", "Costo", "Precio", "Pone (−) o recibe (+) el fondo, millones de USD", "Queda en el fondo, millones de USD"],
        rows: got[i].slice(1).map((q, k) => [`${q.month}${q.valve ? " (válvula)" : ""}`, num(q.cost, 2), num(q.price, 2), num((q.fund - got[i][k].fund) / 1e6 / D.cost.fx, 1), num(q.fund / 1e6 / D.cost.fx, 1)])}))));
  };
  rise.oninput = lasts.oninput = draw;
  queueMicrotask(draw);
  return [h("form", {onsubmit: ev => ev.preventDefault()}, field("El costo del litro sube (Bs)", rise, "Entre 0 y 20"), field("Cuántos meses dura", lasts, "Entre 1 y 12")), out,
    h("p.note", {}, `Cuenta simplificada: empieza en ${bs(D.cost.price)} con ${usdm(USD0)}, el dólar se queda en ${bs(D.cost.fx)}, el Banco Central cambia todo enseguida y el precio de cada mes usa el costo hasta el mes anterior. No incluye el aporte (fórmula 5), los ${F.notice_days} días de aviso ni que se venda menos cuando sube el precio. El simulador completo sí los incluye, día por día.`)];
}

function formulas() {
  const now = litre(0, 0), up = litre(0, 10), start = D.cost.price, p = v => num(v, 2), months = [18, 18, 18, 18, 18, 24], mean = months.reduce((x, y) => x + y, 0) / 6, millionsOf = x => num(x / 1e6);
  const litres = (D.setting.need_l_per_day - D.setting.home_l_per_day) * 30, gap = -3, flow = litres * gap * KEEP, plan = 10000;
  const sells = x => D.setting.need_l_per_day * (x / start) ** -D.setting.elasticity;
  const poor = 2.4e9, target = 3e9, per = (target - poor) / KEEP / (D.setting.need_l_per_day * 30 - D.setting.home_l_per_day * 30), charge = Math.min(F.levy_max, per, Math.max(F.levy_min, per / F.recovery_months));
  const have = 1.5e9, high = 30, low = 26, needed = high + (F.floor_bn * 1e9 - have) / (litres * KEEP);
  return [h("h1", {tabIndex: -1}, "Las fórmulas, en palabras"), h("p.lead", {}, "Todo el estudio se apoya en nueve cuentas. Son sumas, restas, multiplicaciones y promedios. Cada una trae un ejemplo con bolivianos."),

    law(1, "Cuánto cuesta traer un litro", "Se suman todos los gastos en dólares, se pasan a bolivianos y se agregan los márgenes de quienes almacenan y venden.",
      formula("Costo", "(diésel + prima + flete + gastos de importación) × dólar + márgenes"),
      example(`Con los datos del ${day(D.cost.date)}, ya en bolivianos`, account([...D.cost.lines.map(l => [l.name, p(l.bob)]), ["Costo de un litro", bs(now.cost), true]])),
      h("details", {id: "formula-oficial"}, h("summary", {}, "La fórmula del decreto, símbolo por símbolo"),
        h("p", {}, "El Decreto Supremo 5716 usa estas siglas. El costo en dólares es la suma de todas:"),
        table({caption: "Qué significa cada sigla", head: ["Sigla", "Qué es", "Informado, Bs por litro"], words: true, rows: D.symbols.map(([k, what, id]) => [k, what, id ? p(D.cost.lines.find(l => l.id === id).bob) : "—"])}),
        h("p.note", {}, "El Gobierno informó juntos los gastos de almacenaje, inspección, financiamiento, aduana y otros. El decreto usa la cotización Argus de Houston, que es de pago. En las simulaciones se usa en su lugar el diésel del Golfo de Estados Unidos."))),

    law(2, "Qué precio cubre ese costo", "El precio del surtidor ya incluye el IVA. De cada Bs 1 que se paga, 13 centavos son impuesto y quedan 87 centavos para cubrir el costo. Por eso se divide entre 0,87.",
      formula("Precio que cubre el costo", {over: ["Costo", "0,87"]}),
      example("Con los mismos datos", account([["Costo", p(now.cost)], ["Dividido entre 0,87", bs(now.price), true], ["De ese precio, el IVA", p(now.price - now.cost)]]), h("p", {}, `Si el dólar sube 10%, el costo pasa a ${p(up.cost)} y el precio a ${bs(up.price)}: Bs ${p(up.price - now.price)} más por litro.`))),

    law(3, "Regla del promedio de seis meses", "Cada mes el precio es el promedio de lo que costó el litro (fórmula 2) en los últimos seis meses. Un salto del costo entra al precio de a poco: un sexto por mes.",
      formula("Precio", {over: ["suma de los últimos 6 costos con IVA", "6"]}, " + aporte − devolución"),
      example("El litro costaba Bs 18 y el último mes saltó a Bs 24", account([["18 + 18 + 18 + 18 + 18 + 24", num(114)], ["Dividido entre 6", bs(mean), true]]), h("p", {}, `El costo subió Bs 6, pero el precio sube solo Bs 1 el primer mes.`))),

    law(4, "Regla del tope de Bs 1 al mes", "El precio va hacia el costo, pero en pasos de Bs 1 por litro como máximo, tanto al subir como al bajar.",
      formula("Precio", "precio del mes anterior + lo que falta para llegar al costo más el aporte, con un máximo de Bs 1"),
      example("El precio es Bs 18 y el costo saltó a Bs 24", account([["Primer mes", bs(19)], ["Segundo mes", bs(20)], ["Llega a Bs 24 en el mes", "6", true]]), h("p", {}, "Si el costo sigue subiendo, tarda más. Mientras tanto el fondo paga la diferencia."))),

    law(5, "El aporte que vuelve a llenar el fondo", `Si el fondo está bajo 90% de su meta, cada litro paga un pequeño aporte, de Bs ${p(F.levy_min)} a ${p(F.levy_max)}. Si pasa de 110%, se devuelve hasta Bs ${p(F.refund_max)} por litro. La meta es el dinero inicial, medido en dólares, y nunca menos de ${both(1.5)}.`,
      formula("Aporte", {over: ["lo que le falta al fondo", "litros de un mes × 0,87 × 12 meses"]}, `, entre ${p(F.levy_min)} y ${p(F.levy_max)}`),
      example(`Al fondo le faltan ${millions((target - poor) / 1e9)} para su meta de ${num(target / 1e6)}, con el dólar a ${p(D.cost.fx)}`, account([[`${millionsOf(target - poor)} ÷ (${millionsOf(litres)} millones de litros × 0,87 × 12)`, p(per / F.recovery_months)], [`Aporte por litro (no pasa de ${p(F.levy_max)})`, bs(charge), true]]))),

    law(6, "Cuánto entra o sale del fondo", "Cada litro importado que se vende por debajo de su costo le cuesta dinero al fondo. Cada litro vendido por encima le deja dinero. Se quita el IVA, porque esa parte es del Estado. Lo que sale se paga en dólares. Lo que entra llega en bolivianos y el Banco Central lo cambia al precio del día.",
      formula("Cambio del fondo, en dólares", {over: ["litros importados vendidos × 0,87 × (precio − precio que cubre el costo)", "precio del dólar"]}),
      example("Un mes con el precio Bs 3 por debajo del costo", account([["Litros importados en un mes", `${millionsOf(litres)} millones`], ["Diferencia por litro, sin IVA: 3 × 0,87", bs(-gap * KEEP)], ["Diferencia total", `Bs ${millionsOf(-flow)} millones`], [`Sale del fondo, con el dólar a ${p(D.cost.fx)}`, usdm(-flow / 1e6 / D.cost.fx), true]]), h("p", {}, `Con ${usdm(USD0)}, el fondo aguantaría así unos ${num(D.shown_bn * 1e9 / -flow)} meses.`))),

    law(7, "La válvula de seguridad", `Antes de cada mes se calcula cuánto quedaría en el fondo. Si van a ser menos de ${usdm(FLOOR_USD)}, contando los bolivianos por cambiar, el precio sube lo necesario para no bajar de ahí, aunque pase el tope. Nunca sube más que el costo más Bs ${num(F.surcharge)}. Se avisa con ${F.notice_days} días.`,
      formula("Precio con válvula", "precio que cubre el costo + ", {over: ["nivel protegido en Bs − dinero en el fondo en Bs", "litros del mes × 0,87"]}),
      example(`Cubrir el costo pide ${bs(high, 0)}, la regla da ${bs(low, 0)} y en el fondo hay ${both(have / 1e9)}`, account([[`Con ${bs(low, 0)}, el fondo terminaría el mes en`, `Bs ${millionsOf(have + litres * KEEP * (low - high))} millones`], [`Precio para terminar en ${num(F.floor_bn * 1000)}, que son ${usdm(FLOOR_USD)}`, bs(needed), true]]), h("p", {}, "El precio salta casi hasta el costo. El fondo usa solo lo que le sobra sobre su nivel de seguridad. Si el dólar sube, ese nivel vale más bolivianos, pero los dólares del fondo también."))),

    law(8, "Cuánto diésel se compra si cambia el precio", `Si el precio sube 1%, se compra ${num(D.setting.elasticity, 1)}% menos. Es un supuesto, sacado de lo que bajaron los despachos desde 2025. También se probó con 0 y con 0,37%.`,
      formula("Litros por día", `${num(D.setting.need_l_per_day / 1e6, 1)} millones × `, {over: ["precio", p(start)]}, h("sup", {}, "−" + num(D.setting.elasticity, 1))),
      example("Si el precio se duplicara", account([[`Con ${bs(start)}`, `${num(D.setting.need_l_per_day / 1e6, 1)} millones de litros al día`], [`Con ${bs(start * 2)}`, `${num(sells(start * 2) / 1e6, 2)} millones, ${pct(1 - sells(start * 2) / D.setting.need_l_per_day, 0)} menos`, true]]))),

    law(9, "La regla de hoy, para comparar", "Se promedian las últimas siete cotizaciones del diésel. El precio solo cambia si ese promedio se aleja 5% o más del que se usó para el precio vigente. Entonces se calcula de nuevo con las fórmulas 1 y 2. No hay fondo.",
      formula("Cambio", {over: ["promedio de 7 cotizaciones − promedio del precio vigente", "promedio del precio vigente"]}),
      example("El precio vigente se calculó con USD 0,80 por litro", account([["El promedio pasa a 0,83: sube 3,8%", "el precio no cambia"], ["El promedio pasa a 0,85: sube 6,3%", "el precio sube", true]]), h("p", {}, "Fuente: explicación de la ANH del 10 de diciembre de 2026."))),

    h("section.law", {}, h("h2", {}, "Haz la cuenta tú"), h("p", {}, "Elige cuánto sube el costo y por cuánto tiempo. Verás cómo se mueven el precio y el fondo con las fórmulas 2, 3, 4, 6 y 7."), workshop())];
}

// ---------------------------------------------------------------- how the studies were done

function metodo() {
  const proxy = D.data.find(q => q.evidence_class === "PROXY" && q.observations), f = D.studies, pr = x => D.studies.hedge.find(q => q.use === x);
  const studies = [
    ["S02", "¿De qué está hecho el precio?", "Se rehízo la suma del desglose del Gobierno y la de la propuesta del gobernador de Santa Cruz, línea por línea.", "La suma del Gobierno da Bs 18,86. No se pudo repetir su cálculo desde el origen, porque faltan las cotizaciones y las hojas de cálculo."],
    ["S07", "¿Se puede adivinar el precio del diésel?", "Se tomó cada mes del pasado, se ocultó lo que vino después y se pidió a varios métodos que lo adivinaran.", `Ninguno superó claramente a suponer que nada cambia. A un año, ese supuesto se equivoca en USD ${num(f.forecast.find(x => x.months === 12).miss_usd, 2)} por litro en promedio.`],
    ["S08-GEO", "¿Qué hacen una guerra y una falta de dólares?", `Se añadió cada golpe a 10.000 futuros y se comparó con los mismos futuros sin el golpe.`, `Juntas dañan más que por separado. Cuánto diésel faltaría depende de los dólares que haya, y eso no se pudo comprobar.`],
    ["S09", "¿Conviene comprar seguros contra el alza?", "Se usaron los mismos USD 128 millones de siete maneras: seguros financieros con precios inventados, dólares guardados o más dinero en el fondo.", `Ningún seguro fue mejor en todo. Guardar dólares fue lo más estable: el fondo se atrasa en ${pct(pr("USD_RESERVE").missed, 0)} de los futuros, contra ${pct(pr("NONE").missed, 0)} sin ese dinero.`],
    ["S10", "¿Sirven otras medidas?", "Se compararon formas de comprar, de cobrar impuestos y de ayudar a quienes más lo necesitan, con ofertas y grupos inventados.", "Más diésel en tanques es lo que más ayuda en una crisis. Bajar el IVA alivia, pero el precio salta cuando el impuesto vuelve."],
    ["S11", "¿Cuánto dinero necesita el fondo?", "Se probaron 25 reglas con hasta 13 montos, en 17 situaciones.", "Lo que decide no es el monto sino la válvula. Sin ella, ni Bs 16.000 millones alcanzan para mantener un tope fijo."],
    ["PLANNING", "¿Ayuda a planificar? ¿Y si hay recesión o contrabando?", `Se probaron ${D.rules.length} reglas y ${D.amounts.length} montos en ${COUNT.cases} situaciones, con futuros nuevos.`, `Con ${millions(3)}, el promedio de seis meses pasa las dos pruebas en ${passed(PLANNING, A, 3)} situaciones y el tope de Bs 1 en ${passed(PLANNING, B, 3)}. El fondo ayuda a planificar a tres y seis meses, casi nada a un año.`],
    ["UNSEEN", "¿Aguantan crisis que nadie había probado?", `El dueño del proyecto escribió ${COUNT.crises} crisis cuando las reglas ya no podían cambiarse.`, `Con el fondo en bolivianos, ninguna de las dos reglas pasó todas: ${passed(UNSEEN, A, 3)} y ${passed(UNSEEN, B, 3)} de ${COUNT.crises}.`],
    ["TODAY_DOLLAR", "¿Es mejor que la regla de hoy?", `Se siguió la regla de la ANH con precios diarios, junto a las dos reglas con el fondo en dólares, en ${D.main_cases.length} situaciones y las ${COUNT.crises} crisis. Los límites se fijaron antes, en la misma prueba con el fondo en bolivianos.`, `Las dos dan un precio más estable y cuestan unos centavos más. Con el tope, las alzas bruscas bajan de ${num(beside(HOY).big_rises, 1)} a ${num(beside(B).big_rises, 1)} al año; con el promedio, a ${num(beside(A).big_rises, 1)}. El fondo no trae más diésel, salvo que los dólares siempre escaseen. Con el fondo en bolivianos las conclusiones son las mismas.`],
    ["DOLLAR", "¿Y si el fondo se guarda en dólares?", `Se probaron 16 maneras de guardar el mismo dinero, en ${COUNT.all} situaciones y con futuros nuevos. El dueño del proyecto eligió después la que toma los dólares del Banco Central.`, `Paga a tiempo en ${paid(B)} de ${COUNT.all} situaciones, contra ${paid(B, {held: "BOB"})} en bolivianos. El precio casi no cambia. Las crisis ya se conocían, así que no fue una prueba a ciegas.`],
  ];
  const usd = x => num(x / 1e6, 1), dollars = {caption: "Dólares al día para importar diésel, en millones de USD, y diésel que faltaría en años normales", head: ["Supuesto", ...D.dollars.years, "Faltaría"], rows: [
    [{v: "gasto", t: "Lo que Bolivia gastó"}, ...D.dollars.spent.map(x => cell(x, usd(x))), "—"], ...D.dollars.readings.map(r => [r.name, ...r.allowed.map(x => cell(x, usd(x))), cell(beside(B, r.id).unserved_share, small(beside(B, r.id).unserved_share))])]};
  const guard = {caption: `El fondo en dólares y en bolivianos, según el supuesto. ${both(D.shown_bn)}`, head: ["Supuesto", ...["Paga a tiempo", "Se atrasa si el dólar sube 81%"].flatMap(x => D.proposals.map(id => `${x}: ${rule(id).short}`))], rows: D.dollars.readings.map(r => [r.name, ...D.proposals.map(id => `${paidIn(id, r.id)} de ${COUNT.all}; en bolivianos, ${paidIn(id, r.id, "BOB")}`), ...D.proposals.map(id => `${pct(reading1(id, r.id, SRI).broken_share, 2)}; en bolivianos, ${pct(reading1(id, r.id, SRI, "BOB").broken_share, 2)}`)])};
  const step = (title, ...kids) => h("li", {}, h("h3", {}, title), ...kids);
  const assumed = {caption: "Lo que se supuso y de dónde salió", head: ["Supuesto", "Valor", "De dónde salió"], rows: D.assumptions, words: true};
  return [h("h1", {tabIndex: -1}, "Cómo se hicieron los estudios"), h("p.lead", {}, "La idea es la de un simulador de vuelo: antes de poner una regla en el país, se la hace volar por miles de futuros inventados, buenos y malos, para ver cuándo se cae."),
    h("ol.method", {},
      step("Se juntaron los datos", h("p", {}, `Lo único observado con una historia larga es el precio mensual del diésel en la costa del Golfo de Estados Unidos: ${num(proxy.observations)} meses, de ${proxy.first.slice(0, 4)} a ${proxy.last.slice(0, 4)}. No es la cotización legal, que es de pago, pero se le parece. Todo lo demás son datos de prensa, de entidades oficiales o supuestos. Abajo están uno por uno.`)),
      step(`Se armaron ${num(D.paths)} futuros`, h("p", {}, "Imagina que cada cambio mensual del pasado es una carta. Se sacan al azar grupos de seis meses seguidos y se ponen uno tras otro hasta completar tres años. Así salen futuros con subidas y bajadas tan bruscas como las que ya ocurrieron. El dólar, su escasez y el flete se mueven con reglas supuestas, porque no hay historia que alcance.")),
      step("Se vivió cada futuro día por día", h("p", {}, "Cada día el simulador vende diésel, usa o llena el fondo, pide barcos, espera su llegada, paga a los proveedores a 120 días y revisa cuántos dólares se pueden comprar. Cada mes la regla fija el precio con lo que se sabía ese día, sin mirar el futuro. Todas las reglas pasan por los mismos futuros, para que la comparación sea justa.")),
      step("Se tomaron dos pruebas a cada regla", h("div.half", {},
        h("div.card", {}, h("h4", {}, "¿El fondo paga a tiempo?"), h("p", {}, `Se atrasa si debe más de Bs 10 millones después de la fecha. Aprueba si eso pasa en menos de 1 de cada 100 futuros. Se exige un margen, por si las ${num(D.paths)} pruebas tuvieron suerte.`)),
        h("div.card", {}, h("h4", {}, "¿Falta más diésel que con las otras?"), h("p", {}, "Se compara con la regla que deja menos diésel sin entregar en la misma situación. Aprueba si la diferencia es de medio punto porcentual o menos. Aprobar no quiere decir que alcance el diésel: a veces falta con todas. Esta prueba se tomó con el fondo en bolivianos y un solo supuesto sobre los dólares. Al fondo en dólares solo se le exige pagar a tiempo.")))),
      step("Se escribieron las reglas del juego antes de jugar", h("p", {}, "Las reglas, los montos y los límites se guardaron con fecha en un repositorio público antes de correr la prueba final. Así nadie puede acomodarlos para que salgan bien. Después el dueño del proyecto escribió 15 crisis nuevas y se corrieron sin cambiar nada, con el fondo en bolivianos. El fondo en dólares vino más tarde y se probó con las mismas crisis. Se muestran todos los resultados, también los malos.")),
      step("Se revisó la cuenta", h("p", {}, "Los resultados se guardan con una huella digital que cambia si se toca una sola cifra, y esta página la comprueba antes de abrir. Partes del cálculo se repitieron con un segundo programa, escrito aparte. Cualquiera puede descargar el código y repetirlo. ", b("Lo que falta: "), "que lo revise un especialista ajeno al proyecto."))),
    h("h2", {}, "Los diez estudios, en pocas líneas"),
    h("div.studies", {}, studies.map(([id, ask, how, found]) => h("article", {}, h("h3", {}, ask), h("p", {}, b("Cómo: "), how), h("p", {}, b("Resultado: "), found), h("p.note", {}, h("a", {href: REPO + byId(D.sources, id).path, rel: "noopener"}, `Evidencia: corrida ${run(id)}`))))),
    h("h2", {}, "Cuánto diésel faltaría: por qué no se sabe"),
    h("p", {}, "Los primeros estudios suponían que, cuando bajan las reservas del Banco Central, se pueden comprar menos dólares para diésel. Al comparar ese supuesto con el pasado, falló en 2025: permitía mucho menos de lo que Bolivia gastó. Se probaron entonces otros tres."),
    table(dollars), h("p", {}, "Los tres nuevos se acercan a lo que pasó, pero dan respuestas muy distintas para el futuro. Por eso esta página muestra un rango y no una cifra. Para comparar reglas importa menos: con los cuatro supuestos el fondo casi no cambia el diésel que falta."),
    h("h3", {}, "Lo que sí cambia para el fondo"), h("p", {}, "Guardar dólares protege al fondo en tres de los cuatro supuestos. Si siempre hay los mismos pocos dólares, no: el fondo se los vende al importador y termina con bolivianos."), table(guard),
    h("p.note", {}, `${origin("TODAY")} ${origin("TODAY_DOLLAR")} ${origin("DOLLAR_LIMIT")} Los de USD 4,5 y 4,9 millones se calcularon con datos de 2023 y 2024. Parte del gasto fue a crédito.`),
    h("h2", {}, "Lo que se supuso"), h("p", {}, "Un modelo es tan bueno como sus supuestos. Si uno de estos números está mal, los resultados cambian."), table(assumed),
    h("h2", {}, "Lo que falta"), h("dl", {}, D.gaps.map(([x, y]) => [h("dt", {}, x), h("dd", {}, y)])),
    h("h2", {}, "Palabras que se usan aquí"), h("dl", {}, D.glossary.map(([x, y]) => [h("dt", {}, x), h("dd", {}, y)]))];
}

function explorar() {
  return [h("h1", {tabIndex: -1}, "Explorar los datos"), h("p.lead", {}, "Cinco herramientas para quien quiere ver más. Si es tu primera visita, empieza por ", h("a", {href: "#historia"}, "la historia"), "."),
    h("div.tools", {}, TOOLS.map(([id, ask, text]) => h("a.card", {href: "#" + id}, b(ask), h("span", {}, text))))];
}
const TOOLS = [["planificar", "¿Cuánto debo presupuestar para diésel?", "Escribe tus litros y tu precio. Verás cuánto puede variar el gasto a 3, 6 y 12 meses."], ["crisis", "¿Qué pasaría en una crisis como la de 1973?", "Quince crisis, reales e inventadas, mes a mes."],
  ["escenario", "¿Y si pasa otra cosa?", "Arma tu propia crisis y mira qué hace cada regla."], ["comparar", "¿Dólares o bolivianos? ¿Y otras reglas?", "El fondo en dólares junto al de bolivianos, con distinto tamaño, y las catorce reglas probadas antes."], ["estudios", "¿Y los seguros, los impuestos o los vales?", "Estudios anteriores sobre otras medidas."]];
