import LEX from "./lexicon.js";
import { P } from "./params.js";
import { PBF, QUICK, ES_REL, other } from "./consts.js";
import { state, bump } from "./state.js";
import { getJSON, addNames } from "./game.js";
import { TAGC } from "./tag.js";
import { select } from "./actions.js";

/* ---------- 맞대결: 캡션에서 뽑은 '누가 누구를 무엇했다'. 자료는 web/relations.js (이름, 동사, 횟수, 타석 번호) ----------
   예전 화면의 loadRel, relDefault, relVerb, gameBits, showRelSent와 renderRel의 계산을 옮겼다.
   자료 파일은 이 화면을 처음 열 때만 읽는다. 그 자리의 파일을 그대로 읽고(옮기거나 복사하지 않는다), 묶을 때는 첫 화면의 묶음과 따로 묶인다.
   상태는 예전처럼 state에 둔다: 가운데 선수(relId), 고른 줄(relEdge), 받아 둔 경기(relCache) */
if (state.relCache === undefined) Object.assign(state, { relId: P.get("player") || null, relName: "", relEdge: null, relCache: {}, relLoading: false, relMissing: false, relMiss: null, relSent: null });

const REL_SRC = P.get("rel");   // 예전 화면처럼 ?rel=로 다른 파일을 가리킬 수 있다
export const relData = () => window.RELATIONS;
export function loadRel() {
  if (window.RELATIONS || state.relLoading || state.relMissing) return;
  state.relLoading = true;
  const done = ok => { state.relLoading = false; if (!ok || !window.RELATIONS) state.relMissing = true; bump(); };
  if (REL_SRC) { const s = document.createElement("script"); s.src = REL_SRC; s.onload = () => done(true); s.onerror = () => done(false); document.head.appendChild(s); }
  else import("../../../web/relations.js").then(() => done(true), () => done(false));
}
function relDefault(R) {   // 보고 있던 경기에 나온 선수가 있으면 그 선수부터
  for (const p of (state.g ? state.g.plays : [])) for (const id of [p.pid, p.bid]) if (id && R.p[id]) return String(id);
  return QUICK.find(id => R.p[id]) || Object.keys(R.p)[0];
}
function relVerb(vi) {   // [보여 줄 꼴, 언어, 사전 열쇠]. 스페인어로 공부할 때는 스페인어 캡션이 쓰는 꼴로 바꾼다
  const [label, shown, key] = window.RELATIONS.verbs[vi];
  if (state.lang === "es") {
    const s = label.endsWith(")") ? "conecta ante" : ES_REL[label];
    if (s) { const w = s.split(" ").find(x => x !== "le"), k = (LEX.es.forms[w] || []).find(x => x.endsWith("|V")); return [s, "es", k || null]; }
  }
  return [label.endsWith(")") ? shown.replace(/ (off|against)$/, " … $1") : shown, "en", key];
}
/* 지금 보일 것: 자료를 읽는 중(loading), 못 읽었을 때(missing), 가운데 선수와 양쪽의 줄(ok) */
export function relView() {
  const R = window.RELATIONS;
  if (!R) return { kind: state.relMissing ? "missing" : "loading" };
  if (state.relId && !R.p[state.relId]) {   // 가운데에 세울 수 없는 선수. 안내는 다른 선수나 줄을 고를 때까지 둔다
    state.relMiss = R.names[state.relId] || state.relName || "이 선수";
    state.relId = null;
  }
  if (!state.relId) state.relId = relDefault(R);
  const id = String(state.relId), p = R.p[id];
  const top = list => { const m = new Map(); list.forEach(([vi, n]) => { const s = relVerb(vi)[0]; m.set(s, (m.get(s) || 0) + n); }); return [...m.entries()].sort((a, b) => b[1] - a[1]).map(([s, n]) => `${s} ${n}`).join(", "); };
  const row = (dir, k, x) => {
    const [oid, vi, n] = x, fam = R.fam[R.verbs[vi][3]] || "", name = R.names[oid] || "?", [shown, vl, key] = relVerb(vi);
    return { e: dir + k, oid: R.p[oid] ? String(oid) : null, name, shown, vl, key: key && LEX[vl].units[key] ? key : null, fam, n, sel: state.relEdge === dir + k };
  };
  return { kind: "ok", R, id, name: R.names[id], miss: state.relMiss, quick: QUICK.filter(k => R.p[k]).map(k => [k, R.names[k]]),
    ins: p.ie.map((x, k) => row("i", k, x)), outs: p.oe.map((x, k) => row("o", k, x)), ni: p.ni, no: p.no, topIn: top(p.i), topOut: top(p.o),
    note: `캡션 ${p.no + p.ni}건${p.ie.length + p.oe.length < p.no + p.ni ? ` 가운데 ${p.ie.length + p.oe.length}건` : ""}` };
}
/* 찾는 칸의 목록. 캡션이 많은 선수부터 */
export const relNames = R => Object.keys(R.p).sort((a, b) => (R.p[b].no + R.p[b].ni) - (R.p[a].no + R.p[a].ni)).map(k => R.names[k]);
/* 찾는 칸에 적은 이름의 선수. 목록에 없으면 null */
export function relFind(text) {
  const R = window.RELATIONS, q = text.trim().toLowerCase();
  return Object.keys(R.p).find(k => R.names[k].toLowerCase() === q) || null;
}

