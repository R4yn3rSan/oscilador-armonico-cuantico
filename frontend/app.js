"use strict";
const $ = (id) => document.getElementById(id);
const fmt = (v, p = 8) =>
  typeof v === "number" ? String(+v.toPrecision(p)).replace(".", ",") : v;
const icon = (name) => '<i class="icon-' + name + '"></i>';
const num = (el) =>
  el.value.trim() ? Number(el.value.replace(",", ".")) : NaN;
const rows = () => [...$("rows").children];
let data,
  frame = 0,
  playing = false,
  timer,
  updates = [],
  busy = false;

function resizeRows(n) {
  if (!Number.isInteger(n) || n < 1) return;
  const list = $("rows");
  while (list.childElementCount > n) list.lastChild.remove();
  let k = 0;
  const used = new Set(rows().map((r) => num(r.children[0])));
  while (list.childElementCount < n) {
    while (used.has(k)) k++;
    const i = list.childElementCount;
    list.insertAdjacentHTML(
      "beforeend",
      '<div class="row">' +
        ["Número cuántico", "Probabilidad", "Fase"]
          .map(
            (label, j) =>
              '<input required inputmode="decimal" aria-label="' +
              label +
              " " +
              (i + 1) +
              '" value="' +
              [k, 0, 0][j] +
              '">',
          )
          .join("") +
        "</div>",
    );
    k++;
  }
  $("count").value = n;
  validate();
}
// Desplazar el exponente evita redondear antes de que Decimal calcule el resto.
function fraction(value) {
  const [digits, exp = "0"] = value
    .trim()
    .replace(",", ".")
    .toLowerCase()
    .split("e");
  return digits + "e" + (Number(exp) - 2);
}
function validate() {
  const pert = $("pert").checked;
  if ($("lambda")) $("lambda").innerText = "";
  $("params").hidden = !pert;
  $("alpha").disabled = $("power").disabled = !pert;
  const alpha = num($("alpha")),
    b = num($("power"));
  $("risk").innerText = pert
    ? [
        alpha >= 0.3 ? "α ≥ 0,3 puede superar el régimen perturbativo." : "",
        b % 2 && alpha > 0
          ? "Potencial impar no acotado por abajo. Interpretación local."
          : "",
      ]
        .filter(Boolean)
        .join(" ")
    : "";
  $("omega").setCustomValidity(
    num($("omega")) > 0 && isFinite(num($("omega")))
      ? ""
      : "Ingresa una frecuencia positiva y finita.",
  );
  $("alpha").setCustomValidity(
    !pert || (alpha >= 0 && alpha < 1)
      ? ""
      : "Ingresa α entre 0 y 1, excluido 1.",
  );
  let rest = 100;
  const used = new Set(),
    list = rows();
  const entradas = list.map((r, i) => {
    const [level, prob, phase] = r.children,
      n = num(level);
    level.setCustomValidity(
      Number.isSafeInteger(n) && n >= 0 && !used.has(n)
        ? ""
        : "Usa números enteros no negativos sin repetir.",
    );
    used.add(n);
    phase.readOnly = n === 0;
    if (n === 0) phase.value = 0;
    phase.setCustomValidity(
      isFinite(num(phase)) ? "" : "Ingresa una fase finita.",
    );
    prob.readOnly = i === list.length - 1;
    if (prob.readOnly) prob.value = rest >= 0 ? fmt(rest, 15) : "";
    const p = num(prob);
    prob.setCustomValidity(
      p >= 0 && p <= rest + 1e-12 ? "" : "Revisa la probabilidad disponible.",
    );
    rest = +(rest - p).toPrecision(15);
    if (Math.abs(rest) < 1e-12) rest = 0;
    return {
      n,
      P: prob.readOnly ? null : fraction(prob.value),
      fase: num(phase),
    };
  });
  $("sum").className = rest === 0 ? "" : "error";
  $("sum").innerHTML =
    rest === 0
      ? "<span>Probabilidad total</span><span>✓ 100 %</span>"
      : "Revisa las probabilidades";
  $("minus").disabled = list.length <= 1;
  return {
    entradas,
    omega: num($("omega")),
    b: pert ? b : null,
    alpha: pert ? alpha : 0,
    ciclos: num($("cycles")),
  };
}
$("config").oninput = () => {
  validate();
  if (data)
    $("status").innerText =
      "Cambios pendientes. Pulsa Simular para aplicarlos.";
};
$("count").onchange = () => resizeRows(num($("count")));
for (const [id, d] of [
  ["plus", 1],
  ["minus", -1],
])
  $(id).onclick = () => {
    resizeRows(rows().length + d);
    $("config").oninput();
  };
