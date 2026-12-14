import LEX from "./lexicon.js";
import { KIND } from "./consts.js";
import { state, store, bump, saveStore, statusOf, markKnown, markStudy } from "./state.js";
import { gameUnits } from "./game.js";
import { tagged, shortKo } from "./tag.js";
import { sentences, skeleton, patterns } from "./patterns.js";

/* ---------- 문제: 공부할 말부터 묻는다. 맞히면 아는 말, 틀리면 공부할 말 ----------
   세 가지로 묻는다. 빈칸에 넣을 말 고르기(같은 자리에 올 수 있는 말 가운데 고른다), 뜻 고르기, 순서 맞추기(말을 이어 문장의 틀을 만든다).
   예전 화면의 rng, atoms, orderItems, buildQuiz를 그대로 옮겼다. 같은 경기와 같은 공부 기록이면 같은 문제가 같은 차례로 나온다.
   상태는 예전처럼 state.quiz에 둔다. 경기를 열 때 game.js가, 언어를 바꿀 때 actions.js가 비운다 */
function rng(seed) { let x = seed % 2147483647 || 7; return () => (x = x * 48271 % 2147483647) / 2147483647; }
function atoms(segs) {   // 문장을 덩이로 쪼갠다. 이름은 한 덩이, 이름 앞의 자리 이름(first baseman, jardinero derecho)도 이름과 한 덩이, 문장부호는 앞뒤 낱말에 붙인다
  const out = []; let pre = "", glue = false;
  for (const s of segs) {
    let last = out[out.length - 1];
    if (!(s.key || s.w)) {
      const t = s.text;
      if (!/\s/.test(t)) { if (last) { last.text += t; glue = true; } else pre += t; continue; }
      if (last) last.text += t.slice(0, t.search(/\s/));
      pre = t.slice(t.search(/\s(?!.*\s)/) + 1); glue = false; continue;
    }
    const text = pre + s.text; pre = "";
    if (last && glue) { last.text += text; last.tail = last.tail && !!s.name; last.pure = last.pure && !!s.name; last.nm = last.nm || !!s.name; last.cls = null; glue = false; continue; }
    if (s.name && last && last.tail) { last.text += " " + text; continue; }
    if (s.name) {
      let t = text, pure = true;
      while (out.length > 1 && (last = out[out.length - 1]).cls && last.cls !== "V" && !/[,;:)]$/.test(last.text)) { t = out.pop().text + " " + t; pure = false; }
      out.push({ text: t, tail: true, pure, nm: true, cls: null });
      continue;
    }
    out.push({ text, tail: false, pure: false, nm: false, cls: s.key ? s.key.slice(-1) : null });
  }
  if (out.length) out[out.length - 1].text = out[out.length - 1].text.replace(/[.!?]+$/, "");
  return out;
}
function orderItems(l, rand) {   // 타자 말고 이름이 하나까지만 나오는 문장을 고른다. 야수가 둘이면 누가 누구에게 던졌는지로 답이 갈려서다
  const c = [];
  for (const p of state.g.plays) {
    if (!p[l]) continue;
    const sen = sentences(tagged(p[l], l))[0];
    if (!sen) continue;
    const at = atoms(sen);
    if (at.length < 4 || at.length > 9 || !at[0].pure || at.filter(a => a.nm).length > 2) continue;
    c.push({ p, at: at.map(a => a.text), key: skeleton(sen).key, x: rand() });
  }
  c.sort((a, b) => a.x - b.x);
  patterns(l);
  const out = [], seen = new Set();
  for (const it of c) {
    if (seen.has(it.key) || seen.has(it.p.type)) continue;
    seen.add(it.key); seen.add(it.p.type);
    let order = it.at.map((_, i) => i);
    for (let t = 0; t < 8 && order.every((v, i) => v === i); t++) order = order.map(i => [rand(), i]).sort((a, b) => a[0] - b[0]).map(x => x[1]);
    out.push({ type: "order", p: it.p, at: it.at, order, picked: [], done: null, n: (state.g.pn[l].get(it.key) || {}).n || 1 });
    if (out.length === 2) break;
  }
  return out;
}
export function buildQuiz() {
  const l = state.lang, g = state.g, U = LEX[l].units, rand = rng(g.pk * (l === "es" ? 3 : 1) + store.study[l].size * 31 + store.known[l].size);
  const occ = new Map();
  for (const [k, e] of gameUnits(l)) if (U[k].ko && e.fit.length) occ.set(k, e.fit);
  const rank = { study: 0, new: 1, known: 2 }, pos = k => /(baseman|fielder|shortstop|catcher|pitcher)\|/.test(k);
  // 공부할 말이 먼저. 꾸미는 말은 문맥에 따라 뜻이 달라져서, 공부할 말에 든 것만 묻는다.
  // 그다음은 영어(중급)는 두 글을 통틀어 드문 말부터, 스페인어(입문)는 흔한 말부터. 공부할 말이 아니면 같은 종류가 몰리지 않게 둘까지만, 수비 위치는 하나만 낸다
  const cand = [...occ.keys()].filter(k => U[k].c !== "M" || statusOf(l, k) === "study").map(k => ({ k, r: rank[statusOf(l, k)], f: U[k].f + (U[k].fo || 0), x: rand() }))
    .sort((a, b) => a.r - b.r || (l === "en" ? a.f - b.f : b.f - a.f) || a.x - b.x);
  const keys = [], cap = new Map(); let npos = 0;
  for (const c of cand) {
    if (keys.length === 8) break;
    if (c.r > 0) {
      const u = U[c.k], bucket = u.c + (u.ev[0] ? u.ev[0][0] : "");
      if ((cap.get(bucket) || 0) >= 2 || (pos(c.k) && npos >= 1)) continue;
      cap.set(bucket, (cap.get(bucket) || 0) + 1); if (pos(c.k)) npos++;
    }
    keys.push(c);
  }
  const pool = Object.entries(U).filter(([, v]) => v.ko && v.t <= 2 && v.fm[0]);
  const third = l === "en" ? /s$/ : /[ae]$/, qs = [];
  keys.forEach(({ k }, n) => {
    const list = occ.get(k), o = list[Math.floor(rand() * list.length)], u = U[k], seg = o.segs[o.i];
    const kind = u.ev.length ? KIND[u.ev[0][0]] : null, mine = shortKo(u.ko, seg.obj);
    const cands = pool.filter(([kk, v]) => kk !== k && v.c === u.c && shortKo(v.ko, false) !== mine && !(u.alt || []).includes(kk) && (!kind || !v.ev.length || KIND[v.ev[0][0]] !== kind));
    if (cands.length < 3) return;
    const acr = /^[A-Z0-9]{2,5}$/.test(seg.text);   // NL, RBI 같은 약어는 꼴을 고르게 하면 답이 드러나므로 뜻만 묻는다
    const type = acr || n % 2 ? "meaning" : "form", answer = type === "form" ? seg.text : mine;
    const up = /^[A-ZÀ-Þ][a-zß-ÿ]/.test(seg.text), fit = s => (up ? s.charAt(0).toUpperCase() + s.slice(1) : s);   // 문장 첫머리면 보기도 대문자로
    const formOf = v => fit((third.test(seg.text.split(" ")[0]) && v.fm.find(f => third.test(f.split(" ")[0]))) || v.fm[0]);
    const ds = [];
    for (let t = 0; ds.length < 3 && t < 200; t++) {
      const v = cands[Math.floor(rand() * cands.length)][1], d = type === "form" ? formOf(v) : shortKo(v.ko, false);
      if (d && !ds.includes(d) && d.toLowerCase() !== answer.toLowerCase()) ds.push(d);
    }
    if (ds.length < 3) return;
    qs.push({ key: k, type, o, answer, cue: mine, was: statusOf(l, k), picked: null, opts: [answer, ...ds].map(x => [rand(), x]).sort((a, b) => a[0] - b[0]).map(x => x[1]) });
  });
  const ord = orderItems(l, rand);   // 다섯째와 마지막 문제는 순서 맞추기
  if (ord[0]) qs.splice(Math.min(4, qs.length), 0, ord[0]);
  if (ord[1]) qs.push(ord[1]);
  state.quiz = { lang: l, qs };
}
export const qDone = q => (q.type === "order" ? q.done !== null : q.picked !== null);
export const qRight = q => (q.type === "order" ? q.done === true : q.picked === q.answer);
/* 지금의 문제 묶음. 없거나 언어가 바뀌었으면 새로 만든다 */
export function quizNow() {
  if (!state.quiz || state.quiz.lang !== state.lang) buildQuiz();
  return state.quiz;
}

/* 누르는 일. 예전 화면의 이벤트 처리에서 옮겼다 */
export function pickOpt(n, o) {   // 보기를 골랐다. 맞히면 아는 말, 틀리면 공부할 말
  const q = state.quiz.qs[n];
  if (q.picked !== null) return;
  q.picked = o; (q.picked === q.answer ? markKnown : markStudy)(state.lang, q.key); saveStore();
  bump();
}
export function pickChunk(n, i, where) {   // 순서 맞추기: 아래의 말을 누르면 놓이고(pool), 놓인 말을 누르면 빠진다(built). 다 놓으면 채점한다
  const q = state.quiz.qs[n];
  if (q.done !== null) return;
  if (where === "pool") { if (!q.picked.includes(i)) q.picked.push(i); } else q.picked = q.picked.filter(x => x !== i);
  if (q.picked.length === q.at.length) q.done = q.picked.map(x => q.at[x]).join(" ") === q.at.join(" ");
  bump();
}
export function quizAgain() { state.quiz = null; bump(); }   // 다른 문제 풀기