/* 누르는 일. 예전 화면의 이벤트 처리에서 옮겼다 */
export function pickPlayer(id, name) {   // 이름을 눌렀다: 그 선수가 가운데로 온다
  state.relId = String(id); state.relName = name || ""; state.relEdge = null; state.relMiss = null;
  bump();
}
export function pickEdge(e, id) {   // 동사를 눌렀다: 그 줄을 고르고, 사전에 있는 말이면 카드를 열고, 그 장면의 문장을 받아 온다. 공부 기록은 바꾸지 않는다
  state.relEdge = e; state.relMiss = null;
  if (id) select(id, true); else bump();
  showRelSent();
}

const pending = {};   // 받는 중인 경기. 같은 경기를 겹쳐 부르지 않게 한다
function gameBits(pk) {   // 한 경기의 기록 문장(영어, 스페인어), 캡션, 날짜. 한 번 받은 경기는 다시 받지 않는다
  if (state.relCache[pk]) return Promise.resolve(state.relCache[pk]);
  if (pending[pk]) return pending[pk];
  const get = async () => {
    const [en, es, cEn, cEs, sch] = await Promise.all([
      getJSON(`/v1/game/${pk}/playByPlay?fields=${PBF}`),
      getJSON(`/v1/game/${pk}/playByPlay?language=es&fields=${PBF}`).catch(() => ({})),
      getJSON(`/v1/game/${pk}/content`),
      getJSON(`/v1/game/${pk}/content?language=es`).catch(() => ({})),
      getJSON(`/v1/schedule?sportId=1&gamePk=${pk}`).catch(() => ({}))]);
    const plays = d => { const m = {}; (d.allPlays || []).forEach(p => { const a = p.about || {}; m[p.atBatIndex ?? a.atBatIndex] = { text: (p.result || {}).description || "", inning: a.inning, top: a.isTopInning ?? (a.halfInning === "top") }; }); return m; };
    const items = c => (((c.highlights || {}).highlights || {}).items) || [];
    const esItem = {}; items(cEs).forEach(x => { esItem[x.id] = x; });
    const cap = {};
    items(cEn).forEach(x => {
      if (!x.guid) return;
      const y = esItem[x.id] || {}, c = { tEn: (x.title || "").trim(), dEn: (x.description || "").trim(), tEs: (y.title || "").trim(), dEs: (y.description || "").trim() };
      if (c.tEs === c.tEn) c.tEs = ""; if (c.dEs === c.dEn) c.dEs = "";
      cap[x.guid.slice(0, 8)] = c;
    });
    const day = (sch.dates || [])[0] || {}, g = (day.games || [])[0] || {}, team = side => (((g.teams || {})[side] || {}).team || {}).name || "";
    return (state.relCache[pk] = { en: plays(en), es: plays(es), cap, date: day.date || "", away: team("away"), home: team("home") });
  };
  return (pending[pk] = get().finally(() => { delete pending[pk]; }));
}
/* 고른 줄의 장면을 적은 문장을 받아 온다. 화면은 state.relSent를 보고 그린다 (relSentView) */
export async function showRelSent() {
  const R = window.RELATIONS, id = String(state.relId), key = state.relEdge;
  const x = key && R && R.p[id] && R.p[id][key[0] === "i" ? "ie" : "oe"][+key.slice(1)];
  if (!x) return;
  const [oid, , , pk] = x, s = key[0] === "i" ? oid : id, o = key[0] === "i" ? id : oid;
  if (!state.relCache[pk]) { state.relSent = { id, key, wait: true }; bump(); }
  try {
    const b = await gameBits(pk);
    if (state.relEdge !== key || String(state.relId) !== id) return;
    addNames(R.names[s]); addNames(R.names[o]); TAGC.clear();
    ["en", "es"].forEach(l => ["r", "t", "d"].forEach(t => { delete state.gl["x" + l + t]; }));
    state.relSent = { id, key, b };
  } catch (e) {
    if (state.relEdge !== key || String(state.relId) !== id) return;
    state.relSent = { id, key, err: String(e.message || e) };
  }
  bump();
}
/* 고른 줄 아래에 보일 것: 누가 누구에게, 언제, 그 장면의 기록 문장과 캡션 */
export function relSentView() {
  const R = window.RELATIONS, id = String(state.relId), key = state.relEdge, rs = state.relSent;
  const x = key && R && R.p[id] && R.p[id][key[0] === "i" ? "ie" : "oe"][+key.slice(1)];
  if (!x || !rs || rs.id !== id || rs.key !== key) return null;
  if (rs.wait) return { kind: "wait" };
  if (rs.err) return { kind: "err", err: rs.err };
  const [oid, vi, n, , abi, g8] = x, s = key[0] === "i" ? oid : id, o = key[0] === "i" ? id : oid, vb = R.verbs[vi], b = rs.b;
  const c = b.cap[g8] || {}, row = (kind, l, text, tag) => (text ? [{ kind, l, text, sKey: "x" + l + tag }] : []);
  const one = l => [...row("기록 문장", l, (b[l][abi] || {}).text, "r"), ...row("캡션", l, l === "en" ? c.tEn : c.tEs, "t"),
    ...((l === "en" ? c.dEn : c.dEs) && (l === "en" ? c.dEn !== c.tEn : c.dEs !== c.tEs) ? row("", l, l === "en" ? c.dEn : c.dEs, "d") : [])];
  const pl = b.en[abi] || {};
  return { kind: "ok", head: `${R.names[s]} → ${R.names[o]}`,
    when: `${R.fam[vb[3]]}${n > 1 ? `, ${n}번 가운데 가장 최근 장면` : ""}${b.date ? `, ${b.date}` : ""}${pl.inning ? ` ${pl.inning}회${pl.top ? "초" : "말"}` : ""}${b.away ? `, ${b.away} 대 ${b.home}` : ""}.`,
    rows: [...one(state.lang), ...(state.both ? one(other(state.lang)) : [])] };
}