function defaults() {
  HTMLFormElement.prototype.reset.call($("config"));
  $("rows").replaceChildren();
  resizeRows(3);
  rows()[0].children[1].value = 50;
  rows()[1].children[1].value = 30;
  rows()[1].children[2].value = "1,2";
  rows()[2].children[2].value = "2,4";
  $("loop").checked = true;
  $("speed").value = 1;
  run();
}
$("reset").onclick = defaults;
$("config").onsubmit = (e) => {
  e.preventDefault();
  run();
};
async function run() {
  if (busy) return;
  const request = validate();
  if (!$("config").reportValidity()) return;
  pause();
  busy = true;
  $("config").inert = true;
  $("status").innerText = "Calculando la evolución…";
  try {
    const response = await fetch("/api/simular", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(request),
    });
    if (!response.ok) throw Error((await response.json()).detail);
    data = await response.json();
    frame = 0;
    $("alerts").innerText = data.avisos.join("\n");
    $("lambda").innerText = data.b ? "λ = " + fmt(data.lambda_val) : "";
    $("slider").max = data.tiempos.length - 1;
    $("badge").innerText = data.b
      ? "H₀ y H · Con perturbación"
      : "H₀ · Sin perturbación";
    const metrics = [
      ["waves", "Frecuencia ω", data.omega, "#097d76", "#def7f3"],
      ["timer", "Periodo T", data.T, "#376ad2", "#e9f0ff"],
      ["activity", "Tiempo total", data.tiempos.at(-1), "#7756bb", "#f1edff"],
      ["zap", "Energía ⟨H⟩(0)", active().energias.H[0], "#b87417", "#fff3dc"],
    ];
    $("metrics").innerHTML = metrics
      .map(
        ([i, label, v, c, bg]) =>
          '<div class="card metric" style="--c:' +
          c +
          ";--bg:" +
          bg +
          '">' +
          icon(i) +
          "<div><span>" +
          label +
          "</span><strong>" +
          fmt(v, 6) +
          "</strong></div></div>",
      )
      .join("");
    tables();
    await plots();
    displayTime();
    $("status").innerText = "";
  } catch (e) {
    $("status").innerText =
      e instanceof TypeError
        ? "No se pudo cargar la simulación. Revisa el servidor local."
        : e.message;
    console.error(e);
  } finally {
    busy = false;
    $("config").inert = false;
  }
}
const active = () => data.modelos.H || data.modelos.H0;
const teal = "#008e85",
  blue = "#2864ce",
  purple = "#8754bf",
  slate = "#647895",
  coral = "#d35648";
