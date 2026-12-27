/* Modelo ROOT — aula interactiva. Vanilla JS, sin build ni CDN externos.
   Funciona servida en / o bajo una subruta (p. ej. /root/ tras nginx):
   todas las llamadas a la API son relativas. */
"use strict";

/* ================= funciones puras (probables en Node) ================= */

// --- Tokenizador BPE byte-level (formato tokenizer.json de HF tokenizers) ---
function bytesToUnicodeMap() {
  const bs = [];
  for (let i = 33; i <= 126; i++) bs.push(i);
  for (let i = 161; i <= 172; i++) bs.push(i);
  for (let i = 174; i <= 255; i++) bs.push(i);
  const cs = bs.slice();
  let n = 0;
  for (let b = 0; b < 256; b++) {
    if (!bs.includes(b)) { bs.push(b); cs.push(256 + n); n++; }
  }
  const map = {};
  bs.forEach((b, i) => { map[b] = String.fromCharCode(cs[i]); });
  return map;
}
const BYTE_TO_UNICODE = bytesToUnicodeMap();
const UNICODE_TO_BYTE = {};
Object.entries(BYTE_TO_UNICODE).forEach(([b, ch]) => { UNICODE_TO_BYTE[ch] = Number(b); });

const PRETOKEN_RE = /'s|'t|'re|'ve|'m|'ll|'d| ?\p{L}+| ?\p{N}+| ?[^\s\p{L}\p{N}]+|\s+(?!\S)|\s+/gu;

function createBpeTokenizer(tokenizerJson) {
  const model = tokenizerJson.model || {};
  const vocab = model.vocab || {};
  const merges = model.merges || [];
  const ranks = new Map();
  merges.forEach((m, i) => {
    const pair = Array.isArray(m) ? m : splitMerge(m);
    if (pair) ranks.set(pair[0] + "" + pair[1], i);
  });
  const added = (tokenizerJson.added_tokens || [])
    .filter((t) => t && t.content)
    .sort((a, b) => b.content.length - a.content.length);

  function splitMerge(m) {
    // Formato clásico: "piezaA piezaB" (las piezas no contienen espacios
    // literales: el espacio es el carácter byte-level 'Ġ').
    const idx = m.indexOf(" ");
    if (idx < 0) return null;
    return [m.slice(0, idx), m.slice(idx + 1)];
  }

  function bpeWord(chars) {
    let word = chars.slice();
    while (word.length > 1) {
      let bestRank = Infinity, bestPair = null;
      for (let i = 0; i < word.length - 1; i++) {
        const rank = ranks.get(word[i] + "" + word[i + 1]);
        if (rank !== undefined && rank < bestRank) {
          bestRank = rank; bestPair = [word[i], word[i + 1]];
        }
      }
      if (!bestPair) break;
      const merged = [];
      for (let i = 0; i < word.length; i++) {
        if (i < word.length - 1 && word[i] === bestPair[0] && word[i + 1] === bestPair[1]) {
          merged.push(word[i] + word[i + 1]); i++;
        } else merged.push(word[i]);
      }
      word = merged;
    }
    return word;
  }

  function encodeChunk(text, out) {
    const pretokens = text.match(PRETOKEN_RE) || [];
    const encoder = new TextEncoder();
    for (const pre of pretokens) {
      const bytes = encoder.encode(pre);
      const chars = Array.from(bytes, (b) => BYTE_TO_UNICODE[b]);
      for (const piece of bpeWord(chars)) {
        out.push({ piece, id: vocab[piece] !== undefined ? vocab[piece] : null, text: decodePiece(piece) });
      }
    }
  }

  function decodePiece(piece) {
    const bytes = [];
    for (const ch of piece) {
      if (UNICODE_TO_BYTE[ch] !== undefined) bytes.push(UNICODE_TO_BYTE[ch]);
      else return piece; // pieza especial o no byte-level: tal cual
    }
    return new TextDecoder("utf-8", { fatal: false }).decode(new Uint8Array(bytes));
  }

  function encode(text) {
    const out = [];
    let rest = String(text);
    while (rest.length > 0) {
      let hit = null, hitAt = -1;
      for (const t of added) {
        const at = rest.indexOf(t.content);
        if (at >= 0 && (hitAt < 0 || at < hitAt)) { hit = t; hitAt = at; }
      }
      if (!hit) { encodeChunk(rest, out); break; }
      if (hitAt > 0) encodeChunk(rest.slice(0, hitAt), out);
      out.push({ piece: hit.content, id: hit.id !== undefined ? hit.id : (vocab[hit.content] ?? null), text: hit.content });
      rest = rest.slice(hitAt + hit.content.length);
    }
    return out;
  }

  return { encode, vocabSize: Object.keys(vocab).length, mergesCount: merges.length };
}

// --- Arquitectura: parámetros exactos (Llama, GQA, SwiGLU, embeddings atados) ---
function architectureParams(cfg) {
  const headDim = Math.round(cfg.dim / cfg.headsQ);
  const embeddings = cfg.vocab * cfg.dim;
  const attnQ = cfg.dim * cfg.headsQ * headDim;
  const attnK = cfg.dim * cfg.headsKV * headDim;
  const attnV = attnK;
  const attnO = attnQ;
  const attention = attnQ + attnK + attnV + attnO;
  const mlp = 3 * cfg.dim * cfg.mlp; // SwiGLU: gate + up + down
  const norms = 2 * cfg.dim;
  const perLayer = attention + mlp + norms;
  const layersTotal = perLayer * cfg.layers;
  const finalNorm = cfg.dim;
  const total = embeddings + layersTotal + finalNorm;
  const kvCacheBytesFp16 = cfg.layers * cfg.headsKV * headDim * 2 * 2 * cfg.context;
  return { headDim, embeddings, attention, mlp, norms, perLayer, layersTotal, finalNorm, total, kvCacheBytesFp16 };
}
const ROOT_CFG = { layers: 12, dim: 896, vocab: 32768, context: 1024, headsQ: 14, headsKV: 7, mlp: 2688 };
const ALT_CFG = { layers: 12, dim: 768, vocab: 32768, context: 1024, headsQ: 12, headsKV: 6, mlp: 2304 };

if (typeof module !== "undefined" && module.exports) {
  module.exports = { createBpeTokenizer, architectureParams, ROOT_CFG, ALT_CFG };
}

