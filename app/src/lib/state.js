import { P } from "./params.js";

/* 공부 기록과 학습 상태(이 브라우저의 localStorage pbw3에만 남긴다).
   표현의 열쇠와 학습 진행도만 저장하고 MLB 문장 원문은 어디에도 저장하지 않는다. */
const KEY = "pbw3";

export function todayStr() {
  const d = new Date();
  const y = d.getFullYear(), m = String(d.getMonth() + 1).padStart(2, "0"), day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

function yesterdayStr() {
  const d = new Date();
  d.setDate(d.getDate() - 1);
  const y = d.getFullYear(), m = String(d.getMonth() + 1).padStart(2, "0"), day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

export function loadStore() {
  let d = {};
  try { d = JSON.parse(localStorage.getItem(KEY) || "{}") || {}; } catch (e) { /* 저장이 막힌 환경에서는 이번 방문 동안만 기억한다 */ }
  const set = (o, l) => new Set(((o || {})[l]) || []);
  const today = todayStr();
  const dailyXp = d.dailyDate === today ? Number(d.dailyXp || 0) : 0;
  let streak = Number(d.streak || 0);
  if (d.lastStudyDate && d.lastStudyDate !== today && d.lastStudyDate !== yesterdayStr()) streak = 0;
  const known = { en: set(d.known, "en"), es: set(d.known, "es") };
  const study = { en: set(d.study, "en"), es: set(d.study, "es") };
  const hasProgress = known.en.size + known.es.size + study.en.size + study.es.size > 0 || (Array.isArray(d.read) && d.read.length > 0);
  return {
    lang: d.lang === "en" || d.lang === "es" ? d.lang : "",
    both: !!d.both,
    read: Array.isArray(d.read) ? d.read : [],
    known,
    study,
    onboarded: d.onboarded === true || hasProgress,
    xp: Number(d.xp || 0),
    dailyXp,
    dailyDate: today,
    dailyGoal: Number(d.dailyGoal || 50),
    streak,
    lastStudyDate: d.lastStudyDate || "",
    completedNodes: { en: set(d.completedNodes, "en"), es: set(d.completedNodes, "es") },
    sound: d.sound !== false,
    courseMode: d.courseMode === "topic" ? "topic" : "game",
  };
}

export function saveStore() {
  const arr = o => ({ en: [...o.en], es: [...o.es] });
  try {
    localStorage.setItem(KEY, JSON.stringify({
      lang: store.lang,
      both: store.both,
      read: store.read,
      known: arr(store.known),
      study: arr(store.study),
      onboarded: store.onboarded,
      xp: store.xp,
      dailyXp: store.dailyXp,
      dailyDate: store.dailyDate,
      dailyGoal: store.dailyGoal,
      streak: store.streak,
      lastStudyDate: store.lastStudyDate,
      completedNodes: arr(store.completedNodes),
      sound: store.sound,
      courseMode: store.courseMode,
    }));
  } catch (e) { /* 위와 같음 */ }
}

export const store = loadStore();
if (P.get("lang") === "en" || P.get("lang") === "es") store.lang = P.get("lang");
if (P.get("both")) store.both = P.get("both") === "1";

/* 화면의 상태. 기존 계산 모듈(game.js, tag.js, rel.js, prep.js, quiz.js)이 기대하는 필드를 모두 유지한다. */
export const state = {
  date: P.get("date") || "2026-10-28",
  pk: null,
  g: null,
  lang: store.lang || "en",
  both: store.both,
  nameTok: new Set(),
  sel: null,
  sheet: false,
  gl: {},
  checked: new Set(),
  read: new Set(),
  looked: {},
  rv: {},
  base: { en: 0, es: 0 },
  sched: { status: "idle", games: [] },
  msg: null,
  /* 듀오링고형 확장 상태 */
  activeHalf: null,       // 경기 읽기에서 현재 집중하고 있는 반 이닝 (null이면 전체 보기 또는 첫 미완료 이닝)
  readerView: "inning",   // "inning" | "all" | "patterns" | "recap"
  lesson: null,           // 풀스크린 레슨 실행기 상태
  toast: null,            // 짧은 XP/완료 토스트 알림
};

export const statusOf = (l, key) => (store.study[l].has(key) ? "study" : store.known[l].has(key) ? "known" : "new");
export function markKnown(l, key) { store.study[l].delete(key); store.known[l].add(key); }
export function markStudy(l, key) { store.known[l].delete(key); store.study[l].add(key); }

export function addXp(amount) {
  const n = Math.max(0, Math.round(amount || 0));
  if (!n) return;
  const today = todayStr();
  if (store.dailyDate !== today) { store.dailyDate = today; store.dailyXp = 0; }
  store.xp += n;
  store.dailyXp += n;
  if (store.lastStudyDate !== today) {
    store.streak = store.lastStudyDate === yesterdayStr() ? store.streak + 1 : 1;
    store.lastStudyDate = today;
  }
  saveStore();
}

export function markNodeDone(nodeId, lang = state.lang) {
  if (!nodeId) return;
  store.completedNodes[lang].add(nodeId);
  saveStore();
}

export function isNodeDone(nodeId, lang = state.lang) {
  return store.completedNodes[lang].has(nodeId);
}

/* 상태가 바뀌면 화면에 알린다. 컴포넌트는 hooks.js의 useVersion, useSnap으로 듣는다 */
let ver = 0;
const subs = new Set();
export const subscribe = f => { subs.add(f); return () => subs.delete(f); };
export const version = () => ver;
export const bump = () => { ver++; subs.forEach(f => f()); };
