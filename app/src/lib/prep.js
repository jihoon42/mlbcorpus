import LEX from "./lexicon.js";
import { state, store, bump, saveStore, statusOf, markKnown, markStudy } from "./state.js";
import { gameUnits } from "./game.js";
import { tagged, shortKo, fullKo } from "./tag.js";
import { baseLine } from "./card.js";

/* ---------- 예습: 지난번에 몰랐던 말과 이 경기에 자주 나오는 낯선 말을 먼저 떠올려 본다 ----------
   예전 화면의 prepStart, prepAct와 renderPrep의 계산을 옮겼다. 상태는 예전처럼 state.prep(지금 넘기는 카드 묶음)과
   state.prepSeen(이 경기에서 이미 낸 말)에 둔다. 경기를 열 때 game.js가 둘을 비우고, 언어를 바꾸면 actions.js가 prep을 비운다 */
if (!state.prepSeen) { state.prep = null; state.prepSeen = { en: new Set(), es: new Set() }; }

export function prepStart() {
  const l = state.lang, gu = gameUnits(l), U = LEX[l].units, seen = state.prepSeen[l];   // 이 경기에서 이미 예습한 말은 다시 내지 않는다
  const mine = [...gu.entries()].filter(([k]) => U[k].ko && !seen.has(k) && statusOf(l, k) === "study").sort((a, b) => b[1].n - a[1].n).map(([key, e]) => ({ key, ex: e.ex, n: e.n }));
  const away = [...store.study[l]].filter(k => U[k] && U[k].ko && !gu.has(k) && !seen.has(k)).sort((a, b) => U[b].f - U[a].f).map(key => ({ key, ex: null, n: 0 }));
  const fresh = [...gu.entries()].filter(([k]) => U[k].ko && !seen.has(k) && statusOf(l, k) === "new").sort((a, b) => b[1].n - a[1].n || U[a[0]].t - U[b[0]].t).map(([key, e]) => ({ key, ex: e.ex, n: e.n }));
  state.prep = { lang: l, list: [...mine.slice(0, 6), ...away.slice(0, 3), ...fresh].slice(0, 10), i: 0, shown: false, res: [] };
  state.prep.list.forEach(x => seen.add(x.key));
}
/* 지금의 카드 묶음. 없거나 언어가 바뀌었으면 새로 고른다 */
export function prepNow() {
  if (!state.prep || state.prep.lang !== state.lang) prepStart();
  return state.prep;
}
export function prepAct(what) {   // show: 뜻 보기, k: 아는 말, s: 모르는 말, again: 낯선 말을 더 고른다
  const pr = state.prep, l = state.lang;
  if (!pr) return;
  if (what === "again") state.prep = null;
  else if (pr.i >= pr.list.length) return;
  else if (what === "show" || (what === "s" && !pr.shown)) pr.shown = true;   // 모른다고 하면 뜻부터 보여 준다
  else { (what === "k" ? markKnown : markStudy)(l, pr.list[pr.i].key); pr.res[pr.i] = what; pr.i++; pr.shown = false; saveStore(); }
  bump();
}
/* 지금 보일 것: 예습할 말이 없을 때(none), 다 넘겼을 때(done), 카드 한 장(card) */
export function prepView() {
  const l = state.lang, pr = prepNow(), U = LEX[l].units, n = pr.list.length;
  if (!n) return { kind: "none", pr };
  if (pr.i >= n) return { kind: "done", pr, n, k: pr.res.filter(x => x === "k").length };
  const it = pr.list[pr.i], u = U[it.key], was = statusOf(l, it.key) === "study";
  const segs = it.ex ? tagged(it.ex, l) : null, seg = segs ? segs.find(s => s.key === it.key) || {} : {};
  return { kind: "card", pr, l, i: pr.i, key: it.key, segs, lone: u.fm[0] || u.u, shown: pr.shown,
    cnt: `${pr.i + 1} / ${n}. ${it.ex ? `${was ? "지난번에 몰랐던 말입니다. " : ""}이 경기에 ${it.n}번 나옵니다.` : "지난번에 몰랐던 말입니다. 이 경기에는 나오지 않습니다."}`,
    ko: fullKo(u.ko), base: baseLine(l, u),
    more: u.ko.includes(" / ") && seg.key ? `이 문장에서는 "${shortKo(u.ko, seg.obj)}"입니다. 뒤에 선수 이름이 ${seg.obj ? "오지 않으면" : "오면"} "${shortKo(u.ko, !seg.obj)}"입니다.` : "" };
}
