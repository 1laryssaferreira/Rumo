const COLS = [
  { id: "interesse", n: "Interesse" }, { id: "enviada", n: "Candidatura enviada" },
  { id: "entrevista", n: "Entrevista" }, { id: "proposta", n: "Proposta" }, { id: "encerrada", n: "Encerrada" },
];
let state = { perfil: {}, vagas: [] };
let iaOnline = false;
let textoVaga = "";

const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const list = (s) => String(s || "").split(",").map((x) => x.trim()).filter(Boolean);
const fmtD = (iso) => { try { return new Date(iso).toLocaleDateString("pt-BR", { day: "2-digit", month: "short" }); } catch { return ""; } };
const fmtDT = (iso) => { try { return new Date(iso).toLocaleString("pt-BR", { weekday: "short", day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" }); } catch { return ""; } };

function toast(t) { const el = $("#toast"); el.textContent = t; el.classList.add("on"); clearTimeout(el._t); el._t = setTimeout(() => el.classList.remove("on"), 2200); }

async function api(path, opts = {}) {
  const r = await fetch(path, { headers: { "Content-Type": "application/json" }, ...opts, body: opts.body ? JSON.stringify(opts.body) : undefined });
  if (r.status === 204) return null;
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.erro || "Algo deu errado. Tente de novo.");
  return data;
}
function trocarVaga(v) { const i = state.vagas.findIndex((x) => x.id === v.id); if (i >= 0) state.vagas[i] = v; else state.vagas.push(v); }

/* ---------- abas ---------- */
document.querySelectorAll("nav.tabs button").forEach((b) => (b.onclick = () => showView(b.dataset.v)));
function showView(v) {
  document.querySelectorAll("nav.tabs button").forEach((b) => b.setAttribute("aria-selected", b.dataset.v === v));
  document.querySelectorAll("section.view").forEach((s) => s.classList.toggle("on", s.id === "v-" + v));
  if (v === "painel") renderPainel();
  if (v === "entrevista") renderSel();
  if (v === "perfil") fillPerfil();
}

/* ---------- quadro ---------- */
function renderBoard() {
  const b = $("#board"); b.innerHTML = "";
  $("#emptyBoard").hidden = state.vagas.length > 0;
  COLS.forEach((c) => {
    const vs = state.vagas.filter((v) => v.coluna === c.id);
    const col = document.createElement("div"); col.className = "col"; col.dataset.col = c.id;
    col.innerHTML = `<div class="col-head"><h3>${c.n}</h3><span>${vs.length}</span></div>`;
    if (!vs.length) col.insertAdjacentHTML("beforeend", `<div class="empty-col">Nada aqui.</div>`);
    vs.forEach((v) => {
      const card = document.createElement("button"); card.className = "card"; card.draggable = true;
      const chips = [`<span class="chip">${esc(v.modelo || "não informado")}</span>`];
      if (v.compat) chips.push(`<span class="chip ${v.compat.score >= 70 ? "g" : v.compat.score >= 45 ? "l" : "w"}">${v.compat.score}% compatível</span>`);
      if (v.entrevista_em && new Date(v.entrevista_em) > new Date()) chips.push(`<span class="chip l">Entrevista ${fmtD(v.entrevista_em)}</span>`);
      card.innerHTML = `<div class="co">${esc(v.empresa || "Empresa não informada")}</div><div class="role">${esc(v.cargo || "Cargo não informado")}</div><div class="meta">${chips.join("")}</div>`;
      card.onclick = () => openVaga(v.id);
      card.ondragstart = (e) => e.dataTransfer.setData("text/plain", v.id);
      col.appendChild(card);
    });
    col.ondragover = (e) => { e.preventDefault(); col.classList.add("over"); };
    col.ondragleave = () => col.classList.remove("over");
    col.ondrop = (e) => { e.preventDefault(); col.classList.remove("over"); moveVaga(e.dataTransfer.getData("text/plain"), c.id); };
    b.appendChild(col);
  });
  renderReminder();
}
async function moveVaga(id, col) {
  const v = state.vagas.find((x) => x.id === id); if (!v || v.coluna === col) return;
  try { trocarVaga(await api(`/api/vagas/${id}`, { method: "PATCH", body: { coluna: col } })); renderBoard(); toast("Movida para " + COLS.find((c) => c.id === col).n); }
  catch (e) { toast(e.message); }
}
function renderReminder() {
  const now = new Date(), lim = new Date(now.getTime() + 7 * 864e5);
  const prox = state.vagas.filter((v) => v.entrevista_em && new Date(v.entrevista_em) > now && new Date(v.entrevista_em) < lim)
    .sort((a, b) => new Date(a.entrevista_em) - new Date(b.entrevista_em));
  const el = $("#reminder");
  if (!prox.length) { el.classList.remove("on"); return; }
  const v = prox[0]; const dias = Math.ceil((new Date(v.entrevista_em) - now) / 864e5);
  el.innerHTML = `<b>Lembrete:</b> entrevista na ${esc(v.empresa)} (${esc(v.cargo)}) — ${esc(fmtDT(v.entrevista_em))}${dias <= 1 ? ", é hoje ou amanhã" : `, daqui a ${dias} dias`}.${prox.length > 1 ? ` Mais ${prox.length - 1} nesta semana.` : ""}`;
  el.classList.add("on");
}

/* ---------- modais ---------- */
function openSheet(el) { $("#overlay").classList.add("on"); el.classList.add("on"); }
function closeSheets() { $("#overlay").classList.remove("on"); document.querySelectorAll(".sheet").forEach((s) => s.classList.remove("on")); }
$("#overlay").onclick = closeSheets;
document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeSheets(); });
document.addEventListener("click", (e) => { if (e.target.closest("[data-close]")) closeSheets(); });

function novaVaga() {
  $("#txtVaga").value = ""; $("#errNova").textContent = ""; textoVaga = "";
  $("#stepCola").hidden = false; $("#stepConf").hidden = true;
  openSheet($("#mNova")); setTimeout(() => $("#txtVaga").focus(), 50);
}
$("#btnNova").onclick = novaVaga; $("#btnNova2").onclick = novaVaga;
$("#btnVoltar").onclick = () => { $("#stepCola").hidden = false; $("#stepConf").hidden = true; };
function fillConf(d) {
  $("#cEmp").value = d.empresa && d.empresa !== "não informado" ? d.empresa : "";
  $("#cCargo").value = d.cargo && d.cargo !== "não informado" ? d.cargo : "";
  $("#cMod").value = d.modelo || "não informado";
  $("#cLocal").value = d.local && d.local !== "não informado" ? d.local : "";
  $("#cTec").value = (d.tecnicos || []).join(", "); $("#cCom").value = (d.comportamentais || []).join(", ");
  $("#stepCola").hidden = true; $("#stepConf").hidden = false;
}
$("#btnManual").onclick = () => fillConf({});
$("#btnAnalisar").onclick = async () => {
  const txt = $("#txtVaga").value.trim();
  const btn = $("#btnAnalisar"); btn.disabled = true; btn.textContent = "Analisando…"; $("#errNova").textContent = "";
  try {
    const d = await api("/api/vagas/analisar", { method: "POST", body: { texto: txt } });
    textoVaga = txt; fillConf(d);
    if (d.fonte === "offline") toast("Analisada no modo offline (sem chave do Gemini)");
  } catch (e) { $("#errNova").textContent = e.message; }
  finally { btn.disabled = false; btn.textContent = "Analisar vaga"; }
};
$("#btnSalvarVaga").onclick = async () => {
  try {
    const v = await api("/api/vagas", { method: "POST", body: {
      empresa: $("#cEmp").value, cargo: $("#cCargo").value, modelo: $("#cMod").value, local: $("#cLocal").value,
      tecnicos: list($("#cTec").value), comportamentais: list($("#cCom").value), texto: textoVaga || $("#txtVaga").value,
    } });
    trocarVaga(v); renderBoard(); closeSheets(); toast("Vaga salva em Interesse");
  } catch (e) { toast(e.message); }
};

/* ---------- detalhe da vaga ---------- */
function gaugeSVG(score) {
  const ang = -90 + (180 * Math.max(0, Math.min(100, score || 0))) / 100;
  return `<svg class="gauge" viewBox="0 0 150 92" role="img" aria-label="Compatibilidade de ${score}%">
    <defs><linearGradient id="gg" x1="0" x2="1"><stop offset="0" stop-color="var(--lilac)"/><stop offset="1" stop-color="var(--blue)"/></linearGradient></defs>
    <path d="M12 80 A63 63 0 0 1 138 80" fill="none" stroke="var(--line)" stroke-width="12" stroke-linecap="round"/>
    <path d="M12 80 A63 63 0 0 1 138 80" fill="none" stroke="url(#gg)" stroke-width="12" stroke-linecap="round" pathLength="100" stroke-dasharray="${score} 100"/>
    <g class="needle" style="transform:rotate(-90deg)" data-ang="${ang}"><path d="M75 22 L80 80 L75 86 L70 80 Z" fill="var(--ink)"/></g>
    <circle cx="75" cy="80" r="6" fill="var(--surface)" stroke="var(--ink)" stroke-width="2.5"/></svg>`;
}
function openVaga(id) {
  const v = state.vagas.find((x) => x.id === id); if (!v) return;
  const d = $("#dVaga");
  const reqs = (arr, cls) => arr && arr.length ? `<div class="req-list">${arr.map((r) => `<span class="chip ${cls}">${esc(r)}</span>`).join("")}</div>` : `<p class="note">Nenhum informado.</p>`;
  d.innerHTML = `
  <div class="sheet-head"><div><div class="note">${esc(v.empresa || "Empresa não informada")} · ${esc(v.modelo)}${v.local ? " · " + esc(v.local) : ""}</div><h2 id="dTitle">${esc(v.cargo || "Cargo não informado")}</h2></div><button class="x" data-close aria-label="Fechar">×</button></div>
  <div class="block"><label class="f" for="dCol" style="margin-top:0">Etapa</label>
    <select class="t" id="dCol">${COLS.map((c) => `<option value="${c.id}"${c.id === v.coluna ? " selected" : ""}>${c.n}</option>`).join("")}</select></div>
  <div class="block"><h3>Requisitos técnicos</h3>${reqs(v.tecnicos, "")}</div>
  <div class="block"><h3>Requisitos comportamentais</h3>${reqs(v.comportamentais, "l")}</div>
  <div class="block"><h3>Compatibilidade com o seu perfil</h3><div id="compatBox"></div></div>
  <div class="block"><label class="f" for="dEnt" style="margin-top:0">Data da entrevista <small>(gera lembrete)</small></label>
    <input class="t" type="datetime-local" id="dEnt" value="${esc(v.entrevista_em || "")}"></div>
  <div class="block"><label class="f" for="dNotas" style="margin-top:0">Anotações</label><textarea class="t" id="dNotas" rows="3" placeholder="Nome do recrutador, links, próximos passos…">${esc(v.notas || "")}</textarea></div>
  <div class="block"><h3>Histórico</h3><ul class="hist">${(v.historico || []).map((h) => `<li>${esc((COLS.find((c) => c.id === h.coluna) || {}).n || h.coluna)}<span>${esc(fmtD(h.data))}</span></li>`).join("")}</ul></div>
  <div class="row block"><button class="btn ghost" id="dTreinar">Treinar entrevista</button><button class="btn danger" id="dDel">Excluir vaga</button></div>`;
  openSheet(d);
  renderCompat(v);
  $("#dCol").onchange = async (e) => { await moveVaga(v.id, e.target.value); openVaga(v.id); };
  $("#dEnt").onchange = async (e) => { trocarVaga(await api(`/api/vagas/${v.id}`, { method: "PATCH", body: { entrevista_em: e.target.value } })); renderBoard(); };
  let t; $("#dNotas").oninput = (e) => { clearTimeout(t); t = setTimeout(async () => trocarVaga(await api(`/api/vagas/${v.id}`, { method: "PATCH", body: { notas: e.target.value } })), 600); };
  $("#dTreinar").onclick = () => { closeSheets(); showView("entrevista"); $("#selVaga").value = v.id; };
  $("#dDel").onclick = async () => {
    if (!confirm("Excluir esta vaga? Isso não pode ser desfeito.")) return;
    await api(`/api/vagas/${v.id}`, { method: "DELETE" });
    state.vagas = state.vagas.filter((x) => x.id !== v.id); renderBoard(); closeSheets(); toast("Vaga excluída");
  };
}
const NOMES_COMP = { tecnicos: "Requisitos técnicos", comportamentais: "Comportamentais", texto: "Similaridade TF-IDF" };
function renderCompat(v) {
  const box = $("#compatBox"); if (!box) return;
  const c = v.compat;
  let html = "";
  if (c) {
    html += `<div class="compat">${gaugeSVG(c.score)}<div><div class="score">${c.score}<small>%</small></div>
      ${c.dica ? `<p class="note" style="margin:6px 0 0">${esc(c.dica)}</p>` : ""}</div></div>
      <div class="breakdown">${Object.entries(c.componentes || {}).map(([k, val]) => `<div class="bar"><span class="name">${NOMES_COMP[k] || k}</span><div class="track"><div class="fill" style="width:${val}%"></div></div><span>${val}%</span></div>`).join("")}</div>
      ${(c.termos_em_comum || []).length ? `<p class="note" style="margin:10px 0 0">Termos em comum entre o seu perfil e a vaga:</p><div class="terms">${c.termos_em_comum.map((t) => `<span class="chip l">${esc(t)}</span>`).join("")}</div>` : ""}
      <div class="grid2" style="margin-top:12px">
      <div><h3 style="font-family:var(--body);font-size:13px;color:var(--good)">O que você já tem</h3><ul class="compat-list">${(c.tem || []).map((x) => `<li>${esc(x)}</li>`).join("") || "<li>—</li>"}</ul></div>
      <div><h3 style="font-family:var(--body);font-size:13px;color:var(--warn)">O que está faltando</h3><ul class="compat-list">${(c.falta || []).map((x) => `<li>${esc(x)}</li>`).join("") || "<li>—</li>"}</ul></div></div>
      ${(c.sugestoes || []).length ? `<h3 style="font-family:var(--body);font-size:13px;margin-top:14px">Como descrever suas experiências para esta vaga</h3>${c.sugestoes.map((s) => `<div class="sug"><b>${esc(s.experiencia || "")}</b>${esc(s.texto || "")}</div>`).join("")}` : ""}
      ${(c.plano_estudo || []).length ? `<h3 style="font-family:var(--body);font-size:13px;margin-top:14px">Plano de estudo</h3><ul class="compat-list">${c.plano_estudo.map((p) => `<li>${esc(p)}</li>`).join("")}</ul>` : ""}`;
  } else {
    html += `<p class="note">Compare os requisitos com o seu perfil usando machine learning${iaOnline ? " e receba sugestões da IA" : ""}.</p>`;
  }
  html += `<div class="row" style="margin-top:10px"><button class="btn soft small" id="btnCompat">${c ? "Recalcular" : "Calcular compatibilidade"}</button><span class="note" id="compatSt"></span></div>`;
  box.innerHTML = html;
  const n = box.querySelector(".needle");
  if (n) requestAnimationFrame(() => requestAnimationFrame(() => { n.style.transform = `rotate(${n.dataset.ang}deg)`; }));
  $("#btnCompat").onclick = async () => {
    $("#btnCompat").disabled = true; $("#compatSt").textContent = "Calculando…";
    try { const nv = await api(`/api/vagas/${v.id}/compatibilidade`, { method: "POST" }); trocarVaga(nv); renderBoard(); renderCompat(nv); }
    catch (e) { $("#compatSt").textContent = e.message; $("#btnCompat").disabled = false; }
  };
}

/* ---------- perfil ---------- */
const PF = { pNome: "nome", pObj: "objetivo", pForm: "formacao", pExp: "experiencias", pHab: "habilidades", pProj: "projetos" };
function fillPerfil() { Object.entries(PF).forEach(([id, k]) => ($("#" + id).value = state.perfil[k] || "")); }
$("#btnSalvarPerfil").onclick = async () => {
  const body = {}; Object.entries(PF).forEach(([id, k]) => (body[k] = $("#" + id).value.trim()));
  try { state.perfil = await api("/api/perfil", { method: "PUT", body }); $("#perfilStatus").textContent = "Perfil salvo. Recalcule a compatibilidade das vagas para atualizar."; toast("Perfil salvo"); }
  catch (e) { toast(e.message); }
};

/* ---------- entrevista ---------- */
let turnos = [];
function renderSel() {
  const s = $("#selVaga"), cur = s.value;
  s.innerHTML = state.vagas.length ? state.vagas.map((v) => `<option value="${v.id}">${esc(v.cargo || "Vaga")} — ${esc(v.empresa || "")}</option>`).join("") : `<option value="">Adicione uma vaga primeiro</option>`;
  if (cur && state.vagas.some((v) => v.id === cur)) s.value = cur;
  $("#btnIniciar").disabled = !state.vagas.length;
}
function fmtMsg(t) { return esc(t).replace(/\*\*(.+?)\*\*/g, "$1").replace(/(Pontos fortes:|O que melhorar:|Próxima pergunta:|Primeira pergunta:)/g, "<strong>$1</strong>"); }
function addMsg(role, text) { const el = document.createElement("div"); el.className = "msg " + (role === "user" ? "me" : "ai"); el.innerHTML = fmtMsg(text); $("#msgs").appendChild(el); $("#msgs").scrollTop = 1e9; return el; }
async function perguntar() {
  const bolha = addMsg("assistant", "Pensando…");
  $("#btnEnviar").disabled = true; $("#resp").disabled = true;
  try {
    const r = await api("/api/entrevista", { method: "POST", body: { vaga_id: $("#selVaga").value, turnos } });
    bolha.innerHTML = fmtMsg(r.texto); turnos.push({ role: "assistant", content: r.texto });
  } catch (e) { bolha.remove(); if (turnos.length && turnos[turnos.length - 1].role === "user") turnos.pop(); toast(e.message); }
  finally { $("#btnEnviar").disabled = false; $("#resp").disabled = false; $("#resp").focus(); $("#msgs").scrollTop = 1e9; }
}
$("#btnIniciar").onclick = () => { if (!$("#selVaga").value) return; turnos = []; $("#msgs").innerHTML = ""; perguntar(); };
function enviar() {
  const t = $("#resp").value.trim(); if (!t || !turnos.length) return;
  $("#resp").value = ""; addMsg("user", t); turnos.push({ role: "user", content: t }); perguntar();
}
$("#btnEnviar").onclick = enviar;
$("#resp").addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); enviar(); } });