/* ================= aplicación en el navegador ================= */
if (typeof document !== "undefined") {

const $ = (sel) => document.querySelector(sel);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const fmt = (n) => n === null || n === undefined || Number.isNaN(n) ? "—" : Math.round(n).toLocaleString("es-ES");
const fmtMB = (bytes) => bytes >= 1e9 ? (bytes / 1e9).toFixed(2) + " GB" : (bytes / 1e6).toFixed(0) + " MB";

let lang = localStorage.getItem("root-lang") || "es";
const t = (obj) => (typeof obj === "string" ? obj : obj[lang] || obj.es || "");

const STR = {
  nav_cockpit: { es: "Cabina", en: "Cockpit" },
  nav_chat: { es: "Chat", en: "Chat" },
  nav_lessons: { es: "Lecciones", en: "Lessons" },
  nav_tokenizer: { es: "Tokenizador", en: "Tokenizer" },
  nav_architecture: { es: "Arquitectura", en: "Architecture" },
  nav_lab: { es: "Laboratorio", en: "Lab" },
  nav_simulations: { es: "Simulaciones", en: "Simulations" },
  nav_diary: { es: "Diario", en: "Diary" },
  hero_sub: {
    es: "Un modelo de lenguaje bilingüe español-inglés de unos 145 millones de parámetros, entrenado desde cero — y un aula para entender, paso a paso, cómo se elabora.",
    en: "A bilingual Spanish-English language model of about 145 million parameters, trained from scratch — and a classroom to understand, step by step, how it is made."
  },
  hero_note_pending: {
    es: "Estado honesto: el entrenamiento está pendiente. El aula ya funciona entera: lecciones, simulaciones y laboratorios que se activarán con los datos reales.",
    en: "Honest state: training is pending. The classroom already works in full: lessons, simulations and labs that will switch on with the real data."
  },
  hero_note_running: {
    es: "El entrenamiento está en curso: la cabina muestra los datos reales del proceso.",
    en: "Training is under way: the cockpit shows the real process data."
  },
  hero_note_finished: {
    es: "Entrenamiento terminado: la cabina y el laboratorio muestran el modelo real.",
    en: "Training finished: the cockpit and the lab show the real model."
  },
  cockpit_intro: {
    es: "El estado real del proceso, leído de los ficheros del servidor. Sin datos inventados: lo que aún no existe se dice tal cual.",
    en: "The real state of the process, read from the server files. No invented data: what does not exist yet is said as it is."
  },
  phases_title: { es: "Fases del proyecto", en: "Project phases" },
  loss_title: { es: "Curva de pérdida (validación ES / EN)", en: "Loss curve (ES / EN validation)" },
  progress_title: { es: "Tu progreso formativo", en: "Your learning progress" },
  chat_intro: {
    es: "Habla con el modelo y mira cómo responde, token a token. El historial se guarda solo en este navegador, sin cuentas. La cabecera dice qué checkpoint responde y si ya obedece instrucciones o todavía solo continúa texto.",
    en: "Talk to the model and watch how it answers, token by token. History is stored only in this browser, no accounts. The header says which checkpoint is answering and whether it already follows instructions or still only continues text."
  },
  lessons_intro: {
    es: "Bloques cortos autocontenidos: apertura, ideas en lenguaje llano, números reales, una predicción antes de ver la respuesta y un resumen de cierre. Pausa entre lecciones: continúa cuando quieras.",
    en: "Short self-contained blocks: opening, ideas in plain language, real numbers, a prediction before seeing the answer, and a closing summary. Pause between lessons: continue whenever you like."
  },
  tokenizer_intro: {
    es: "Escribe texto en español o inglés y mira cómo lo trocea el tokenizador BPE de ROOT, pieza a pieza, con sus identificadores. Compara el coste del mismo significado en los dos idiomas.",
    en: "Write text in Spanish or English and see how ROOT's BPE tokenizer chops it, piece by piece, with their ids. Compare the cost of the same meaning in both languages."
  },
  architecture_intro: {
    es: "Mueve las medidas y recalcula en vivo: parámetros exactos, memoria en fp16/Q8/Q4, coste de entrenamiento e inferencia. Los botones cargan la referencia real de ROOT y la alternativa de reserva.",
    en: "Move the measurements and recalculate live: exact parameters, fp16/Q8/Q4 memory, training and inference cost. The buttons load ROOT's real reference and the fallback alternative."
  },
  lab_intro: {
    es: "Generación, comparación por checkpoint, atención y embeddings. Cada laboratorio dice con honestidad si ya está activo o qué espera para activarse.",
    en: "Generation, per-checkpoint comparison, attention and embeddings. Each lab honestly says whether it is active or what it is waiting for."
  },
  generate_title: { es: "Generación", en: "Generation" },
  checkpoint_lab_title: { es: "Generación por checkpoint", en: "Generation by checkpoint" },
  attention_title: { es: "Visor de atención", en: "Attention viewer" },
  embeddings_title: { es: "Vecinos en el espacio de embeddings", en: "Neighbours in embedding space" },
  simulations_intro: {
    es: "Simulaciones etiquetadas para tocar las ideas de las lecciones: la neurona única de tu perceptrón y el descenso de gradiente. No son el modelo real; son el banco de pruebas de los conceptos.",
    en: "Labelled simulations to touch the lessons' ideas: your perceptron's single neuron and gradient descent. They are not the real model; they are the concepts' test bench."
  },
  perceptron_title: { es: "El perceptrón: una sola neurona", en: "The perceptron: a single neuron" },
  gradient_title: { es: "Descenso de gradiente: bajar la colina", en: "Gradient descent: down the hill" },
  diary_intro: {
    es: "Las decisiones y los números reales del proyecto, día a día, escritos para repasar y grabar.",
    en: "The project's decisions and real numbers, day by day, written to review and record."
  },
  footer: { es: "Modelo ROOT · Aula interactiva · jpecina", en: "Modelo ROOT · Interactive classroom · jpecina" },
  training_pending: { es: "Entrenamiento pendiente", en: "Training pending" },
  training_running: { es: "Entrenamiento en curso", en: "Training in progress" },
  training_finished: { es: "Entrenamiento terminado", en: "Training finished" },
  status_pending_detail: {
    es: "Todavía no hay checkpoint ni métricas: el aula está lista y las lecciones previas están disponibles. Cuando el entrenamiento arranque en Kaggle, esta cabina mostrará la curva real ES/EN y las muestras por checkpoint.",
    en: "There is no checkpoint or metrics yet: the classroom is ready and the early lessons are available. When training starts on Kaggle, this cockpit will show the real ES/EN curve and per-checkpoint samples."
  },
  card_phase: { es: "Fase actual", en: "Current phase" },
  card_tokens: { es: "Tokens vistos", en: "Tokens seen" },
  card_loss_es: { es: "Pérdida validación ES", en: "ES validation loss" },
  card_loss_en: { es: "Pérdida validación EN", en: "EN validation loss" },
  card_checkpoint: { es: "Último checkpoint", en: "Last checkpoint" },
  card_model: { es: "Modelo desplegado", en: "Deployed model" },
  not_yet: { es: "aún no", en: "not yet" },
  yes: { es: "sí", en: "yes" },
  no: { es: "no", en: "no" },
  phase_done: { es: "hecha", en: "done" },
  phase_active: { es: "en curso", en: "in progress" },
  phase_todo: { es: "pendiente", en: "pending" },
  loss_empty: {
    es: "Sin métricas todavía: la curva aparecerá cuando el entrenamiento produzca su primer punto de validación. No se dibuja ninguna curva de ejemplo como si fuera real.",
    en: "No metrics yet: the curve will appear when training produces its first validation point. No example curve is drawn as if it were real."
  },
  loss_click_hint: {
    es: "Pulsa un punto de checkpoint para ver su explicación y sus muestras.",
    en: "Click a checkpoint point to see its explanation and samples."
  },
  progress_lessons: { es: "lecciones completadas", en: "lessons completed" },
  progress_predictions: { es: "predicciones acertadas", en: "predictions correct" },
  progress_local: {
    es: "Guardado solo en este navegador, sin cuentas.",
    en: "Stored only in this browser, no accounts."
  },
  lesson_ready: { es: "disponible hoy", en: "available today" },
  lesson_waiting: { es: "escrita · se activa con datos reales", en: "written · activates with real data" },
  lesson_done: { es: "completada", en: "completed" },
  predict_tag: { es: "Predice antes de ver", en: "Predict before you look" },
  predict_right: { es: "Exacto.", en: "Exactly." },
  predict_wrong: { es: "No es esa.", en: "Not that one." },
  summary_title: { es: "Resumen de cierre", en: "Closing summary" },
  pause_note: {
    es: "Pausa aquí. Cuando digas «continuar», seguimos con la siguiente lección.",
    en: "Pause here. When you say “continue”, we go on to the next lesson."
  },
  mark_done: { es: "Marcar lección completada", en: "Mark lesson completed" },
  marked_done: { es: "Lección completada ✓", en: "Lesson completed ✓" },
  next_lesson: { es: "Siguiente lección →", en: "Next lesson →" },
  simulation_badge: { es: "SIMULACIÓN", en: "SIMULATION" },
  close: { es: "Cerrar", en: "Close" },
};

const PHASES = [
  { key: "preparation", name: { es: "Preparación y aula", en: "Preparation and classroom" }, desc: { es: "Plan, aula web, datos y tokenizador en preparación.", en: "Plan, web classroom, data and tokenizer in preparation." } },
  { key: "smoke", name: { es: "Medición de humo en Kaggle", en: "Smoke measurement on Kaggle" }, desc: { es: "Sesión corta: ritmo real de tokens/s y reanudación de checkpoint.", en: "Short session: real tokens/s rate and checkpoint resume." } },
  { key: "data_tokenizer", name: { es: "Datos y tokenizador", en: "Data and tokenizer" }, desc: { es: "Mezcla bilingüe limpia, BPE de 32.768, binarios train/val ES/EN.", en: "Clean bilingual mix, 32,768 BPE, ES/EN train/val binaries." } },
  { key: "training", name: { es: "Entrenamiento base", en: "Base training" }, desc: { es: "Sesiones reanudables en Kaggle, ~3.000 M de tokens, checkpoints con muestras.", en: "Resumable Kaggle sessions, ~3 billion tokens, checkpoints with samples." } },
  { key: "tuning", name: { es: "Ajuste por instrucciones", en: "Instruction tuning" }, desc: { es: "20.000-50.000 ejemplos ES/EN, evaluación antes/después.", en: "20,000-50,000 ES/EN examples, before/after evaluation." } },
  { key: "deployment", name: { es: "Cuantización y despliegue", en: "Quantization and deployment" }, desc: { es: "GGUF Q8/Q4 en el Oracle con llama.cpp, cola de 1 y límites.", en: "GGUF Q8/Q4 on the Oracle with llama.cpp, queue of 1 and limits." } },
  { key: "evaluation", name: { es: "Evaluación y cierre", en: "Evaluation and wrap-up" }, desc: { es: "Batería fija de pruebas ES/EN y números reales finales.", en: "Fixed ES/EN test battery and final real numbers." } },
];

const state = {
  status: null, metrics: [], checkpoints: [], diary: [],
  tokenizer: null, tokenizerError: null,
  currentLesson: localStorage.getItem("root-current-lesson") || "datos",
  chartPoints: [],
};

function loadJSON(key, fallback) {
  try { return JSON.parse(localStorage.getItem(key)) ?? fallback; } catch { return fallback; }
}
function saveJSON(key, value) { localStorage.setItem(key, JSON.stringify(value)); }

function showModal(title, html) {
  $("#modal-title").textContent = title;
  $("#modal-body").innerHTML = html;
  $("#modal-backdrop").hidden = false;
  $("#modal-close").focus();
}
function hideModal() { $("#modal-backdrop").hidden = true; }
$("#modal-close").addEventListener("click", hideModal);
$("#modal-backdrop").addEventListener("click", (e) => { if (e.target.id === "modal-backdrop") hideModal(); });
document.addEventListener("keydown", (e) => { if (e.key === "Escape") hideModal(); });

async function api(path, options) {
  const resp = await fetch("api/" + path, options);
  let data = null;
  try { data = await resp.json(); } catch { /* respuesta no JSON */ }
  return { ok: resp.ok, status: resp.status, data };
}

/* ---------- cabina ---------- */
function renderNav() {
  const items = [
    ["cabina", STR.nav_cockpit], ["chat", STR.nav_chat],
    ["lecciones", STR.nav_lessons],
    ["tokenizador", STR.nav_tokenizer], ["arquitectura", STR.nav_architecture],
    ["laboratorio", STR.nav_lab], ["simulaciones", STR.nav_simulations],
    ["diario", STR.nav_diary],
  ];
  $("#main-nav").innerHTML = items.map(([id, label]) => `<a href="#${id}">${esc(t(label))}</a>`).join("");
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const key = el.getAttribute("data-i18n");
    if (STR[key]) el.textContent = t(STR[key]);
  });
  $("#hero-sub").textContent = t(STR.hero_sub);
  $("#footer-text").textContent = t(STR.footer);
  $("#lang-es").classList.toggle("active", lang === "es");
  $("#lang-en").classList.toggle("active", lang === "en");
  document.documentElement.lang = lang;
  const p = architectureParams(ROOT_CFG);
  $("#hero-badges").innerHTML = [
    `<span class="badge"><b>~145 M</b> ${lang === "es" ? "parámetros" : "parameters"} (${fmt(p.total)})</span>`,
    `<span class="badge"><b>ES / EN</b> ${lang === "es" ? "bilingüe" : "bilingual"}</span>`,
    `<span class="badge"><b>32.768</b> ${lang === "es" ? "piezas BPE" : "BPE pieces"}</span>`,
    `<span class="badge"><b>12</b> ${lang === "es" ? "capas" : "layers"} · <b>896</b> dim · <b>1.024</b> ${lang === "es" ? "contexto" : "context"}</span>`,
  ].join("");
}

function phaseName(key) {
  const ph = PHASES.find((p) => p.key === key);
  return ph ? t(ph.name) : key;
}

function renderCockpit() {
  const s = state.status || { training: "pending", phase: "preparation" };
  const trainingLabel = t(STR["training_" + s.training] || STR.training_pending);
  $("#hero-note").textContent = t(STR["hero_note_" + s.training] || STR.hero_note_pending);
  const banner = $("#status-banner");
  banner.className = "status-banner " + s.training;
  banner.innerHTML = `<span class="dot"></span><strong>${esc(trainingLabel)}</strong>` +
    (s.training === "pending" ? `<div class="muted" style="margin-top:6px">${esc(t(STR.status_pending_detail))}</div>` : "") +
    (s.message ? `<div class="muted" style="margin-top:6px">${esc(s.message)}</div>` : "");

  const ck = s.last_checkpoint;
  const cards = [
    [STR.card_phase, phaseName(s.phase), ""],
    [STR.card_tokens, s.tokens_seen ? fmt(s.tokens_seen) : t(STR.not_yet), s.step ? (lang === "es" ? "paso " : "step ") + fmt(s.step) : ""],
    [STR.card_loss_es, s.loss_es != null ? Number(s.loss_es).toFixed(3) : t(STR.not_yet), ""],
    [STR.card_loss_en, s.loss_en != null ? Number(s.loss_en).toFixed(3) : t(STR.not_yet), ""],
    [STR.card_checkpoint, ck ? esc(ck.id || ck.name || "—") : t(STR.not_yet), s.checkpoints_count ? fmt(s.checkpoints_count) + " total" : ""],
    [STR.card_model, s.model_available ? t(STR.yes) : t(STR.not_yet), s.tokenizer_available ? (lang === "es" ? "tokenizador publicado" : "tokenizer published") : (lang === "es" ? "tokenizador aún no" : "tokenizer not yet")],
  ];
  $("#status-cards").innerHTML = cards.map(([label, value, sub]) =>
    `<div class="card"><div class="label">${esc(t(label))}</div><div class="value">${value}</div>${sub ? `<div class="sub">${esc(sub)}</div>` : ""}</div>`).join("");

  const activeIdx = Math.max(0, PHASES.findIndex((p) => p.key === s.phase));
  $("#phases").innerHTML = PHASES.map((ph, i) => {
    const cls = s.training === "finished" && i <= activeIdx ? "done" : i < activeIdx ? "done" : i === activeIdx ? "active" : "";
    const stateLabel = cls === "done" ? STR.phase_done : cls === "active" ? STR.phase_active : STR.phase_todo;
    return `<li class="${cls}"><span class="num">${cls === "done" ? "✓" : i + 1}</span>
      <span><span class="phase-name">${esc(t(ph.name))}</span><br><span class="phase-desc">${esc(t(ph.desc))}</span></span>
      <span class="phase-state">${esc(t(stateLabel))}</span></li>`;
  }).join("");

  drawLossChart();
  renderProgress();
}