function trace(x, y, name, color, dash = "solid", fill = false) {
  return {
    x,
    y,
    name,
    type: "scatter",
    mode: "lines",
    line: { color, dash, width: dash === "solid" ? 2.5 : 1.8, simplify: false },
    fill: fill ? "tozeroy" : "none",
    fillcolor: color + "19",
    hovertemplate: "%{x:.6g} · %{y:.7g}<extra>" + name + "</extra>",
  };
}
function graph(parent, title) {
  const el = document.createElement("article");
  el.className = "card graph";
  el.innerHTML = "<h3>" + title + '</h3><div class="plot"></div>';
  $(parent).append(el);
  return el.lastChild;
}
function draw(el, traces, x, y, yrange, xrange, extra = {}) {
  const axis = (title, range) => ({
    title: { text: title, standoff: 6, font: { size: 12 } },
    range,
    gridcolor: "#e6edf3",
    zerolinecolor: "#b5c6d5",
    nticks: 6,
    automargin: true,
  });
  return Plotly.newPlot(
    el,
    traces,
    {
      margin: { l: 52, r: 16, b: 44, t: 12 },
      showlegend: true,
      legend: {
        orientation: "h",
        x: 0,
        y: 1.04,
        yanchor: "bottom",
        font: { size: 11 },
      },
      font: { family: "Segoe UI, Arial", size: 11, color: "#475f78" },
      separators: ",.",
      xaxis: axis(x, xrange),
      yaxis: axis(y, yrange),
      ...extra,
    },
    {
      responsive: true,
      displaylogo: false,
      locale: "es",
      modeBarButtonsToRemove: ["select2d", "lasso2d"],
      toImageButtonOptions: {
        scale: 2,
        filename: el.previousSibling.innerText,
      },
    },
  );
}
const labels = {
  posicion: "Posición promedio",
  momento: "Momento promedio",
  dx: "Incertidumbre en posición",
  dp: "Incertidumbre en momento",
  producto: "Producto de incertidumbres",
  H1: "Energía promedio de la perturbación",
};
const symbols = {
  posicion: "⟨x⟩",
  momento: "⟨p⟩",
  dx: "Δx",
  dp: "Δp",
  producto: "Δx Δp",
  H1: "⟨H₁⟩",
};
async function plots() {
  updates = [];
  document.querySelectorAll(".plot").forEach((el) => Plotly.purge(el));
  $("graphs").replaceChildren();
  $("initial").replaceChildren();
  const {
    x,
    tiempos: t,
    modelos: { H0: ref, H },
    fundamental,
    rango,
    anotacion,
    limite,
  } = data;
  const main = active(),
    name = H ? "H" : "H₀",
    jobs = [];
  for (const density of [true, false]) {
    const el = graph(
      "graphs",
      density ? "Densidad de probabilidad" : "Función de onda compleja",
    );
    const series = density
      ? [[main.rho, name, teal, "solid", true]]
      : [
          [main.real, "Real · " + name, blue],
          [main.imag, "Imaginaria · " + name, purple],
        ];
    if (H)
      series.push(
        ...(density
          ? [[ref.rho, "H₀", slate, "dash"]]
          : [
              [ref.real, "Real · H₀", "#168c99", "dash"],
              [ref.imag, "Im. · H₀", "#d97339", "dash"],
            ]),
      );
    const traces = series.map(([ys, ...opts]) => trace(x, ys[0], ...opts));
    if (density) traces.push(trace(x, ref.rho[0], "t = 0", slate, "dot"));
    const amp = data.escala[density ? "rho" : "psi"];
    jobs.push(
      draw(
        el,
        traces,
        "Posición x",
        density ? "|Ψ(x,t)|²" : "Ψ(x,t)",
        [density ? 0 : -amp, amp],
        [x[0], x.at(-1)],
      ),
    );
    updates.push((i) =>
      Plotly.restyle(
        el,
        { y: series.map(([ys]) => ys[i]) },
        series.map((_, k) => k),
      ),
    );
  }
  for (const key of [
    "posicion",
    "dx",
    "dp",
    "producto",
    ...(H ? ["H1"] : []),
  ]) {
    const energy = key === "H1",
      el = graph("graphs", labels[key]);
    const y = energy ? H.energias.H1 : main.obs[key];
    const traces = [trace(t, y, energy ? "⟨H₁⟩" : name, teal)];
    if (H && !energy) traces.push(trace(t, ref.obs[key], "H₀", slate, "dash"));
    if (energy || key === "producto")
      traces.push(
        trace(
          [0, t.at(-1)],
          Array(2).fill(energy ? 0 : limite),
          energy ? "Cero" : "Límite ℏ/2",
          "#536174",
          "dot",
        ),
      );
    const values = traces.flatMap((tr) => tr.y);
    const lo = Math.min(...values),
      hi = Math.max(...values),
      pad = Math.max(
        0.12 * (hi - lo),
        0.04 * Math.max(Math.abs(lo), Math.abs(hi)),
        energy ? 0.0001 : 0.02,
      );
    const range = [lo - pad, hi + pad],
      idx = traces.length;
    traces.push(
      {
        x: [0, 0],
        y: range,
        mode: "lines",
        line: { width: 1, color: coral },
        showlegend: false,
        hoverinfo: "skip",
      },
      {
        x: [0],
        y: [y[0]],
        mode: "markers",
        marker: { color: coral, size: 8 },
        showlegend: false,
        name: symbols[key],
      },
    );
    const shapes = data.fidelidades["Tiempo kT"]
      .slice(1)
      .map((x) => ({
        type: "line",
        x0: x,
        x1: x,
        yref: "paper",
        y0: 0,
        y1: 1,
        layer: "below",
        line: { width: 1, color: "#bccbdb" },
      }));
    jobs.push(
      draw(el, traces, "Tiempo físico t", symbols[key], range, [0, t.at(-1)], {
        shapes,
      }),
    );
    updates.push((i) =>
      Plotly.restyle(el, { x: [[t[i], t[i]], [t[i]]], y: [range, [y[i]]] }, [
        idx,
        idx + 1,
      ]),
    );
  }
  if (H)
    $("graphs").insertAdjacentHTML(
      "beforeend",
      '<div class="card report"><h3>Balance de energía sobre H</h3><div id="balance"></div><small>⟨H⟩ = ⟨H₀⟩ + ⟨H₁⟩. Cada contribución puede variar. La energía total debe conservarse.</small></div>',
    );
  jobs.push(
    draw(
      graph("initial", "Estado fundamental · H₀"),
      [trace(x, fundamental, "ψ₀", blue)],
      "Posición x",
      "ψ₀(x)",
      null,
      [-rango, rango],
      {
        annotations: [
          {
            xref: "paper",
            yref: "paper",
            x: 1,
            y: 1,
            showarrow: false,
            align: "right",
            text: anotacion
              .map((v, i) => ["E₀", "Δx", "Δp"][i] + " = " + fmt(v, 5))
              .join("<br>"),
          },
        ],
      },
    ),
  );
  jobs.push(
    draw(
      graph("initial", "Superposición inicial"),
      [trace(x, ref.rho[0], "t = 0", teal, "solid", true)],
      "Posición x",
      "|Ψ(x,0)|²",
    ),
  );
  await Promise.all(jobs);
}
function table(headers, body) {
  return (
    "<table><thead><tr>" +
    headers.map((h) => "<th>" + h + "</th>").join("") +
    "</tr></thead><tbody>" +
    body
      .map(
        (row) =>
          "<tr>" +
          row.map((v) => "<td>" + fmt(v, 10) + "</td>").join("") +
          "</tr>",
      )
      .join("") +
    "</tbody></table>"
  );
}
function columns(obj) {
  return table(
    Object.keys(obj),
    Object.values(obj)[0].map((_, i) =>
      Object.values(obj).map((col) => col[i]),
    ),
  );
}
function tables() {
  const d = data,
    a = active();
  $("results").replaceChildren();
  function report(title, html, note = "", wide = false) {
    $("results").insertAdjacentHTML(
      "beforeend",
      '<article class="card report ' +
        (wide ? "wide" : "") +
        '"><h3>' +
        title +
        "</h3>" +
        html +
        (note ? "<small>" + note + "</small>" : "") +
        "</article>",
    );
  }
  report(
    "Estados ingresados",
    table(
      ["n", "P (%)", "φ (rad)", "Eₙ⁽⁰⁾"],
      d.entradas.map((e, i) => [e.n, d.porcentajes[i], e.fase, d.niveles[i]]),
    ),
  );
  report(
    "Parámetros",
    table(
      ["Magnitud", "Valor"],
      [
        ["Modelo", d.b ? "H frente a H₀" : "H₀"],
        ["Frecuencia angular ω", d.omega],
        ["Ciclos", d.ciclos],
        ["Periodo T", d.T],
        ["Tiempo final", d.tiempos.at(-1)],
        ...(d.b
          ? [
              ["Potencia b", d.b],
              ["Intensidad α", d.alpha],
              ["Coeficiente λ", d.lambda_val],
            ]
          : []),
      ],
    ),
  );
  report(
    "Observables · " + (d.b ? "H" : "H₀"),
    '<div id="observables"></div>',
    "Extremos sobre las muestras temporales. Límite ℏ/2 = " + fmt(d.limite),
    true,
  );
  report(
    "Energías sobre el estado evolucionado con " + (d.b ? "H" : "H₀"),
    '<div id="energies"></div>',
    "Referencia sin perturbación ⟨H₀⟩ = " +
      fmt(d.modelos.H0.energias.H0[0]) +
      " (constante).",
    true,
  );
  report(
    "Diagnósticos numéricos",
    table(
      ["Magnitud", "Valor"],
      [
        ["Integral inicial |Ψ|²", d.norma],
        ["Norma espacial mínima", a.extremos.norma[0]],
        ["Norma espacial máxima", a.extremos.norma[1]],
        ["Máx. |⟨H⟩(t) − ⟨H⟩(0)|", d.error_energia],
        ...(d.b
          ? [["Diferencia máxima al ampliar la base", d.error_base]]
          : []),
      ],
    ),
    "La sensibilidad a la base es un diagnóstico parcial de convergencia.",
  );
  report(
    "Recurrencias armónicas · H₀",
    columns(d.recurrencias),
    "El retorno físico permite una fase global. El retorno complejo exige la misma función de onda.",
  );
  report(
    "Fidelidad por ciclo",
    columns(d.fidelidades),
    "Las muestras kT no implican retornos exactos para H ni descartan retornos en otros instantes.",
    true,
  );
}
function displayTime() {
  const d = data,
    i = frame,
    a = active(),
    ratio = d.razon[i];
  $("slider").value = i;
  $("time").innerHTML =
    "<b>t = " +
    fmt(d.tiempos[i], 5) +
    "</b>    ·    t/T = " +
    fmt(ratio, 5) +
    "    ·    Ciclo " +
    Math.min(d.ciclos, 1 + Math.floor(ratio + 1e-10)) +
    "/" +
    d.ciclos;
  $("observables").innerHTML = table(
    ["Magnitud", "Inicial", "Actual", "Mínimo", "Máximo"],
    Object.entries({ ...a.obs, norma: a.norma_espacial }).map(([k, v]) => [
      k === "norma" ? "Integral |Ψ|²" : labels[k] + " " + symbols[k],
      v[0],
      v[i],
      ...a.extremos[k],
    ]),
  );
  const rows = ["H0", "H1", "H"].map((k, j) => [
    d.tabla_energia.Magnitud[j],
    a.energias[k][0],
    a.energias[k][i],
    a.energias[k].at(-1),
    ...a.extremos[k],
  ]);
  $("energies").innerHTML = table(
    ["Magnitud", "Inicial", "Actual", "Final", "Mínimo", "Máximo"],
    rows,
  );
  if (d.b)
    $("balance").innerHTML = table(
      ["Magnitud", "Inicial", "Actual", "Final"],
      rows.map((r) => r.slice(0, 4)),
    );
}
function show(i) {
  if (!data || busy) return;
  frame = Math.min(Math.max(i, 0), data.tiempos.length - 1);
  displayTime();
  return Promise.all(updates.map((fn) => fn(frame)));
}
function pause() {
  playing = false;
  clearTimeout(timer);
  $("play").innerHTML = icon("play");
  $("play").title = "Reproducir";
}
let deadline;
function schedule() {
  if (!playing) return;
  const d = data;
  deadline = Math.max(
    performance.now(),
    deadline + (1000 * d.duracion) / (d.cuadros.length - 1) / num($("speed")),
  );
  timer = setTimeout(async () => {
    const next = d.cuadros.find((v) => v > frame);
    await show(next ?? 0);
    if (frame === d.tiempos.length - 1 && !$("loop").checked) pause();
    schedule();
  }, deadline - performance.now());
}
$("play").onclick = () => {
  if (!data || busy) return;
  if (playing) return pause();
  if (frame === data.tiempos.length - 1) show(0);
  deadline = performance.now();
  playing = true;
  $("play").title = "Pausar";
  $("play").innerHTML = icon("pause");
  schedule();
};
for (const [id, step] of [
  ["restart", 0],
  ["prev", -1],
  ["next", 1],
]) {
  $(id).onclick = () => {
    pause();
    show(step ? frame + step : 0);
  };
}
$("slider").oninput = () => {
  pause();
  show(num($("slider")));
};
$("read").onclick = () => $("theory").showModal();
$("closeTheory").onclick = () => $("theory").close();
fetch("theory.html")
  .then((r) => r.text())
  .then((html) => {
    $("lesson").innerHTML = html;
    renderMathInElement($("lesson"));
  });
defaults();
