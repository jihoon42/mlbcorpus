import { P } from "./params.js";

/* 예전 화면의 공부 기록(pbw2)을 건드리지 않게 다른 이름을 쓴다. 표현의 열쇠와 상태만 남기고 문장은 남기지 않는다 */
const KEY = "pbw3";

/* ---------- 공부 기록 (이 브라우저에만 남는다) ---------- */
export function loadStore() {
  let d = {};
  try { d = JSON.parse(localStorage.getItem(KEY) || "{}") || {}; } catch (e) { /* 저장이 막힌 환경에서는 이번 방문 동안만 기억한다 */ }
  const set = (o, l) => new Set(((o || {})[l]) || []);
  return { lang: d.lang === "en" || d.lang === "es" ? d.lang : "", both: !!d.both, read: Array.isArray(d.read) ? d.read : [],
    known: { en: set(d.known, "en"), es: set(d.known, "es") }, study: { en: set(d.study, "en"), es: set(d.study, "es") } };
}
export function saveStore() {
  const arr = o => ({ en: [...o.en], es: [...o.es] });
  try { localStorage.setItem(KEY, JSON.stringify({ lang: store.lang, both: store.both, read: store.read, known: arr(store.known), study: arr(store.study) })); } catch (e) { /* 위와 같음 */ }
}
export const store = loadStore();
if (P.get("lang") === "en" || P.get("lang") === "es") store.lang = P.get("lang");
if (P.get("both")) store.both = P.get("both") === "1";
/* 화면의 상태. 예전 화면의 state와 같은 칸을 쓴다. 영어를 먼저 옮겼으므로 고른 언어가 없으면 영어로 연다.
   sheet는 좁은 화면에서 카드를 아래에서 올려 보일지, sched는 그날의 경기 목록, msg는 받지 못했을 때의 안내다 */
export const state = { date: P.get("date") || "2026-10-28", pk: null, g: null, lang: store.lang || "en", both: store.both,
  nameTok: new Set(), sel: null, sheet: false, gl: {}, checked: new Set(), read: new Set(), looked: {}, rv: {}, base: { en: 0, es: 0 },
  sched: { status: "idle", games: [] }, msg: null };
export const statusOf = (l, key) => (store.study[l].has(key) ? "study" : store.known[l].has(key) ? "known" : "new");
export function markKnown(l, key) { store.study[l].delete(key); store.known[l].add(key); }
export function markStudy(l, key) { store.known[l].delete(key); store.study[l].add(key); }

/* 상태가 바뀌면 화면에 알린다. 컴포넌트는 hooks.js의 useVersion, useSnap으로 듣는다 */
let ver = 0;
const subs = new Set();
export const subscribe = f => { subs.add(f); return () => subs.delete(f); };
export const version = () => ver;
export const bump = () => { ver++; subs.forEach(f => f()); };