function drawLossChart() {
  const canvas = $("#loss-chart");
  const ctx = canvas.getContext("2d");
  const W = canvas.width, H = canvas.height;
  const padL = 56, padR = 18, padT = 26, padB = 38;
  ctx.clearRect(0, 0, W, H);
  ctx.fillStyle = "#0e1830"; ctx.fillRect(0, 0, W, H);
  const metrics = state.metrics.filter((m) => m.loss_es != null || m.loss_en != null);
  state.chartPoints = [];
  ctx.font = "13px system-ui, sans-serif";
  // leyenda
  ctx.fillStyle = "#e8a44c"; ctx.fillRect(padL, 8, 22, 3);
  ctx.fillStyle = "#9db1cf"; ctx.fillText(lang === "es" ? "Pérdida ES" : "ES loss", padL + 28, 14);
  ctx.fillStyle = "#6ec782"; ctx.fillRect(padL + 130, 8, 22, 3);
  ctx.fillStyle = "#9db1cf"; ctx.fillText(lang === "es" ? "Pérdida EN" : "EN loss", padL + 158, 14);

  if (!metrics.length) {
    ctx.strokeStyle = "#24365c"; ctx.setLineDash([5, 5]);
    ctx.strokeRect(padL, padT, W - padL - padR, H - padT - padB);
    ctx.setLineDash([]);
    ctx.fillStyle = "#9db1cf"; ctx.textAlign = "center";
    ctx.fillText(lang === "es" ? "Entrenamiento pendiente — sin métricas todavía" : "Training pending — no metrics yet", W / 2, H / 2);
    ctx.textAlign = "left";
    $("#loss-hint").textContent = t(STR.loss_empty);
    return;
  }
  $("#loss-hint").textContent = t(STR.loss_click_hint);

  const xs = metrics.map((m, i) => m.tokens_seen ?? m.step ?? i);
  const xMin = Math.min(...xs), xMax = Math.max(...xs) || 1;
  const losses = metrics.flatMap((m) => [m.loss_es, m.loss_en].filter((v) => v != null));
  let yMin = Math.min(...losses), yMax = Math.max(...losses);
  const yPad = (yMax - yMin || 1) * 0.12; yMin -= yPad; yMax += yPad;
  const X = (x) => padL + (W - padL - padR) * ((x - xMin) / ((xMax - xMin) || 1));
  const Y = (y) => padT + (H - padT - padB) * (1 - (y - yMin) / ((yMax - yMin) || 1));

  ctx.strokeStyle = "#24365c"; ctx.fillStyle = "#9db1cf"; ctx.lineWidth = 1;
  for (let i = 0; i <= 4; i++) {
    const y = yMin + (yMax - yMin) * i / 4;
    ctx.beginPath(); ctx.moveTo(padL, Y(y)); ctx.lineTo(W - padR, Y(y)); ctx.stroke();
    ctx.fillText(y.toFixed(2), 8, Y(y) + 4);
  }
  ctx.fillText(lang === "es" ? "tokens vistos →" : "tokens seen →", W - padR - 110, H - 10);
  ctx.fillText(fmt(xMin), padL, H - 10);

  const series = [["loss_es", "#e8a44c"], ["loss_en", "#6ec782"]];
  for (const [key, color] of series) {
    ctx.strokeStyle = color; ctx.lineWidth = 2.4; ctx.beginPath();
    let started = false;
    metrics.forEach((m, i) => {
      if (m[key] == null) return;
      const x = X(xs[i]), y = Y(m[key]);
      if (!started) { ctx.moveTo(x, y); started = true; } else ctx.lineTo(x, y);
    });
    ctx.stroke();
  }
  // puntos de checkpoint pulsables
  for (const ck of state.checkpoints) {
    const cx = ck.tokens_seen ?? ck.step;
    if (cx == null) continue;
    const x = X(cx);
    const near = metrics.reduce((best, m, i) => Math.abs(xs[i] - cx) < Math.abs(xs[best] - cx) ? i : best, 0);
    const yVal = metrics[near].loss_es ?? metrics[near].loss_en;
    if (yVal == null) continue;
    const y = Y(yVal);
    ctx.fillStyle = "#e8eef8"; ctx.beginPath(); ctx.arc(x, y, 6, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = "#e8a44c"; ctx.lineWidth = 2; ctx.stroke();
    state.chartPoints.push({ x, y, ck });
  }
}

$("#loss-chart").addEventListener("click", (e) => {
  const rect = e.target.getBoundingClientRect();
  const scaleX = e.target.width / rect.width, scaleY = e.target.height / rect.height;
  const mx = (e.clientX - rect.left) * scaleX, my = (e.clientY - rect.top) * scaleY;
  const hit = state.chartPoints.find((p) => Math.hypot(p.x - mx, p.y - my) < 16);
  if (hit) showCheckpointModal(hit.ck);
});

function checkpointSamplesHtml(ck) {
  const samples = ck.samples || [];
  if (!samples.length) return `<p class="muted">${lang === "es" ? "Sin muestras guardadas en este checkpoint." : "No samples stored for this checkpoint."}</p>`;
  return samples.map((s) =>
    `<div class="sample-card" style="margin-bottom:10px"><div class="prompt">${esc(s.prompt || "")}</div><div class="text">${esc(s.text || "")}</div></div>`).join("");
}

function showCheckpointModal(ck) {
  const rows = [
    [lang === "es" ? "Tokens vistos" : "Tokens seen", ck.tokens_seen != null ? fmt(ck.tokens_seen) : "—"],
    [lang === "es" ? "Paso" : "Step", ck.step != null ? fmt(ck.step) : "—"],
    [lang === "es" ? "Pérdida ES" : "ES loss", ck.loss_es != null ? Number(ck.loss_es).toFixed(3) : "—"],
    [lang === "es" ? "Pérdida EN" : "EN loss", ck.loss_en != null ? Number(ck.loss_en).toFixed(3) : "—"],
  ];
  showModal((lang === "es" ? "Checkpoint " : "Checkpoint ") + (ck.id || ck.name || ""),
    (ck.note ? `<p>${esc(ck.note)}</p>` : "") +
    `<table class="breakdown">${rows.map(([k, v]) => `<tr><td>${esc(k)}</td><td>${esc(v)}</td></tr>`).join("")}</table>` +
    `<h4>${lang === "es" ? "Muestras fijas en este punto" : "Fixed samples at this point"}</h4>` +
    checkpointSamplesHtml(ck));
}

function renderProgress() {
  const progress = loadJSON("root-progress", {});
  const predictions = loadJSON("root-predictions", {});
  const lessons = window.ROOT_LESSONS || [];
  const doneCount = lessons.filter((l) => progress[l.id]).length;
  const predValues = Object.values(predictions);
  const predRight = predValues.filter((p) => p.correct).length;
  const pct = lessons.length ? Math.round(100 * doneCount / lessons.length) : 0;
  $("#progress-panel").innerHTML = `
    <div class="progress-bar"><div style="width:${pct}%"></div></div>
    <p style="margin:10px 0 0"><strong>${doneCount}/${lessons.length}</strong> ${esc(t(STR.progress_lessons))} ·
    <strong>${predRight}/${predValues.length}</strong> ${esc(t(STR.progress_predictions))} ·
    <span class="muted">${esc(t(STR.progress_local))}</span></p>
    <div class="progress-grid">
      ${lessons.map((l) => `<div class="row"><span>${esc(t(l.title))}</span><span class="${progress[l.id] ? "check" : "pending"}">${progress[l.id] ? "✓" : "·"}</span></div>`).join("")}
    </div>`;
}

/* ---------- chat con ROOT ---------- */
/* Historial y ajustes solo en este navegador (localStorage, sin cuentas).
   Sin modelo desplegado el panel dice la verdad y el formulario queda
   desactivado: nunca se simula una respuesta como si fuera el modelo. */
let chatMessages = loadJSON("root-chat-history", []);
if (!Array.isArray(chatMessages)) chatMessages = [];
chatMessages = chatMessages.filter((m) => m && (m.role === "user" || m.role === "assistant") && typeof m.content === "string");
let chatSettings = loadJSON("root-chat-settings", {});
if (!chatSettings || typeof chatSettings !== "object") chatSettings = {};
chatSettings = {
  temperature: typeof chatSettings.temperature === "number" ? chatSettings.temperature : 0.8,
  maxTokens: typeof chatSettings.maxTokens === "number" ? chatSettings.maxTokens : 200,
  lang: chatSettings.lang === "es" || chatSettings.lang === "en" ? chatSettings.lang : null,
};
let chatBusy = false;
let chatDraft = "";
let chatStreamText = "";
let chatError = null;

const chatLang = () => chatSettings.lang || lang;
const saveChat = () => {
  saveJSON("root-chat-history", chatMessages);
  saveJSON("root-chat-settings", chatSettings);
};

function chatHeaderHtml() {
  const s = state.status || {};
  const info = s.chat || { available: !!s.model_available, instruction_tuned: false, checkpoint: null };
  if (!info.available) {
    return `<div class="honest">
      <p><strong>${lang === "es"
        ? "ROOT aún no ha nacido: el chat se activa con el primer checkpoint."
        : "ROOT has not been born yet: chat switches on with the first checkpoint."}</strong></p>
      <p>${lang === "es"
        ? "El entrenamiento está pendiente y todavía no hay ningún modelo servido al que preguntar. En cuanto el primer checkpoint se despliegue en el Oracle, esta misma ventana empezará a responder de verdad, token a token, y la cabecera dirá qué checkpoint es, en qué paso va y con qué pérdida. Mientras tanto no hay respuestas de ejemplo disfrazadas de modelo."
        : "Training is pending and there is no served model to ask yet. As soon as the first checkpoint is deployed on the Oracle, this very window will start answering for real, token by token, and the header will say which checkpoint it is, at which step and with what loss. Meanwhile there are no example answers disguised as the model."}</p>
    </div>`;
  }
  const ck = info.checkpoint || {};
  const version = ck.id || ck.name || (lang === "es" ? "modelo desplegado (sin datos de checkpoint publicados)" : "deployed model (no checkpoint data published)");
  const bits = [`<strong>${esc(version)}</strong>`];
  if (ck.step != null) bits.push((lang === "es" ? "paso " : "step ") + fmt(ck.step));
  if (ck.tokens_seen != null) bits.push(fmt(ck.tokens_seen) + (lang === "es" ? " tokens vistos" : " tokens seen"));
  if (ck.loss_es != null) bits.push((lang === "es" ? "pérdida ES " : "ES loss ") + Number(ck.loss_es).toFixed(3));
  if (ck.loss_en != null) bits.push((lang === "es" ? "pérdida EN " : "EN loss ") + Number(ck.loss_en).toFixed(3));
  if (ck.loss != null && ck.loss_es == null && ck.loss_en == null) {
    bits.push((lang === "es" ? "pérdida " : "loss ") + Number(ck.loss).toFixed(3));
  }
  const mode = info.instruction_tuned
    ? `<span class="badge"><b>${lang === "es" ? "con ajuste por instrucciones" : "instruction-tuned"}</b></span>
       <span class="muted">${lang === "es"
         ? "Ya pasó por la fase de instrucciones: debería obedecer peticiones sencillas en ES/EN, dentro de lo que cabe en ~145 M de parámetros."
         : "It has been through the instruction phase: it should follow simple ES/EN requests, within what ~145M parameters can do."}</span>`
    : `<span class="badge"><b>${lang === "es" ? "modelo base" : "base model"}</b></span>
       <span class="muted">${lang === "es"
         ? "Ojo: es un modelo base, solo continúa texto. Puede no obedecer, cambiar de tema o inventarse la siguiente pregunta; eso también es ver cómo responde un modelo al nacer."
         : "Careful: this is a base model, it only continues text. It may not obey, may drift off topic or invent the next question; that too is seeing how a model answers when it is born."}</span>`;
  return `<div class="chat-head">
    <div class="chat-version">${bits.join(" · ")}</div>
    <div class="chat-mode">${mode}</div>
  </div>`;
}

function chatBubbleHtml(msg, index) {
  const isUser = msg.role === "user";
  const metrics = !isUser && msg.metrics ? `
    <div class="chat-metrics">${[
      msg.metrics.tokens != null ? `${fmt(msg.metrics.tokens)} tokens` : null,
      msg.metrics.tps != null ? `${msg.metrics.tps} tokens/s` : null,
      msg.metrics.elapsed != null ? `${msg.metrics.elapsed}s` : null,
    ].filter(Boolean).join(" · ")}</div>` : "";
  const trimmed = !isUser && msg.trimmed ? `
    <div class="chat-trimmed">${lang === "es"
      ? `Contexto recortado: la ventana es de 1.024 tokens, así que se dejaron fuera ${msg.dropped || "los"} mensajes más antiguos de esta conversación para que cupiera la respuesta.`
      : `Context trimmed: the window is 1,024 tokens, so ${msg.dropped || "the"} oldest messages of this conversation were left out to make room for the reply.`}</div>` : "";
  return `<div class="chat-row ${isUser ? "user" : "model"}">
    <div class="chat-bubble">
      <div class="chat-who">${isUser ? (lang === "es" ? "Tú" : "You") : "ROOT"}</div>
      <div class="chat-text">${esc(msg.content)}</div>
      ${metrics}${trimmed}
      ${isUser ? "" : `<button type="button" class="chat-copy" data-copy="${index}">${lang === "es" ? "Copiar respuesta" : "Copy reply"}</button>`}
    </div>
  </div>`;
}

function renderChat() {
  const panel = $("#chat-panel");
  if (!panel) return;
  const s = state.status || {};
  const available = !!(s.chat ? s.chat.available : s.model_available);
  const cl = chatLang();
  const suggestions = cl === "es"
    ? ["Hola, ¿qué eres?", "Explícame qué es una raíz", "Escribe un haiku sobre un brote"]
    : ["Hello, what are you?", "Explain what a root is", "Write a haiku about a sprout"];

  const history = chatMessages.length
    ? chatMessages.map(chatBubbleHtml).join("")
    : `<p class="muted chat-empty">${available
        ? (lang === "es" ? "Todavía no habéis hablado. Escribe abajo o prueba una de estas:" : "You have not talked yet. Write below or try one of these:")
        : (lang === "es" ? "Aquí aparecerá vuestra conversación cuando ROOT nazca. El historial se guardará solo en este navegador." : "Your conversation will appear here when ROOT is born. History will be stored only in this browser.")}</p>` +
      (available ? `<div class="chat-suggestions">${suggestions.map((q) =>
        `<button type="button" class="chat-chip" data-suggest="${esc(q)}">${esc(q)}</button>`).join("")}</div>` : "");

  const streaming = chatBusy ? `
    <div class="chat-row model"><div class="chat-bubble">
      <div class="chat-who">ROOT</div>
      ${chatStreamText
        ? `<div class="chat-text" id="chat-stream-text">${esc(chatStreamText.replace(/^\s+/, ""))}<span class="chat-cursor"></span></div>`
        : `<div class="chat-typing" aria-label="${lang === "es" ? "ROOT está escribiendo" : "ROOT is typing"}"><span></span><span></span><span></span></div>
           <div class="hint">${lang === "es" ? "Generando en la CPU del Oracle, token a token…" : "Generating on the Oracle CPU, token by token…"}</div>`}
    </div></div>` : "";

  const error = chatError ? `
    <div class="chat-error" role="alert"><p>${esc(chatError)}</p>
      ${available && chatMessages.length && chatMessages[chatMessages.length - 1].role === "user"
        ? `<button type="button" class="btn ghost" id="chat-retry">${lang === "es" ? "Reintentar" : "Retry"}</button>` : ""}
    </div>` : "";

  panel.innerHTML = `
    ${chatHeaderHtml()}
    <div class="chat-messages" id="chat-messages">${history}${streaming}${error}</div>
    <div class="chat-controls">
      <div class="chat-control">
        <div class="slider-row">
          <label for="chat-temp">${lang === "es" ? "Temperatura" : "Temperature"}</label>
          <input type="range" id="chat-temp" min="0" max="1.5" step="0.05" value="${chatSettings.temperature}" ${available ? "" : "disabled"}>
          <output id="chat-temp-out">${chatSettings.temperature.toFixed(2)}</output>
        </div>
        <p class="hint">${lang === "es"
          ? "Cuánto se arriesga al elegir el siguiente token: baja = más previsible y repetitivo; alta = más variado y más propenso a desbarrar."
          : "How much it risks when picking the next token: low = more predictable and repetitive; high = more varied and more likely to ramble."}</p>
      </div>
      <div class="chat-control">
        <div class="slider-row">
          <label for="chat-max">${lang === "es" ? "Longitud máxima" : "Max length"}</label>
          <input type="range" id="chat-max" min="32" max="300" step="16" value="${chatSettings.maxTokens}" ${available ? "" : "disabled"}>
          <output id="chat-max-out">${chatSettings.maxTokens} tokens</output>
        </div>
        <p class="hint">${lang === "es"
          ? "Tope de tokens de la respuesta. Comparte la ventana de 1.024 con la conversación: respuestas largas dejan menos sitio al historial."
          : "Cap on reply tokens. It shares the 1,024 window with the conversation: long replies leave less room for history."}</p>
      </div>
      <div class="chat-control chat-lang-control">
        <span class="chat-control-label">${lang === "es" ? "Idioma de la conversación" : "Conversation language"}</span>
        <div class="gate-row" style="margin:6px 0 0">
          <button type="button" data-chat-lang="es" class="${cl === "es" ? "active" : ""}">ES</button>
          <button type="button" data-chat-lang="en" class="${cl === "en" ? "active" : ""}">EN</button>
        </div>
        <p class="hint">${lang === "es"
          ? "En qué idioma se le presenta la conversación al modelo; escribe en ese idioma para darle la mejor pista."
          : "The language the conversation is presented to the model in; write in that language to give it the best cue."}</p>
      </div>
    </div>
    <div class="chat-compose">
      <label class="field" style="flex:1;margin:0"><span>${lang === "es" ? "Tu mensaje" : "Your message"}</span>
        <textarea id="chat-input" rows="2" ${available && !chatBusy ? "" : "disabled"}
          placeholder="${available
            ? (cl === "es" ? "Escribe a ROOT… (Enter para enviar, Mayús+Enter para salto de línea)" : "Write to ROOT… (Enter to send, Shift+Enter for a new line)")
            : (lang === "es" ? "El chat se activa con el primer checkpoint" : "Chat switches on with the first checkpoint")}">${esc(chatDraft)}</textarea></label>
      <div class="chat-compose-btns">
        <button type="button" class="btn" id="chat-send" ${available && !chatBusy ? "" : "disabled"}>
          ${chatBusy ? (lang === "es" ? "Generando…" : "Generating…") : (lang === "es" ? "Enviar" : "Send")}</button>
        <button type="button" class="btn ghost" id="chat-new" ${chatBusy ? "disabled" : ""}>
          ${lang === "es" ? "Conversación nueva" : "New conversation"}</button>
      </div>
    </div>
    <p class="hint" style="margin-top:10px">${lang === "es"
      ? "Cola de una generación cada vez y límites por visitante: el Oracle se comparte con otros servicios. Historial solo en este navegador, sin cuentas."
      : "Queue of one generation at a time and per-visitor limits: the Oracle is shared with other services. History only in this browser, no accounts."}</p>`;

  const box = $("#chat-messages");
  if (box) box.scrollTop = box.scrollHeight;

  panel.querySelectorAll("[data-copy]").forEach((btn) =>
    btn.addEventListener("click", async () => {
      const msg = chatMessages[Number(btn.getAttribute("data-copy"))];
      if (!msg) return;
      let ok = false;
      try { await navigator.clipboard.writeText(msg.content); ok = true; } catch { /* portapapeles no disponible */ }
      if (!ok) {
        const ta = document.createElement("textarea");
        ta.value = msg.content;
        document.body.appendChild(ta);
        ta.select();
        try { ok = document.execCommand("copy"); } catch { ok = false; }
        ta.remove();
      }
      btn.textContent = ok
        ? (lang === "es" ? "Copiado ✓" : "Copied ✓")
        : (lang === "es" ? "No se pudo copiar" : "Could not copy");
      setTimeout(() => { btn.textContent = lang === "es" ? "Copiar respuesta" : "Copy reply"; }, 2000);
    }));
  panel.querySelectorAll("[data-suggest]").forEach((btn) =>
    btn.addEventListener("click", () => {
      chatDraft = btn.getAttribute("data-suggest");
      renderChat();
      const input = $("#chat-input");
      if (input) input.focus();
    }));
  panel.querySelectorAll("[data-chat-lang]").forEach((btn) =>
    btn.addEventListener("click", () => {
      chatSettings.lang = btn.getAttribute("data-chat-lang");
      saveChat();
      renderChat();
    }));
  const temp = $("#chat-temp"), max = $("#chat-max"), input = $("#chat-input");
  if (temp) temp.addEventListener("input", (e) => {
    chatSettings.temperature = Number(e.target.value);
    $("#chat-temp-out").textContent = chatSettings.temperature.toFixed(2);
    saveChat();
  });
  if (max) max.addEventListener("input", (e) => {
    chatSettings.maxTokens = Number(e.target.value);
    $("#chat-max-out").textContent = chatSettings.maxTokens + " tokens";
    saveChat();
  });
  if (input) {
    input.addEventListener("input", (e) => { chatDraft = e.target.value; });
    input.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        sendChat(false);
      }
    });
  }
  const send = $("#chat-send");
  if (send) send.addEventListener("click", () => sendChat(false));
  const retry = $("#chat-retry");
  if (retry) retry.addEventListener("click", () => sendChat(true));
  const fresh = $("#chat-new");
  if (fresh) fresh.addEventListener("click", () => {
    if (!chatMessages.length) { chatError = null; chatDraft = ""; renderChat(); return; }
    showModal(lang === "es" ? "Conversación nueva" : "New conversation", `
      <p>${lang === "es"
        ? "Se borrará el historial guardado en este navegador. No hay copia en ningún servidor."
        : "The history stored in this browser will be deleted. There is no copy on any server."}</p>
      <div class="lesson-actions">
        <button type="button" class="btn" id="chat-new-confirm">${lang === "es" ? "Borrar y empezar de nuevo" : "Delete and start over"}</button>
        <button type="button" class="btn ghost" id="chat-new-cancel">${lang === "es" ? "Cancelar" : "Cancel"}</button>
      </div>`);
    $("#chat-new-cancel").addEventListener("click", hideModal);
    $("#chat-new-confirm").addEventListener("click", () => {
      chatMessages = [];
      chatError = null;
      chatDraft = "";
      saveChat();
      hideModal();
      renderChat();
    });
  });
}