/* ---------- painel ---------- */
async function renderPainel() {
  let p; try { p = await api("/api/painel"); } catch (e) { toast(e.message); return; }
  $("#stats").innerHTML = [
    [p.total, "vagas salvas"], [p.enviadas, "candidaturas enviadas"], [p.taxa_entrevista + "%", "chegaram à entrevista"],
    [p.compat_media === null ? "—" : p.compat_media + "%", "compatibilidade média"],
  ].map(([n, l]) => `<div class="stat"><div class="n">${n}</div><div class="l">${l}</div></div>`).join("");
  const max = p.habilidades.length ? p.habilidades[0].vagas : 1;
  $("#skills").innerHTML = p.habilidades.length
    ? p.habilidades.map((h) => `<div class="bar"><span class="name" title="${esc(h.nome)}">${esc(h.nome)}</span><div class="track"><div class="fill${h.tenho ? " have" : ""}" style="width:${(h.vagas / max) * 100}%"></div></div><span>${h.vagas}</span></div>`).join("")
    : `<p class="note">Adicione vagas para ver quais habilidades aparecem mais.</p>`;
  const now = new Date();
  const up = state.vagas.filter((v) => v.entrevista_em && new Date(v.entrevista_em) > now).sort((a, b) => new Date(a.entrevista_em) - new Date(b.entrevista_em));
  $("#upcoming").innerHTML = up.length ? up.map((v) => `<li>${esc(v.empresa)} — ${esc(v.cargo)}<span>${esc(fmtDT(v.entrevista_em))}</span></li>`).join("") : `<li class="note">Nenhuma entrevista marcada. Adicione a data no card da vaga.</li>`;
  $("#study").innerHTML = p.estudar ? `<div class="study"><b>Próxima habilidade para estudar:</b> ${esc(p.estudar.nome)} — aparece em ${p.estudar.vagas} das suas vagas e ainda não está no seu perfil.</div>` : "";
  const m = p.modelo;
  if (!m.treinado) {
    $("#mlBox").innerHTML = `<p class="note">${esc(m.motivo)} (${m.exemplos}/${m.minimo} exemplos)</p><p class="note">Conforme você move as vagas para Entrevista ou Encerrada, o modelo aprende quais tipos de vaga dão mais retorno para você.</p>`;
  } else {
    $("#mlBox").innerHTML = `<p class="note">Treinado com ${m.exemplos} vagas · acerto no treino: ${m.acuracia_treino}%</p>
      <div class="grid2"><div>${m.previsoes.length ? m.previsoes.map((x) => `<div class="prob"><span>${esc(x.empresa)} — ${esc(x.cargo)}</span><b>${x.probabilidade}%</b></div>`).join("") : `<p class="note">Nenhuma vaga em andamento com compatibilidade calculada.</p>`}</div>
      <div><p class="note" style="margin-top:0">O que mais pesa no seu histórico:</p>${m.pesos.slice(0, 4).map((w) => `<div class="prob"><span>${esc(w.feature)}</span><span class="${w.peso >= 0 ? "chip g" : "chip w"}">${w.peso >= 0 ? "+" : ""}${w.peso}</span></div>`).join("")}</div></div>`;
  }
}

/* ---------- início ---------- */
(async () => {
  try {
    const s = await api("/api/estado");
    state = { perfil: s.perfil, vagas: s.vagas }; iaOnline = s.ia_online;
    const b = $("#iaBadge"); b.hidden = false; b.textContent = iaOnline ? "Gemini conectado" : "Modo offline"; b.classList.toggle("off", !iaOnline);
    b.title = iaOnline ? "Usando IA generativa + machine learning" : "Sem GEMINI_API_KEY: usando só os modelos locais";
  } catch (e) { toast("Não consegui carregar os dados do servidor"); }
  renderBoard(); renderSel();
})();
