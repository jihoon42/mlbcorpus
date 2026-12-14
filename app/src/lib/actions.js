import LEX from "./lexicon.js";
import { split, narrow } from "./consts.js";
import { state, store, bump, saveStore, markKnown, markStudy } from "./state.js";
import { tagged } from "./tag.js";
import { capText, loadDate } from "./game.js";

/* 누르는 일들. 예전 화면의 이벤트 처리에서 계산만 옮겼다. 화면을 고치는 대신 bump()로 알린다 */

/* 문장 아래의 뜻풀이 줄. 누른 자리에서만 뜻을 보여 준다. 같은 말이 다음에 또 나오면 다시 떠올려 보게 하려는 것 */
function addGloss(sKey, entry) {
  if (!sKey) return false;
  const list = state.gl[sKey] || (state.gl[sKey] = []);
  if (!list.some(x => (entry.b ? x.b === entry.b : x.id === entry.id))) list.push(entry);
  return true;
}
function showCard(id, sheet = true) {
  const [l, key] = split(id);
  if (!LEX[l].units[key]) return;
  state.sel = id;
  state.sheet = sheet || state.sheet;
}
function idleCard() { state.sel = null; state.sheet = false; }

export function select(id, sheet) { showCard(id, sheet); bump(); }
export function closeCard() { idleCard(); bump(); }
export function lookup({ id, w, o, sKey, hk, free }) {   // 표현을 눌렀다: 그 자리에 뜻을 보이고, 공부할 말로 적고, 카드를 연다
  const [l, key] = split(id);
  const strip = addGloss(sKey, { id, w, o });
  if (!free) {
    markStudy(l, key); saveStore();
    if (hk) { (state.looked[hk] || (state.looked[hk] = new Set())).add(id); delete state.rv[id]; }
  }
  showCard(id, !strip || !narrow());   // 좁은 화면에서는 뜻풀이 줄이 먼저고, 카드는 그 줄을 누르면 열린다
  bump();
}
export function basic(sKey, low, w) { addGloss(sKey, { b: low, w }); bump(); }   // 스페인어 기초 낱말
export function doneHalf(key) {   // 이 회에서 누르지 않은 말은 아는 말로
  const l = state.lang;
  for (const p of state.g.plays) if (p.half === key) for (const text of [p[l], capText(p, l)]) if (text)
    for (const s of tagged(text, l)) if (s.key && !store.study[l].has(s.key)) store.known[l].add(s.key);
  state.read.add(key);
  store.read = [...store.read.filter(x => x[0] !== state.pk), [state.pk, [...state.read]]].slice(-40);   // 최근 마흔 경기까지만 기억한다
  saveStore();
  bump();
}
export function review(id, what) {   // 한 회를 읽은 뒤의 복습: open, known, still
  const [l, key] = split(id);
  state.rv[id] = what;
  if (what === "known") { markKnown(l, key); saveStore(); }
  bump();
}
export function mark(id, what) {
  const [l, key] = split(id);
  (what === "known" ? markKnown : markStudy)(l, key); saveStore();
  showCard(id, true);
  bump();
}
export function showAnswer(abi) { state.checked.add(abi); bump(); }
export function setLang(l) { store.lang = state.lang = l; saveStore(); state.prep = null; state.quiz = null; idleCard(); bump(); }   // 언어를 바꾸면 예습과 문제는 새로 고른다
export function setBoth(v) { store.both = state.both = v; saveStore(); bump(); }
export function setDate(v) { if (v) { state.date = v; state.pk = null; state.g = null; idleCard(); bump(); loadDate(); } }