async function sendChat(retryLast) {
  if (chatBusy) return;
  if (!retryLast) {
    const text = chatDraft.trim();
    if (!text) return;
    chatMessages.push({ role: "user", content: text });
    chatDraft = "";
    saveChat();
  }
  chatBusy = true;
  chatStreamText = "";
  chatError = null;
  renderChat();

  let meta = null;
  let done = null;
  const handleEvent = (event, data) => {
    if (event === "meta") meta = data;
    else if (event === "token" && data && data.text) {
      chatStreamText += data.text;
      const el = $("#chat-stream-text");
      if (el) {
        el.innerHTML = esc(chatStreamText.replace(/^\s+/, "")) + '<span class="chat-cursor"></span>';
        const box = $("#chat-messages");
        if (box) box.scrollTop = box.scrollHeight;
      } else {
        renderChat(); // primer token: cambia el indicador por la burbuja
      }
    } else if (event === "done") done = data;
    else if (event === "error" && data) {
      chatError = (lang === "es" ? data.message_es : data.message_en) ||
        (lang === "es" ? "Se cortó la generación a mitad." : "Generation was cut off midway.");
    }
  };
  const parseBlock = (block) => {
    let event = null, data = null;
    for (const line of block.split("\n")) {
      if (line.startsWith("event:")) event = line.slice(6).trim();
      else if (line.startsWith("data:")) {
        try { data = JSON.parse(line.slice(5).trim()); } catch { data = null; }
      }
    }
    if (event) handleEvent(event, data);
  };

  try {
    const resp = await fetch("api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        messages: chatMessages.map((m) => ({ role: m.role, content: m.content })),
        lang: chatLang(),
        temperature: chatSettings.temperature,
        max_tokens: chatSettings.maxTokens,
        stream: true,
      }),
    });
    if (!resp.ok) {
      let data = null;
      try { data = await resp.json(); } catch { /* sin JSON */ }
      chatError = (data && (lang === "es" ? data.message_es : data.message_en)) ||
        (lang === "es" ? "No se pudo generar ahora mismo." : "Could not generate right now.");
    } else if (resp.body && resp.body.getReader) {
      const reader = resp.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      for (;;) {
        const { value, done: finished } = await reader.read();
        if (finished) break;
        buffer += decoder.decode(value, { stream: true });
        let cut;
        while ((cut = buffer.indexOf("\n\n")) >= 0) {
          parseBlock(buffer.slice(0, cut));
          buffer = buffer.slice(cut + 2);
        }
      }
      if (buffer.trim()) parseBlock(buffer);
    } else {
      // Navegador sin streaming: respuesta completa de una vez.
      (await resp.text()).split("\n\n").forEach(parseBlock);
    }
  } catch {
    chatError = lang === "es" ? "Sin conexión con el servidor." : "No connection to the server.";
  }

  chatBusy = false;
  const finalText = ((done && done.text) || chatStreamText || "").replace(/^\s+/, "").trimEnd();
  if (finalText) {
    chatMessages.push({
      role: "assistant",
      content: finalText,
      metrics: done ? {
        tokens: done.tokens_predicted ?? null,
        tps: done.tokens_per_second ?? null,
        elapsed: done.elapsed_s ?? null,
      } : null,
      trimmed: !!(done && done.context_trimmed) || !!(meta && meta.context_trimmed),
      dropped: (done && done.dropped_messages) || (meta && meta.dropped_messages) || 0,
    });
    saveChat();
  } else if (!chatError) {
    chatError = lang === "es"
      ? "ROOT devolvió una respuesta vacía. Prueba otra vez o sube la temperatura."
      : "ROOT returned an empty reply. Try again or raise the temperature.";
  }
  chatStreamText = "";
  renderChat();
  const input = $("#chat-input");
  if (input && !input.disabled) input.focus();
}

