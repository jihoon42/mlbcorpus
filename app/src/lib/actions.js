import LEX from "./lexicon.js";
import { split, narrow } from "./consts.js";
import { state, store, bump, saveStore, markKnown, markStudy, addXp, markNodeDone } from "./state.js";
import { tagged } from "./tag.js";
import { capText, loadDate } from "./game.js";
import { playSound } from "./sound.js";

/* 사용자 동작 처리. 기존 actions.js 계약을 지키면서 게이미피케이션(XP, 사운드, 토스트, 레슨 실행)을 통합한다. */
let toastTimer = null;
export function showToast(text, tone = "green") {
  clearTimeout(toastTimer);
  state.toast = { id: Date.now(), text, tone };
  bump();
  toastTimer = setTimeout(() => { state.toast = null; bump(); }, 2600);
}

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

export function select(id, sheet = true) {
  playSound("tap");
  showCard(id, sheet);
  bump();
}

export function closeCard() { idleCard(); bump(); }

export function lookup({ id, w, o, sKey, hk, free }) {
  const [l, key] = split(id);
  playSound("tap");
  const strip = addGloss(sKey, { id, w, o });
  if (!free) {
    markStudy(l, key);
    saveStore();
    if (hk) { (state.looked[hk] || (state.looked[hk] = new Set())).add(id); delete state.rv[id]; }
  }
  showCard(id, !strip || !narrow());
  bump();
}

export function basic(sKey, low, w) {
  playSound("tap");
  addGloss(sKey, { b: low, w });
  bump();
}

export function doneHalf(key) {
  const l = state.lang;
  const already = state.read.has(key);
  let newlyKnown = 0;
  for (const p of state.g.plays) if (p.half === key) for (const text of [p[l], capText(p, l)]) if (text)
    for (const s of tagged(text, l)) if (s.key && !store.study[l].has(s.key) && !store.known[l].has(s.key)) {
      store.known[l].add(s.key);
      newlyKnown++;
    }
  state.read.add(key);
  store.read = [...store.read.filter(x => x[0] !== state.pk), [state.pk, [...state.read]]].slice(-40);
  if (!already) {
    addXp(10);
    markNodeDone(`game:${state.pk}:half:${key}`, l);
    playSound("correct");
    showToast(`이닝 읽기 완료! +10 XP${newlyKnown ? ` · 아는 말 +${newlyKnown}` : ""}`, "green");
  }
  saveStore();
  bump();
}

export function review(id, what) {
  const [l, key] = split(id);
  state.rv[id] = what;
  if (what === "known") {
    markKnown(l, key);
    addXp(2);
    playSound("correct");
    saveStore();
  } else {
    playSound("tap");
  }
  bump();
}

export function mark(id, what) {
  const [l, key] = split(id);
  (what === "known" ? markKnown : markStudy)(l, key);
  if (what === "known") playSound("correct"); else playSound("tap");
  saveStore();
  showCard(id, true);
  bump();
}

export function showAnswer(abi) {
  playSound("flip");
  state.checked.add(abi);
  bump();
}

export function setLang(l) {
  if (l !== "en" && l !== "es") return;
  playSound("tap");
  store.lang = state.lang = l;
  saveStore();
  state.prep = null;
  state.quiz = null;
  idleCard();
  bump();
}

export function setBoth(v) {
  playSound("tap");
  store.both = state.both = !!v;
  saveStore();
  bump();
}

export function setSound(v) {
  store.sound = !!v;
  saveStore();
  if (store.sound) playSound("tap");
  bump();
}

export function setCourseMode(mode) {
  playSound("tap");
  store.courseMode = mode === "topic" ? "topic" : "game";
  saveStore();
  bump();
}

export function setReaderView(view, halfKey) {
  playSound("tap");
  state.readerView = view;
  if (halfKey) state.activeHalf = halfKey;
  bump();
}

export function setActiveHalf(halfKey) {
  playSound("tap");
  state.activeHalf = halfKey;
  bump();
}

export function completeOnboarding(lang) {
  if (lang === "en" || lang === "es") {
    store.lang = state.lang = lang;
  }
  store.onboarded = true;
  saveStore();
  playSound("complete");
  bump();
}

export function setDate(v) {
  if (v) {
    state.date = v;
    state.pk = null;
    state.g = null;
    state.activeHalf = null;
    idleCard();
    bump();
    loadDate();
  }
}

export function launchLesson(lessonObj) {
  playSound("tap");
  state.lesson = lessonObj;
  idleCard();
  bump();
}

export function closeLesson() {
  state.lesson = null;
  bump();
}