/* 줄의 자리를 재서 곡선을 그린다. 화면이 좁으면 줄 없이 목록으로만 보여 준다. 예전 화면의 drawWires 그대로이고, 화살촉의 색만 모양 파일(rel.css)에 맡겼다 */
export function drawWires(ego) {
  if (!ego) return;
  const $ = (s, el) => el.querySelector(s), $$ = (s, el) => [...el.querySelectorAll(s)];
  ego.classList.toggle("narrow", ego.clientWidth < 640);
  const svg = $(".wires", ego);
  if (ego.classList.contains("narrow")) { svg.innerHTML = ""; return; }
  const box = ego.getBoundingClientRect(), me = $(".me", ego).getBoundingClientRect(), f = x => x.toFixed(1);
  svg.setAttribute("width", box.width); svg.setAttribute("height", box.height);
  const cy = me.top - box.top + me.height / 2, xl = me.left - box.left - 7, xr = me.right - box.left + 7, out = [];
  const fan = (i, n) => Math.max(8 - me.height / 2, Math.min(me.height / 2 - 8, (i - (n - 1) / 2) * 7));
  const ins = $$(".side.in li", ego), outs = $$(".side.out li", ego);
  const wire = (li, d) => out.push(`<path class="wr${li.classList.contains("sel") ? " sel" : ""}" d="${d}" marker-end="url(#${li.classList.contains("sel") ? "arrs" : "arr"})"/>`);
  ins.forEach((li, i) => { const r = li.getBoundingClientRect(), x = r.right - box.left + 6, y = r.top - box.top + 16, ty = cy + fan(i, ins.length);
    wire(li, `M${f(x)},${f(y)} C${f(x + 40)},${f(y)} ${f(xl - 44)},${f(ty)} ${f(xl)},${f(ty)}`); });
  outs.forEach((li, i) => { const r = li.getBoundingClientRect(), x = r.left - box.left - 8, y = r.top - box.top + 16, sy = cy + fan(i, outs.length);
    wire(li, `M${f(xr)},${f(sy)} C${f(xr + 44)},${f(sy)} ${f(x - 40)},${f(y)} ${f(x)},${f(y)}`); });
  const mk = id => `<marker id="${id}" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path class="${id}" d="M0,0 L8,4 L0,8 z"/></marker>`;
  svg.innerHTML = `<defs>${mk("arr")}${mk("arrs")}</defs>` + out.join("");
}