/* ---------- lecciones ---------- */
function renderLessons() {
  const lessons = window.ROOT_LESSONS || [];
  const progress = loadJSON("root-progress", {});
  $("#lesson-index").innerHTML = lessons.map((l) => `
    <button type="button" class="lesson-chip ${l.id === state.currentLesson ? "selected" : ""}" data-lesson="${esc(l.id)}">
      <span class="n">${esc(t(l.title).split("·")[0].trim())}${progress[l.id] ? " · ✓" : ""}</span>
      <span class="t">${esc(t(l.title).split("·").slice(1).join("·").trim())}</span>
      <span class="s">${esc(progress[l.id] ? t(STR.lesson_done) : l.ready ? t(STR.lesson_ready) : t(STR.lesson_waiting))}</span>
    </button>`).join("");
  document.querySelectorAll("[data-lesson]").forEach((btn) =>
    btn.addEventListener("click", () => {
      state.currentLesson = btn.getAttribute("data-lesson");
      localStorage.setItem("root-current-lesson", state.currentLesson);
      renderLessons();
      $("#lesson-view").scrollIntoView({ behavior: "smooth", block: "start" });
    }));

  const lesson = lessons.find((l) => l.id === state.currentLesson) || lessons[0];
  if (!lesson) return;
  const predictions = loadJSON("root-predictions", {});
  const idx = lessons.indexOf(lesson);
  const next = lessons[idx + 1];

  const blocksHtml = lesson.blocks.map((block, bi) => {
    let html = `<div class="block"><h4>${esc(t(block.h))}</h4>`;
    html += t(block.p).map((para) => `<p>${esc(para)}</p>`).join("");
    if (block.numbers) {
      html += `<div class="numbers">${t(block.numbers).map((n) => `<p>${esc(n)}</p>`).join("")}</div>`;
    }
    if (block.predict) {
      const key = lesson.id + ":" + bi;
      const answered = predictions[key];
      html += `<div class="predict" data-predict="${esc(key)}">
        <span class="tag">${esc(t(STR.predict_tag))}</span>
        <p class="q">${esc(t(block.predict.q))}</p>
        <div class="options">
          ${t(block.predict.options).map((opt, oi) => {
            let cls = "";
            if (answered) {
              if (oi === block.predict.correct) cls = "correct";
              else if (oi === answered.choice) cls = "wrong";
            }
            return `<button type="button" class="${cls}" data-choice="${oi}" ${answered ? "disabled" : ""}>${esc(opt)}</button>`;
          }).join("")}
        </div>
        ${answered ? `<div class="reveal"><span class="verdict">${esc(answered.correct ? t(STR.predict_right) : t(STR.predict_wrong))}</span> ${esc(t(block.predict.explain))}</div>` : ""}
      </div>`;
    }
    html += `</div>`;
    return html;
  }).join("");

  $("#lesson-view").innerHTML = `
    <h3 class="lesson-title">${esc(t(lesson.title))}</h3>
    <p class="opening">${esc(t(lesson.opening))}</p>
    ${lesson.activates ? `<div class="honest"><p>${esc(t(lesson.activates))}</p></div>` : ""}
    ${blocksHtml}
    <div class="summary"><h4>${esc(t(STR.summary_title))}</h4>
      <ul>${t(lesson.summary).map((s) => `<li>${esc(s)}</li>`).join("")}</ul>
    </div>
    <p class="pause-note">${esc(t(STR.pause_note))}</p>
    <div class="lesson-actions">
      <button type="button" class="btn ${progress[lesson.id] ? "ghost" : ""}" id="lesson-done-btn">
        ${esc(progress[lesson.id] ? t(STR.marked_done) : t(STR.mark_done))}</button>
      ${next ? `<button type="button" class="btn ghost" id="lesson-next-btn">${esc(t(STR.next_lesson))}</button>` : ""}
    </div>`;

  document.querySelectorAll("[data-predict]").forEach((box) => {
    const key = box.getAttribute("data-predict");
    const bi = Number(key.split(":")[1]);
    box.querySelectorAll("[data-choice]").forEach((btn) =>
      btn.addEventListener("click", () => {
        const choice = Number(btn.getAttribute("data-choice"));
        const preds = loadJSON("root-predictions", {});
        preds[key] = { choice, correct: choice === lesson.blocks[bi].predict.correct };
        saveJSON("root-predictions", preds);
        renderLessons(); renderProgress();
      }));
  });
  $("#lesson-done-btn").addEventListener("click", () => {
    const prog = loadJSON("root-progress", {});
    prog[lesson.id] = !prog[lesson.id];
    saveJSON("root-progress", prog);
    renderLessons(); renderProgress();
  });
  const nextBtn = $("#lesson-next-btn");
  if (nextBtn) nextBtn.addEventListener("click", () => {
    state.currentLesson = next.id;
    localStorage.setItem("root-current-lesson", state.currentLesson);
    renderLessons();
    $("#lesson-view").scrollIntoView({ behavior: "smooth", block: "start" });
  });
}

/* ---------- probador de tokenizador ---------- */
const TOKEN_COLORS = [
  "rgba(232,164,76,.28)", "rgba(110,199,130,.28)", "rgba(96,150,240,.30)",
  "rgba(226,109,90,.28)", "rgba(180,140,240,.30)", "rgba(90,200,210,.28)",
  "rgba(240,210,110,.26)", "rgba(240,150,190,.26)",
];
const TOK_EXAMPLES = {
  es: "La raíz crece bajo la tierra y el brote busca la luz.",
  en: "The root grows under the ground and the sprout seeks the light.",
};

function tokensHtml(tokens) {
  if (!tokens.length) return `<p class="muted">—</p>`;
  return `<div class="tokens">${tokens.map((tok, i) =>
    `<span class="token" style="background:${TOKEN_COLORS[i % TOKEN_COLORS.length]}" title="${esc(tok.piece)}">${esc(tok.text === " " ? "␣" : tok.text)}<span class="id">${tok.id ?? "?"}</span></span>`).join("")}</div>`;
}

function detectTokLanguage(text) {
  const lowered = text.toLowerCase();
  if (/[áéíóúñü¿¡]/.test(lowered)) return "es";
  const esWords = new Set(["el","la","los","las","un","una","de","en","y","que","es","no","me","te","se","con","por","para","del","al","lo","como","pero","más","muy","ya","este","esta","esto","son","está","hola","gracias","raíz","modelo"]);
  const enWords = new Set(["the","a","an","of","in","and","that","is","not","me","you","with","for","to","it","as","but","more","very","this","are","hello","thanks","root","model","do","does"]);
  let es = 0, en = 0;
  for (const w of lowered.split(/\s+/)) {
    const clean = w.replace(/[.,;:!?()[\]"]/g, "");
    if (esWords.has(clean)) es++;
    if (enWords.has(clean)) en++;
  }
  return es >= en ? "es" : "en";
}

function renderTokenizer() {
  const panel = $("#tokenizer-panel");
  if (!state.tokenizer) {
    panel.innerHTML = `<div class="honest">
      <p><strong>${lang === "es" ? "El tokenizador aún no está publicado." : "The tokenizer is not published yet."}</strong></p>
      <p>${lang === "es"
        ? "Se entrenará con una muestra del corpus bilingüe (lección 2) y en cuanto el servidor sirva <code>tokenizer.json</code>, este probador troceará texto real en tu navegador, pieza a pieza, sin enviarlo a ningún sitio. Mientras tanto, la lección 2 explica cómo funcionará y qué comprobaremos: que el español no pague más tokens que el inglés."
        : "It will be trained on a sample of the bilingual corpus (lesson 2) and as soon as the server serves <code>tokenizer.json</code>, this tester will chop real text in your browser, piece by piece, without sending it anywhere. Meanwhile, lesson 2 explains how it will work and what we will check: that Spanish does not pay more tokens than English."}</p>
    </div>`;
    return;
  }
  const L = {
    free: lang === "es" ? "Texto libre (escribe en español o en inglés)" : "Free text (write in Spanish or English)",
    same: lang === "es" ? "El mismo significado en ES y EN (editable)" : "The same meaning in ES and EN (editable)",
    original: lang === "es" ? "original" : "original",
    auto: lang === "es" ? "traducción automática" : "automatic translation",
    manual: lang === "es" ? "editado a mano" : "edited by hand",
    translating: lang === "es" ? "Traduciendo…" : "Translating…",
    unavailable: lang === "es"
      ? "La traducción automática no está disponible ahora; puedes escribirla a mano."
      : "Automatic translation is not available right now; you can type it by hand.",
    tooLong: lang === "es"
      ? "Texto demasiado largo para la traducción automática (máximo 500 caracteres); puedes escribir la traducción a mano."
      : "Text too long for automatic translation (500 characters max); you can type the translation by hand.",
    privacy: lang === "es"
      ? "Al escribir, el texto se envía a un servicio externo gratuito de traducción solo para traducirlo al otro idioma. La tokenización ocurre en tu navegador y no hay cuentas."
      : "As you type, the text is sent to a free external translation service only to translate it into the other language. Tokenization happens in your browser and there are no accounts.",
  };
  panel.innerHTML = `
    <p class="hint">${lang === "es" ? "Tokenizador real cargado" : "Real tokenizer loaded"}:
      <b>${fmt(state.tokenizer.vocabSize)}</b> ${lang === "es" ? "piezas" : "pieces"} ·
      <b>${fmt(state.tokenizer.mergesCount)}</b> ${lang === "es" ? "fusiones BPE" : "BPE merges"}.
      ${lang === "es" ? "La codificación ocurre en tu navegador." : "Encoding happens in your browser."}</p>
    <label class="field"><span>${L.free}</span>
      <textarea id="tok-input" rows="3">${esc(TOK_EXAMPLES[lang])}</textarea></label>
    <div id="tok-output"></div>
    <h4 style="margin:20px 0 8px">${L.same}</h4>
    <div class="grid-2">
      <label class="field"><span>Español <em class="tok-badge" id="tok-es-badge"></em></span><textarea id="tok-es" rows="2">${esc(TOK_EXAMPLES.es)}</textarea></label>
      <label class="field"><span>English <em class="tok-badge" id="tok-en-badge"></em></span><textarea id="tok-en" rows="2">${esc(TOK_EXAMPLES.en)}</textarea></label>
    </div>
    <p class="hint" id="tok-translate-status" aria-live="polite"></p>
    <div id="tok-compare"></div>
    <p class="hint">${L.privacy}</p>`;

  const update = () => {
    const text = $("#tok-input").value;
    const tokens = state.tokenizer.encode(text);
    const chars = [...text].length;
    $("#tok-output").innerHTML = tokensHtml(tokens) + `
      <div class="token-stats">
        <span><b>${tokens.length}</b> tokens</span>
        <span><b>${chars}</b> ${lang === "es" ? "caracteres" : "characters"}</span>
        <span><b>${tokens.length ? (chars / tokens.length).toFixed(2) : "—"}</b> ${lang === "es" ? "caracteres/token" : "characters/token"}</span>
        <span><b>${((tokens.length / 1024) * 100).toFixed(1)}%</b> ${lang === "es" ? "del contexto de 1.024" : "of the 1,024 context"}</span>
      </div>`;
    const esTokens = state.tokenizer.encode($("#tok-es").value);
    const enTokens = state.tokenizer.encode($("#tok-en").value);
    const max = Math.max(esTokens.length, enTokens.length, 1);
    const ratio = enTokens.length ? (esTokens.length / enTokens.length).toFixed(2) : "—";
    $("#tok-compare").innerHTML = `
      <div class="compare-bars">
        <div class="row"><span>ES</span><div class="bar" style="width:${(esTokens.length / max) * 100}%"></div><span>${esTokens.length} tokens</span></div>
        <div class="row"><span>EN</span><div class="bar en" style="width:${(enTokens.length / max) * 100}%"></div><span>${enTokens.length} tokens</span></div>
      </div>
      <p class="hint">${lang === "es"
        ? `Razón ES/EN: <b>${ratio}</b>. Cerca de 1,00 = tokenizador equilibrado; muy por encima, el español estaría pagando de más.`
        : `ES/EN ratio: <b>${ratio}</b>. Near 1.00 = balanced tokenizer; well above, Spanish would be overpaying.`}</p>
      <div class="grid-2"><div>${tokensHtml(esTokens)}</div><div>${tokensHtml(enTokens)}</div></div>`;
  };

  // Automatic ES<->EN fill: typing in the main field fills the original
  // side at once and, after a short pause, the translated side via
  // /api/translate. Manual edits to ES/EN are never overwritten until
  // the main text changes again.
  let debounce = null;
  let requestSeq = 0;
  const manual = { es: false, en: false };
  const setBadge = (side, label) => { $("#tok-" + side + "-badge").textContent = label ? "· " + label : ""; };
  const setStatus = (msg) => { $("#tok-translate-status").textContent = msg || ""; };
  setBadge(lang, L.original);
  setBadge(lang === "es" ? "en" : "es", L.auto);

  const autoTranslate = async (text, source) => {
    const target = source === "es" ? "en" : "es";
    const seq = ++requestSeq;
    setStatus(L.translating);
    try {
      const resp = await fetch("api/translate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, source }),
      });
      const data = await resp.json().catch(() => ({}));
      if (seq !== requestSeq) return; // a newer text superseded this one
      if (!resp.ok || !data.text) {
        setStatus(lang === "es" ? (data.message_es || L.unavailable) : (data.message_en || L.unavailable));
        return;
      }
      if (!manual[target]) {
        $("#tok-" + target).value = data.text;
        setBadge(target, L.auto);
      }
      setStatus("");
      update();
    } catch {
      if (seq === requestSeq) setStatus(L.unavailable);
    }
  };

  $("#tok-input").addEventListener("input", () => {
    update();
    const text = $("#tok-input").value.trim();
    manual.es = false; manual.en = false;
    clearTimeout(debounce);
    if (!text) {
      requestSeq++;
      $("#tok-es").value = ""; $("#tok-en").value = "";
      setBadge("es", ""); setBadge("en", ""); setStatus("");
      update();
      return;
    }
    const source = detectTokLanguage(text);
    const target = source === "es" ? "en" : "es";
    $("#tok-" + source).value = text;
    setBadge(source, L.original);
    setBadge(target, "");
    update();
    if ([...text].length > 500) { setStatus(L.tooLong); return; }
    debounce = setTimeout(() => autoTranslate(text, source), 750);
  });
  ["es", "en"].forEach((side) => $("#tok-" + side).addEventListener("input", () => {
    manual[side] = true;
    setBadge(side, L.manual);
    update();
  }));
  update();
}

/* ---------- explorador de arquitectura ---------- */
const archState = { cfg: { ...ROOT_CFG }, trainTokensB: 3, tokensPerSec: 35000 };

function renderArchitecture() {
  const panel = $("#architecture-panel");
  const sliders = [
    ["layers", lang === "es" ? "Capas" : "Layers", 1, 32, 1],
    ["dim", lang === "es" ? "Dimensión" : "Dimension", 256, 2048, 64],
    ["vocab", lang === "es" ? "Vocabulario" : "Vocabulary", 4096, 65536, 1024],
    ["context", lang === "es" ? "Contexto" : "Context", 128, 8192, 128],
    ["headsQ", lang === "es" ? "Cabezas Q" : "Q heads", 1, 32, 1],
    ["headsKV", lang === "es" ? "Cabezas KV (GQA)" : "KV heads (GQA)", 1, 32, 1],
    ["mlp", lang === "es" ? "MLP SwiGLU" : "SwiGLU MLP", 512, 8192, 128],
  ];
  panel.innerHTML = `
    <div class="preset-row">
      <button type="button" class="btn" id="arch-root">${lang === "es" ? "ROOT real (~145 M)" : "Real ROOT (~145M)"}</button>
      <button type="button" class="btn ghost" id="arch-alt">${lang === "es" ? "Alternativa de reserva (~111 M)" : "Fallback alternative (~111M)"}</button>
    </div>
    ${sliders.map(([key, label, min, max, step]) => `
      <div class="slider-row">
        <label for="arch-${key}">${esc(label)}</label>
        <input type="range" id="arch-${key}" min="${min}" max="${max}" step="${step}" value="${archState.cfg[key]}">
        <output id="arch-${key}-out">${fmt(archState.cfg[key])}</output>
      </div>`).join("")}
    <div class="grid-2" style="margin-top:14px">
      <label class="field"><span>${lang === "es" ? "Tokens de entrenamiento (miles de millones)" : "Training tokens (billions)"}</span>
        <input type="number" id="arch-tokens" min="0.1" step="0.1" value="${archState.trainTokensB}"></label>
      <label class="field"><span>${lang === "es" ? "Ritmo de entrenamiento (tokens/s)" : "Training rate (tokens/s)"}</span>
        <input type="number" id="arch-tps" min="100" step="1000" value="${archState.tokensPerSec}"></label>
    </div>
    <div id="arch-results"></div>`;

  const update = () => {
    const cfg = archState.cfg;
    const p = architectureParams(cfg);
    const root = architectureParams(ROOT_CFG);
    const trainTokens = archState.trainTokensB * 1e9;
    const flops = 6 * p.total * trainTokens;
    const hours = trainTokens / Math.max(1, archState.tokensPerSec) / 3600;
    const delta = p.total - root.total;
    const warn = cfg.dim % cfg.headsQ !== 0
      ? `<p class="hint" style="color:var(--danger)">${lang === "es" ? "Aviso: la dimensión no es divisible entre las cabezas Q; en un modelo real debe serlo." : "Warning: dimension is not divisible by Q heads; in a real model it must be."}</p>` : "";
    $("#arch-results").innerHTML = `
      ${warn}
      <div class="arch-results">
        <div class="card"><div class="label">${lang === "es" ? "Parámetros exactos" : "Exact parameters"}</div>
          <div class="value">${fmt(p.total)}</div>
          <div class="sub">≈ ${(p.total / 1e6).toFixed(1)} M · ${delta === 0
            ? (lang === "es" ? "es la referencia ROOT" : "this is the ROOT reference")
            : (delta > 0 ? "+" : "") + fmt(delta) + (lang === "es" ? " frente a ROOT" : " vs ROOT")}</div></div>
        <div class="card"><div class="label">${lang === "es" ? "Memoria de pesos" : "Weight memory"}</div>
          <div class="value">${fmtMB(p.total * 2)}</div>
          <div class="sub">fp16 · Q8 ≈ ${fmtMB(p.total)} · Q4 ≈ ${fmtMB(p.total / 2)}</div></div>
        <div class="card"><div class="label">${lang === "es" ? "Caché KV (contexto lleno)" : "KV cache (full context)"}</div>
          <div class="value">${fmtMB(p.kvCacheBytesFp16)}</div>
          <div class="sub">fp16 · ${fmt(cfg.layers * cfg.headsKV * p.headDim * 2)} ${lang === "es" ? "números/token" : "numbers/token"}</div></div>
        <div class="card"><div class="label">${lang === "es" ? "Coste de entrenamiento" : "Training cost"}</div>
          <div class="value">${hours.toFixed(1)} h</div>
          <div class="sub">6·N·tokens = ${flops.toExponential(2)} FLOPs · ${fmt(archState.tokensPerSec)} tokens/s</div></div>
      </div>
      <table class="breakdown">
        <tr><th>${lang === "es" ? "Pieza" : "Part"}</th><th>${lang === "es" ? "Parámetros" : "Parameters"}</th><th>%</th></tr>
        <tr><td>${lang === "es" ? "Embeddings atados (vocab × dim)" : "Tied embeddings (vocab × dim)"}</td><td>${fmt(p.embeddings)}</td><td>${(100 * p.embeddings / p.total).toFixed(1)}</td></tr>
        <tr><td>${lang === "es" ? "Atención por capa (Q+K+V+O, GQA)" : "Attention per layer (Q+K+V+O, GQA)"}</td><td>${fmt(p.attention)}</td><td>${(100 * p.attention * cfg.layers / p.total).toFixed(1)}</td></tr>
        <tr><td>${lang === "es" ? "MLP SwiGLU por capa (3 matrices)" : "SwiGLU MLP per layer (3 matrices)"}</td><td>${fmt(p.mlp)}</td><td>${(100 * p.mlp * cfg.layers / p.total).toFixed(1)}</td></tr>
        <tr><td>${lang === "es" ? "Normas por capa + final" : "Norms per layer + final"}</td><td>${fmt(p.norms * cfg.layers + p.finalNorm)}</td><td>${(100 * (p.norms * cfg.layers + p.finalNorm) / p.total).toFixed(2)}</td></tr>
        <tr><td><strong>${lang === "es" ? "Total" : "Total"}</strong></td><td><strong>${fmt(p.total)}</strong></td><td><strong>100</strong></td></tr>
      </table>
      <p class="hint">${lang === "es"
        ? `Inferencia: con Q8 los pesos ocupan ≈${fmtMB(p.total)} y cada token generado lee prácticamente todos los pesos; en la CPU del Oracle el límite es el ancho de banda de memoria (lección 7). Presupuesto del despliegue: ≤2-3 GB de RAM y cola de 1.`
        : `Inference: at Q8 the weights take ≈${fmtMB(p.total)} and each generated token reads practically all of them; on the Oracle CPU the limit is memory bandwidth (lesson 7). Deployment budget: ≤2-3 GB RAM and a queue of 1.`}</p>`;
  };

  sliders.forEach(([key]) => {
    $("#arch-" + key).addEventListener("input", (e) => {
      archState.cfg[key] = Number(e.target.value);
      $("#arch-" + key + "-out").textContent = fmt(archState.cfg[key]);
      update();
    });
  });
  $("#arch-tokens").addEventListener("input", (e) => { archState.trainTokensB = Number(e.target.value) || 0; update(); });
  $("#arch-tps").addEventListener("input", (e) => { archState.tokensPerSec = Number(e.target.value) || 1; update(); });
  $("#arch-root").addEventListener("click", () => { archState.cfg = { ...ROOT_CFG }; renderArchitecture(); });
  $("#arch-alt").addEventListener("click", () => { archState.cfg = { ...ALT_CFG }; renderArchitecture(); });
  update();
}

/* ---------- laboratorio ---------- */
function honestBox(es, en) {
  return `<div class="honest"><p>${esc(lang === "es" ? es : en)}</p></div>`;
}

function renderLab() {
  const s = state.status || {};
  const available = !!s.model_available;
  $("#generate-panel").innerHTML = `
    ${available ? "" : honestBox(
      "El modelo aún no está desplegado: el formulario está listo pero desactivado hasta que el entrenamiento produzca un modelo servido en el Oracle. Nada de respuestas de ejemplo disfrazadas de modelo.",
      "The model is not deployed yet: the form is ready but disabled until training produces a model served on the Oracle. No example answers disguised as the model.")}
    <label class="field" style="margin-top:14px"><span>${lang === "es" ? "Texto de partida (prompt)" : "Starting text (prompt)"}</span>
      <textarea id="gen-prompt" rows="3" ${available ? "" : "disabled"}>${lang === "es" ? "La raíz del Modelo ROOT" : "The root of Modelo ROOT"}</textarea></label>
    <div class="slider-row">
      <label for="gen-temp">${lang === "es" ? "Temperatura" : "Temperature"}</label>
      <input type="range" id="gen-temp" min="0" max="1.5" step="0.05" value="0.8" ${available ? "" : "disabled"}>
      <output id="gen-temp-out">0.80</output>
    </div>
    <div class="slider-row">
      <label for="gen-max">${lang === "es" ? "Máx. tokens" : "Max tokens"}</label>
      <input type="range" id="gen-max" min="16" max="300" step="8" value="160" ${available ? "" : "disabled"}>
      <output id="gen-max-out">160</output>
    </div>
    <button type="button" class="btn" id="gen-btn" ${available ? "" : "disabled"}>
      ${lang === "es" ? "Generar continuación" : "Generate continuation"}</button>
    <p class="hint">${lang === "es"
      ? "Cola de una generación cada vez y límites por visitante: el Oracle se comparte con otros servicios."
      : "Queue of one generation at a time and per-visitor limits: the Oracle is shared with other services."}</p>
    <div class="output-box" id="gen-output" style="margin-top:12px"><span class="muted">${lang === "es" ? "La continuación aparecerá aquí." : "The continuation will appear here."}</span></div>`;

  $("#gen-temp").addEventListener("input", (e) => { $("#gen-temp-out").textContent = Number(e.target.value).toFixed(2); });
  $("#gen-max").addEventListener("input", (e) => { $("#gen-max-out").textContent = e.target.value; });
  $("#gen-btn").addEventListener("click", async () => {
    const prompt = $("#gen-prompt").value.trim();
    if (!prompt) return;
    const btn = $("#gen-btn");
    btn.disabled = true;
    $("#gen-output").innerHTML = `<span class="muted">${lang === "es" ? "Generando en la CPU del Oracle…" : "Generating on the Oracle CPU…"}</span>`;
    try {
      const { ok, data } = await api("generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          prompt,
          temperature: Number($("#gen-temp").value),
          max_tokens: Number($("#gen-max").value),
        }),
      });
      if (ok && data) {
        $("#gen-output").innerHTML = `${esc(prompt)}<span class="gen">${esc(data.text || "")}</span>` +
          (data.tokens_per_second ? `<div class="hint" style="margin-top:10px">${data.tokens_predicted} tokens · ${data.elapsed_s}s · ${data.tokens_per_second} tokens/s</div>` : "");
      } else {
        const msg = (data && (lang === "es" ? data.message_es : data.message_en)) ||
          (lang === "es" ? "No se pudo generar ahora mismo." : "Could not generate right now.");
        $("#gen-output").innerHTML = `<span class="muted">${esc(msg)}</span>`;
        showModal(lang === "es" ? "Generación no disponible" : "Generation unavailable", `<p>${esc(msg)}</p>`);
      }
    } catch {
      $("#gen-output").innerHTML = `<span class="muted">${lang === "es" ? "Sin conexión con el servidor." : "No connection to the server."}</span>`;
    } finally {
      btn.disabled = false;
    }
  });

  renderCheckpointLab();

  $("#attention-panel").innerHTML = `
    ${honestBox(
      "Interfaz lista, activación con el primer checkpoint: aquí verás, capa a capa y cabeza a cabeza, a qué tokens anteriores mira cada token (lección 3). Sin modelo entrenado no hay atención real que enseñar, y no se dibuja una de mentira.",
      "Interface ready, activation with the first checkpoint: here you will see, layer by layer and head by head, which previous tokens each token looks at (lesson 3). Without a trained model there is no real attention to show, and we will not draw a fake one.")}
    <div class="grid-2" style="margin-top:14px">
      <label class="field"><span>${lang === "es" ? "Frase para inspeccionar" : "Sentence to inspect"}</span>
        <input type="text" id="att-text" value="${lang === "es" ? "La raíz que planté ayer ya crece" : "The root I planted yesterday is growing"}"></label>
      <div style="align-self:end;margin-bottom:12px">
        <button type="button" class="btn ghost" id="att-btn">${lang === "es" ? "Ver atención" : "View attention"}</button></div>
    </div>
    <div id="att-output"></div>`;
  $("#att-btn").addEventListener("click", async () => {
    const { ok, data } = await api("attention", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: $("#att-text").value }),
    });
    const msg = ok ? JSON.stringify(data) :
      (data && (lang === "es" ? data.message_es : data.message_en)) || "—";
    $("#att-output").innerHTML = honestBox(msg, msg);
  });

  $("#embeddings-panel").innerHTML = `
    ${honestBox(
      "Interfaz lista, activación con el primer checkpoint: aquí buscarás una palabra y verás sus vecinas más cercanas en el espacio de embeddings, es decir, qué piezas ha aprendido el modelo a tratar como parecidas. Sin modelo entrenado no hay vecinos reales que enseñar.",
      "Interface ready, activation with the first checkpoint: here you will search a word and see its nearest neighbours in embedding space, i.e. which pieces the model has learned to treat as similar. Without a trained model there are no real neighbours to show.")}
    <div class="grid-2" style="margin-top:14px">
      <label class="field"><span>${lang === "es" ? "Palabra" : "Word"}</span>
        <input type="text" id="emb-word" value="${lang === "es" ? "raíz" : "root"}"></label>
      <div style="align-self:end;margin-bottom:12px">
        <button type="button" class="btn ghost" id="emb-btn">${lang === "es" ? "Buscar vecinos" : "Find neighbours"}</button></div>
    </div>
    <div id="emb-output"></div>`;
  $("#emb-btn").addEventListener("click", async () => {
    const word = encodeURIComponent($("#emb-word").value.trim());
    const { ok, data } = await api("embeddings/neighbors?word=" + word);
    if (ok && data && Array.isArray(data.neighbors)) {
      $("#emb-output").innerHTML = `<div class="tokens">${data.neighbors.map((n, i) =>
        `<span class="token" style="background:${TOKEN_COLORS[i % TOKEN_COLORS.length]}">${esc(n.word ?? n)}<span class="id">${n.score != null ? Number(n.score).toFixed(3) : ""}</span></span>`).join("")}</div>`;
    } else {
      const msg = (data && (lang === "es" ? data.message_es : data.message_en)) || "—";
      $("#emb-output").innerHTML = honestBox(msg, msg);
    }
  });
}

function renderCheckpointLab() {
  const panel = $("#checkpoint-lab-panel");
  const withSamples = state.checkpoints.filter((c) => (c.samples || []).length);
  if (!withSamples.length) {
    panel.innerHTML = honestBox(
      "Todavía no hay checkpoints con muestras. Cuando el entrenamiento avance, aquí compararás el mismo prompt en distintos momentos del crecimiento, lado a lado (lección 5), y los puntos de la curva de la cabina serán pulsables.",
      "There are no checkpoints with samples yet. As training progresses, here you will compare the same prompt at different growth moments, side by side (lesson 5), and the cockpit curve points will be clickable.");
    return;
  }
  const options = withSamples.map((c, i) =>
    `<option value="${i}">${esc(c.id || c.name || ("#" + i))}${c.tokens_seen ? " · " + fmt(c.tokens_seen) + " tokens" : ""}</option>`).join("");
  panel.innerHTML = `
    <div class="grid-2">
      <label class="field"><span>${lang === "es" ? "Checkpoint A" : "Checkpoint A"}</span>
        <select id="ck-a">${options}</select></label>
      <label class="field"><span>${lang === "es" ? "Checkpoint B" : "Checkpoint B"}</span>
        <select id="ck-b">${options}</select></label>
    </div>
    <div class="samples-grid" id="ck-compare"></div>`;
  $("#ck-a").value = "0";
  $("#ck-b").value = String(withSamples.length - 1);
  const update = () => {
    const a = withSamples[Number($("#ck-a").value)];
    const b = withSamples[Number($("#ck-b").value)];
    const card = (ck) => `<div class="sample-card"><h4>${esc(ck.id || ck.name || "")}</h4>` +
      (ck.samples || []).map((s) =>
        `<p><span class="prompt">${esc(s.prompt || "")}</span><span class="text">${esc(s.text || "")}</span></p>`).join("") + `</div>`;
    $("#ck-compare").innerHTML = card(a) + card(b);
  };
  $("#ck-a").addEventListener("change", update);
  $("#ck-b").addEventListener("change", update);
  update();
}

/* ---------- simulaciones ---------- */
const perceptron = { gate: "AND", w1: 1, w2: 1, b: -1.5 };
const GATES = {
  AND: [0, 0, 0, 1], OR: [0, 1, 1, 1], XOR: [0, 1, 1, 0],
};
const GATE_POINTS = [[0, 0], [0, 1], [1, 0], [1, 1]];

function renderPerceptron() {
  const panel = $("#perceptron-panel");
  panel.innerHTML = `
    <div class="sim-head"><span class="badge sim">${esc(t(STR.simulation_badge))}</span>
      <span class="muted">${lang === "es"
        ? "Tu neurona de referencia: multiplica, suma, compara con el umbral y decide. Mueve los pesos y trata de resolver cada puerta."
        : "Your reference neuron: multiply, add, compare with the threshold and decide. Move the weights and try to solve each gate."}</span></div>
    <div class="gate-row" id="perc-gates">
      ${Object.keys(GATES).map((g) => `<button type="button" data-gate="${g}" class="${perceptron.gate === g ? "active" : ""}">${g}</button>`).join("")}
      <button type="button" id="perc-solve">${lang === "es" ? "Resolver por mí" : "Solve it for me"}</button>
    </div>
    <div class="sim-layout">
      <canvas class="sim" id="perc-canvas" width="520" height="420"></canvas>
      <div>
        ${[["w1", lang === "es" ? "Peso w₁ (entrada x)" : "Weight w₁ (input x)"],
           ["w2", lang === "es" ? "Peso w₂ (entrada y)" : "Weight w₂ (input y)"],
           ["b", lang === "es" ? "Umbral (sesgo b)" : "Threshold (bias b)"]].map(([key, label]) => `
          <div class="slider-row">
            <label for="perc-${key}">${esc(label)}</label>
            <input type="range" id="perc-${key}" min="-3" max="3" step="0.1" value="${perceptron[key]}">
            <output id="perc-${key}-out">${perceptron[key].toFixed(1)}</output>
          </div>`).join("")}
        <div id="perc-table"></div>
        <p class="hint" id="perc-note"></p>
      </div>
    </div>`;

  const draw = () => {
    const canvas = $("#perc-canvas"), ctx = canvas.getContext("2d");
    const W = canvas.width, H = canvas.height, pad = 52;
    const X = (x) => pad + x * (W - 2 * pad);
    const Y = (y) => H - pad - y * (H - 2 * pad);
    ctx.clearRect(0, 0, W, H);
    ctx.fillStyle = "#0e1830"; ctx.fillRect(0, 0, W, H);
    // regiones de decisión
    const img = ctx.createImageData(W, H);
    for (let py = 0; py < H; py += 4) {
      for (let px = 0; px < W; px += 4) {
        const x = (px - pad) / (W - 2 * pad), y = (H - pad - py) / (H - 2 * pad);
        const s = perceptron.w1 * x + perceptron.w2 * y + perceptron.b;
        ctx.fillStyle = s > 0 ? "rgba(110,199,130,0.13)" : "rgba(226,109,90,0.10)";
        ctx.fillRect(px, py, 4, 4);
      }
    }
    ctx.strokeStyle = "#24365c"; ctx.lineWidth = 1;
    ctx.strokeRect(X(0), Y(1), X(1) - X(0), Y(0) - Y(1));
    ctx.fillStyle = "#9db1cf"; ctx.font = "13px system-ui, sans-serif";
    ctx.fillText("x →", W - pad - 26, H - pad + 24);
    ctx.fillText("y ↑", pad - 34, pad - 12);
    // frontera w1x + w2y + b = 0
    ctx.strokeStyle = "#e8a44c"; ctx.lineWidth = 2.5; ctx.beginPath();
    let drawn = false;
    for (let px = 0; px <= W; px += 4) {
      const x = (px - pad) / (W - 2 * pad);
      if (Math.abs(perceptron.w2) < 1e-6) break;
      const y = -(perceptron.w1 * x + perceptron.b) / perceptron.w2;
      if (y < -0.6 || y > 1.6) { drawn = false; continue; }
      if (!drawn) { ctx.moveTo(px, Y(y)); drawn = true; } else ctx.lineTo(px, Y(y));
    }
    if (Math.abs(perceptron.w2) < 1e-6 && Math.abs(perceptron.w1) > 1e-6) {
      const x = -perceptron.b / perceptron.w1;
      ctx.moveTo(X(x), 0); ctx.lineTo(X(x), H);
    }
    ctx.stroke();
    // puntos
    const labels = GATES[perceptron.gate];
    GATE_POINTS.forEach(([x, y], i) => {
      const pred = perceptron.w1 * x + perceptron.w2 * y + perceptron.b > 0 ? 1 : 0;
      ctx.beginPath(); ctx.arc(X(x), Y(y), 15, 0, Math.PI * 2);
      ctx.fillStyle = labels[i] ? "#6ec782" : "#e26d5a"; ctx.fill();
      if (pred !== labels[i]) { ctx.strokeStyle = "#e8eef8"; ctx.lineWidth = 3; ctx.stroke(); }
      ctx.fillStyle = "#0a1120"; ctx.font = "bold 14px system-ui, sans-serif"; ctx.textAlign = "center";
      ctx.fillText(String(labels[i]), X(x), Y(y) + 5); ctx.textAlign = "left";
    });
    // tabla de verdad
    const rows = GATE_POINTS.map(([x, y], i) => {
      const s = perceptron.w1 * x + perceptron.w2 * y + perceptron.b;
      const pred = s > 0 ? 1 : 0;
      const ok = pred === labels[i];
      return `<tr><td>${x}</td><td>${y}</td><td>${s.toFixed(2)}</td><td>${pred}</td><td>${labels[i]}</td><td class="${ok ? "ok" : "ko"}">${ok ? "✓" : "✗"}</td></tr>`;
    }).join("");
    const correct = GATE_POINTS.filter(([x, y], i) =>
      (perceptron.w1 * x + perceptron.w2 * y + perceptron.b > 0 ? 1 : 0) === labels[i]).length;
    $("#perc-table").innerHTML = `
      <table class="truth"><tr><th>x</th><th>y</th><th>w₁x+w₂y+b</th><th>${lang === "es" ? "dice" : "says"}</th><th>${perceptron.gate}</th><th></th></tr>${rows}</table>
      <p><strong>${correct}/4</strong> ${lang === "es" ? "correctas" : "correct"}</p>`;
    $("#perc-note").textContent = perceptron.gate === "XOR"
      ? (lang === "es"
        ? "XOR es imposible con una sola neurona: ninguna línea recta deja los dos unos a un lado y los dos ceros al otro. Lo mejor posible es 3/4. La salida histórica fueron las capas (lección 3): cada neurona oculta aporta una línea y la siguiente capa las combina."
        : "XOR is impossible with a single neuron: no straight line leaves both ones on one side and both zeros on the other. The best possible is 3/4. The historical way out was layers (lesson 3): each hidden neuron contributes a line and the next layer combines them.")
      : (lang === "es"
        ? `${perceptron.gate} sí se puede: una línea recta separa los unos de los ceros. Prueba también XOR y comprueba dónde se rompe la neurona única.`
        : `${perceptron.gate} can be done: a straight line separates ones from zeros. Try XOR too and see where the single neuron breaks.`);
  };

  panel.querySelectorAll("[data-gate]").forEach((btn) =>
    btn.addEventListener("click", () => { perceptron.gate = btn.getAttribute("data-gate"); renderPerceptron(); }));
  $("#perc-solve").addEventListener("click", () => {
    if (perceptron.gate === "AND") Object.assign(perceptron, { w1: 1, w2: 1, b: -1.5 });
    else if (perceptron.gate === "OR") Object.assign(perceptron, { w1: 1, w2: 1, b: -0.5 });
    else {
      showModal("XOR", `<p>${lang === "es"
        ? "No hay solución que cargar: con una sola neurona XOR no tiene solución, y demostrarlo moviendo los pesos es la lección. Hacen falta capas (lección 3)."
        : "There is no solution to load: with a single neuron XOR has no solution, and proving it by moving the weights is the lesson. Layers are needed (lesson 3)."}</p>`);
      return;
    }
    renderPerceptron();
  });
  ["w1", "w2", "b"].forEach((key) => {
    $("#perc-" + key).addEventListener("input", (e) => {
      perceptron[key] = Number(e.target.value);
      $("#perc-" + key + "-out").textContent = perceptron[key].toFixed(1);
      draw();
    });
  });
  draw();
}

const gradient = { x: -2.6, lr: 0.3, history: [-2.6], timer: null };
const gradF = (x) => (x - 1.5) * (x - 1.5) + 0.5;
const gradD = (x) => 2 * (x - 1.5);

function renderGradient() {
  const panel = $("#gradient-panel");
  panel.innerHTML = `
    <div class="sim-head"><span class="badge sim">${esc(t(STR.simulation_badge))}</span>
      <span class="muted">${lang === "es"
        ? "Una colina sencilla, f(x) = (x − 1,5)² + 0,5. Cada paso: x ← x − ritmo × pendiente. En ROOT hay 145 millones de dimensiones y el optimizador es AdamW, pero el tamaño del paso manda igual (lección 4)."
        : "A simple hill, f(x) = (x − 1.5)² + 0.5. Each step: x ← x − rate × slope. In ROOT there are 145 million dimensions and the optimiser is AdamW, but step size rules just the same (lesson 4)."}</span></div>
    <div class="gate-row">
      <button type="button" data-lr="0.05">${lang === "es" ? "Ritmo 0,05 · demasiado lento" : "Rate 0.05 · too slow"}</button>
      <button type="button" data-lr="0.3">${lang === "es" ? "Ritmo 0,30 · bueno" : "Rate 0.30 · good"}</button>
      <button type="button" data-lr="0.95">${lang === "es" ? "Ritmo 0,95 · rebota" : "Rate 0.95 · bounces"}</button>
      <button type="button" data-lr="1.15">${lang === "es" ? "Ritmo 1,15 · diverge" : "Rate 1.15 · diverges"}</button>
    </div>
    <div class="sim-layout">
      <canvas class="sim" id="grad-canvas" width="520" height="420"></canvas>
      <div>
        <div class="slider-row">
          <label for="grad-lr">${lang === "es" ? "Ritmo de aprendizaje" : "Learning rate"}</label>
          <input type="range" id="grad-lr" min="0.01" max="1.3" step="0.01" value="${gradient.lr}">
          <output id="grad-lr-out">${gradient.lr.toFixed(2)}</output>
        </div>
        <div class="lesson-actions" style="margin-top:6px">
          <button type="button" class="btn" id="grad-step">${lang === "es" ? "Dar un paso" : "Take one step"}</button>
          <button type="button" class="btn ghost" id="grad-run">${lang === "es" ? "Dar 30 pasos" : "Take 30 steps"}</button>
          <button type="button" class="btn ghost" id="grad-reset">${lang === "es" ? "Reiniciar" : "Reset"}</button>
        </div>
        <div id="grad-status" style="margin-top:14px"></div>
      </div>
    </div>`;

  const draw = () => {
    const canvas = $("#grad-canvas"), ctx = canvas.getContext("2d");
    const W = canvas.width, H = canvas.height, pad = 44;
    const xMin = -3.4, xMax = 5.2, yMax = 18;
    const X = (x) => pad + (W - 2 * pad) * (x - xMin) / (xMax - xMin);
    const Y = (y) => H - pad - (H - 2 * pad) * Math.min(y, yMax) / yMax;
    ctx.clearRect(0, 0, W, H);
    ctx.fillStyle = "#0e1830"; ctx.fillRect(0, 0, W, H);
    ctx.strokeStyle = "#24365c"; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(pad, Y(0)); ctx.lineTo(W - pad, Y(0)); ctx.stroke();
    ctx.strokeStyle = "#6ec782"; ctx.lineWidth = 2.6; ctx.beginPath();
    for (let px = pad; px <= W - pad; px += 3) {
      const x = xMin + (xMax - xMin) * (px - pad) / (W - 2 * pad);
      const y = Y(gradF(x));
      if (px === pad) ctx.moveTo(px, y); else ctx.lineTo(px, y);
    }
    ctx.stroke();
    ctx.fillStyle = "#9db1cf"; ctx.font = "13px system-ui, sans-serif";
    ctx.fillText(lang === "es" ? "mínimo x=1,5" : "minimum x=1.5", X(1.5) - 34, Y(0) + 22);
    // trayectoria
    gradient.history.forEach((x, i) => {
      if (x < xMin || x > xMax) return;
      ctx.beginPath(); ctx.arc(X(x), Y(gradF(x)), i === gradient.history.length - 1 ? 8 : 4.5, 0, Math.PI * 2);
      ctx.fillStyle = i === gradient.history.length - 1 ? "#e8a44c" : "rgba(232,164,76,0.55)";
      ctx.fill();
    });
    const x = gradient.x, loss = gradF(x);
    const diverged = Math.abs(x) > 12 || loss > 400;
    const converged = Math.abs(x - 1.5) < 0.01;
    $("#grad-status").innerHTML = `
      <table class="truth">
        <tr><th>${lang === "es" ? "pasos" : "steps"}</th><th>x</th><th>${lang === "es" ? "pérdida f(x)" : "loss f(x)"}</th><th>${lang === "es" ? "pendiente" : "slope"}</th></tr>
        <tr><td>${gradient.history.length - 1}</td><td>${x.toFixed(3)}</td><td>${loss.toFixed(3)}</td><td>${gradD(x).toFixed(3)}</td></tr>
      </table>
      <p>${diverged
        ? `<strong style="color:var(--danger)">${lang === "es" ? "Ha divergido: el paso salta por encima del valle y cada vez cae más lejos. En un entrenamiento real, vuelta al último checkpoint y ritmo más bajo." : "It diverged: the step jumps over the valley and lands farther each time. In real training, back to the last checkpoint and a lower rate."}</strong>`
        : converged
          ? `<strong style="color:var(--accent-2)">${lang === "es" ? "En el fondo del valle. Fíjate en que los últimos pasos son diminutos: la pendiente se apaga al acercarse al mínimo." : "At the bottom of the valley. Notice the last steps are tiny: the slope fades near the minimum."}</strong>`
          : `<span class="muted">${lang === "es" ? "Sigue bajando. Compara cuántos pasos necesita cada ritmo para llegar al fondo." : "Keep descending. Compare how many steps each rate needs to reach the bottom."}</span>`}</p>`;
  };

  const step = () => {
    gradient.x = gradient.x - gradient.lr * gradD(gradient.x);
    gradient.history.push(gradient.x);
    draw();
  };
  $("#grad-step").addEventListener("click", step);
  $("#grad-reset").addEventListener("click", () => {
    clearInterval(gradient.timer);
    gradient.x = -2.6; gradient.history = [-2.6]; draw();
  });
  $("#grad-run").addEventListener("click", () => {
    clearInterval(gradient.timer);
    let n = 0;
    gradient.timer = setInterval(() => {
      step(); n++;
      if (n >= 30 || Math.abs(gradient.x) > 12) clearInterval(gradient.timer);
    }, 140);
  });
  $("#grad-lr").addEventListener("input", (e) => {
    gradient.lr = Number(e.target.value);
    $("#grad-lr-out").textContent = gradient.lr.toFixed(2);
  });
  panel.querySelectorAll("[data-lr]").forEach((btn) =>
    btn.addEventListener("click", () => {
      gradient.lr = Number(btn.getAttribute("data-lr"));
      gradient.x = -2.6; gradient.history = [-2.6];
      renderGradient();
    }));
  draw();
}

/* ---------- diario ---------- */
function renderDiary() {
  const el = $("#diary-timeline");
  if (!state.diary.length) {
    el.innerHTML = honestBox("El diario aún no se ha podido cargar.", "The diary could not be loaded yet.");
    return;
  }
  el.innerHTML = state.diary.map((entry) => `
    <article>
      <time datetime="${esc(entry.date)}">${esc(entry.date)}</time>
      <h3>${esc(lang === "es" ? entry.title_es : entry.title_en)}</h3>
      <p>${esc(lang === "es" ? entry.body_es : entry.body_en)}</p>
    </article>`).join("");
}

/* ---------- arranque ---------- */
function renderAll() {
  renderNav();
  renderCockpit();
  renderChat();
  renderLessons();
  renderTokenizer();
  renderArchitecture();
  renderLab();
  renderPerceptron();
  renderGradient();
  renderDiary();
}

function setLang(newLang) {
  lang = newLang;
  localStorage.setItem("root-lang", lang);
  renderAll();
}
$("#lang-es").addEventListener("click", () => setLang("es"));
$("#lang-en").addEventListener("click", () => setLang("en"));

async function init() {
  renderAll(); // estado honesto inmediato, sin esperar a la red
  try {
    const [status, metrics, checkpoints] = await Promise.all([
      api("status"), api("metrics"), api("checkpoints"),
    ]);
    if (status.ok) state.status = status.data;
    if (metrics.ok) state.metrics = metrics.data.metrics || [];
    if (checkpoints.ok) state.checkpoints = checkpoints.data.checkpoints || [];
  } catch { /* sin servidor API: se mantiene el estado honesto por defecto */ }
  try {
    const resp = await fetch("diario.json");
    if (resp.ok) state.diary = (await resp.json()).entries || [];
  } catch { /* diario no disponible */ }
  try {
    const resp = await fetch("api/tokenizer");
    if (resp.ok) state.tokenizer = createBpeTokenizer(await resp.json());
  } catch { /* tokenizador aún no publicado */ }
  renderAll();

  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("sw.js").catch(() => { /* PWA opcional */ });
  }
}
init();
}
