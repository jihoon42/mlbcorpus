import LEX from "./lexicon.js";
import { KIND, CLS, LANG, other } from "./consts.js";
import { state, store, statusOf } from "./state.js";
import { evName, shortKo, fullKo, tagged } from "./tag.js";
import { buildQuiz } from "./quiz.js";
import { prepStart } from "./prep.js";
import { baseLine, nameOf } from "./card.js";
import { gameUnits } from "./game.js";

/* ---------- 풀스크린 듀오링고 레슨 생성기 ----------
   모든 문제는 web/lexicon.json의 실제 통계·뜻·관계(ev, alt, co, x, num)와
   실시간 MLB API 문장(state.g)에서만 만든다. 단어나 숫자를 임의로 지어내지 않는다. */

function shuffle(arr) {
  const a = [...arr];
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

function glossPool(lang) {
  const U = LEX[lang].units;
  return Object.entries(U).filter(([, v]) => v.ko && v.fm && v.fm.length > 0);
}

function pickDistractorUnits(lang, key, count = 3) {
  const U = LEX[lang].units;
  const u = U[key];
  const mine = shortKo(u.ko, false);
  const kind = u.ev.length ? KIND[u.ev[0][0]] : null;
  const pool = glossPool(lang);

  // 1순위: 같은 품사 + 다른 사건 갈래 + 대체어(alt)가 아닌 것
  let cands = pool.filter(([kk, v]) =>
    kk !== key &&
    v.c === u.c &&
    shortKo(v.ko, false) !== mine &&
    !(u.alt || []).includes(kk) &&
    (!kind || !v.ev.length || KIND[v.ev[0][0]] !== kind)
  );
  // 부족하면 품사 제약 완화
  if (cands.length < count) {
    cands = pool.filter(([kk, v]) => kk !== key && shortKo(v.ko, false) !== mine && !(u.alt || []).includes(kk));
  }
  const picked = [];
  const usedKo = new Set([mine.toLowerCase()]);
  const usedForm = new Set([(u.fm[0] || u.u).toLowerCase()]);
  for (const [kk, v] of shuffle(cands)) {
    const k = shortKo(v.ko, false);
    const f = (v.fm[0] || v.u).toLowerCase();
    if (!k || usedKo.has(k.toLowerCase()) || usedForm.has(f)) continue;
    usedKo.add(k.toLowerCase());
    usedForm.add(f);
    picked.push([kk, v]);
    if (picked.length === count) break;
  }
  return picked;
}

function sceneHint(u) {
  if (!u.ev || !u.ev.length) return "";
  const [ev, p] = u.ev[0];
  return `${evName(ev)} 장면 ${Math.round(p * 100)}%`;
}

function makeMeaningQ(lang, key) {
  const U = LEX[lang].units, u = U[key];
  const ds = pickDistractorUnits(lang, key, 3);
  if (ds.length < 3) return null;
  const answer = shortKo(u.ko, false);
  return {
    type: "meaning",
    key,
    lang,
    badge: "뜻 고르기",
    prompt: "이 야구 표현의 뜻은 무엇일까요?",
    word: u.fm[0] || u.u,
    lemma: nameOf(lang, u),
    pos: CLS[u.c] || "",
    hint: sceneHint(u),
    answer,
    opts: shuffle([answer, ...ds.map(([, v]) => shortKo(v.ko, false))]),
    explain: `${u.fm[0] || u.u}: ${fullKo(u.ko)}`,
  };
}

function makeReverseQ(lang, key) {
  const U = LEX[lang].units, u = U[key];
  const ds = pickDistractorUnits(lang, key, 3);
  if (ds.length < 3) return null;
  const answer = u.fm[0] || u.u;
  return {
    type: "reverse",
    key,
    lang,
    badge: "표현 고르기",
    prompt: "다음 뜻에 알맞은 야구 표현을 고르세요",
    cue: fullKo(u.ko),
    pos: CLS[u.c] || "",
    hint: sceneHint(u),
    answer,
    opts: shuffle([answer, ...ds.map(([, v]) => v.fm[0] || v.u)]),
    explain: `${answer}: ${fullKo(u.ko)}`,
  };
}

function makeParadigmQ(lang, key) {
  const U = LEX[lang].units, u = U[key];
  const validAlts = (u.alt || []).filter(k => U[k] && U[k].ko && U[k].fm?.length);
  if (!validAlts.length) return null;
  const altKey = validAlts[0];
  const altU = U[altKey];
  const answer = altU.fm[0] || altU.u;
  const ds = pickDistractorUnits(lang, key, 4).filter(([kk]) => kk !== altKey && !(u.alt || []).includes(kk)).slice(0, 3);
  if (ds.length < 3) return null;
  const evText = u.ev[0] ? `${evName(u.ev[0][0])} 장면에서` : "같은 야구 장면에서";
  return {
    type: "paradigm",
    key,
    lang,
    badge: "계열 관계 · 바꿔 쓸 말",
    prompt: `${evText} 이 말 대신 바꿔 쓸 수 있는 표현은?`,
    word: u.fm[0] || u.u,
    wordKo: shortKo(u.ko, false),
    hint: sceneHint(u),
    answer,
    opts: shuffle([answer, ...ds.map(([, v]) => v.fm[0] || v.u)]),
    explain: `${u.fm[0] || u.u} ↔ ${answer} (${shortKo(altU.ko, false)}). 같은 장면에서 서로 바꿔 쓰는 계열 관계예요.`,
  };
}

function makeSceneQ(lang, key) {
  const U = LEX[lang].units, u = U[key];
  if (!u.ev || !u.ev.length || u.ev[0][1] < 0.5) return null;
  const topEv = u.ev[0][0];
  const answer = evName(topEv);
  const allEvs = Object.keys(LEX.events).filter(e => e !== topEv && evName(e) !== answer);
  const otherEvs = shuffle(allEvs).slice(0, 3).map(e => evName(e));
  if (otherEvs.length < 3) return null;
  const pct = Math.round(u.ev[0][1] * 100);
  return {
    type: "scene",
    key,
    lang,
    badge: "지시 대상 · 쓰이는 장면",
    prompt: "이 표현이 가장 자주 쓰이는 경기 장면은?",
    word: u.fm[0] || u.u,
    wordKo: shortKo(u.ko, false),
    hint: `캡션 ${u.f.toLocaleString()}회 등장`,
    answer,
    opts: shuffle([answer, ...otherEvs]),
    explain: `${u.fm[0] || u.u}(${shortKo(u.ko, false)})는 실제 MLB 캡션의 ${pct}%가 '${answer}' 장면에서 쓰였어요.`,
  };
}

function makePairsQ(lang, keys) {
  const U = LEX[lang].units;
  const items = [];
  const usedKo = new Set();
  const usedW = new Set();
  for (const k of shuffle(keys)) {
    const u = U[k];
    if (!u || !u.ko) continue;
    const w = u.fm[0] || u.u;
    const ko = shortKo(u.ko, false);
    if (!w || !ko || usedKo.has(ko.toLowerCase()) || usedW.has(w.toLowerCase())) continue;
    usedKo.add(ko.toLowerCase());
    usedW.add(w.toLowerCase());
    items.push({ key: k, word: w, ko });
    if (items.length === 4) break;
  }
  if (items.length < 4) return null;
  return {
    type: "pairs",
    lang,
    badge: "짝 맞추기",
    prompt: "영어·스페인어 표현과 알맞은 한국어 뜻을 연결하세요",
    pairs: items,
    left: shuffle(items.map(x => ({ id: x.key, text: x.word }))),
    right: shuffle(items.map(x => ({ id: x.key, text: x.ko }))),
  };
}

function makeCrossQ(lang, key) {
  const U = LEX[lang].units, u = U[key];
  const o = other(lang), OU = LEX[o].units;
  if (!u.x || !u.x.length) return null;
  const [xKey, prob] = u.x[0];
  if (!OU[xKey] || !OU[xKey].fm?.length || prob < 0.35) return null;
  const answer = OU[xKey].fm[0] || OU[xKey].u;
  const ds = pickDistractorUnits(o, xKey, 3);
  if (ds.length < 3) return null;
  return {
    type: "cross",
    key,
    lang,
    targetLang: o,
    badge: `${LANG[lang]} ↔ ${LANG[o]} 대응`,
    prompt: `같은 장면을 ${LANG[o]} 중계에서는 어떻게 표현할까요?`,
    word: u.fm[0] || u.u,
    wordKo: shortKo(u.ko, false),
    hint: `실제 병렬 코퍼스 대응률 ${Math.round(prob * 100)}%`,
    answer,
    opts: shuffle([answer, ...ds.map(([, v]) => v.fm[0] || v.u)]),
    explain: `${LANG[lang]} '${u.fm[0] || u.u}'는 ${LANG[o]} 캡션에서 ${Math.round(prob * 100)}% 확률로 '${answer}'와 대응해요.`,
  };
}

/* ---------- 1. 주제별 기초 코스 레슨 생성 ---------- */
export function buildTopicLesson(lang, node) {
  const U = LEX[lang].units;
  const pool = (node.keys || []).filter(k => U[k] && U[k].ko);
  // 아직 안 본 말과 공부할 말 우선
  const sorted = [...pool].sort((a, b) => {
    const rank = { study: 0, new: 1, known: 2 };
    return rank[statusOf(lang, a)] - rank[statusOf(lang, b)] || Math.random() - 0.5;
  });

  const qs = [];
  const used = new Set();

  if (node.focus === "paradigm") {
    // 계열관계 + 장면 + 짝 맞추기 중심 마스터 레슨
    for (const k of sorted) {
      if (qs.length >= 3) break;
      const q = makeParadigmQ(lang, k);
      if (q) { qs.push(q); used.add(k); }
    }
    for (const k of sorted) {
      if (qs.length >= 5) break;
      if (used.has(k)) continue;
      const q = makeSceneQ(lang, k) || makeMeaningQ(lang, k);
      if (q) { qs.push(q); used.add(k); }
    }
  } else {
    // 표준 레슨: 뜻 고르기 2 + 표현 고르기 2 + (장면 or 계열 or 교차언어) 2 + 짝 맞추기 1 = 7문제!
    const pick = sorted.slice(0, 8);
    pick.forEach((k, idx) => {
      if (qs.length >= 6) return;
      let q = null;
      if (idx === 0 || idx === 3) q = makeMeaningQ(lang, k);
      else if (idx === 1 || idx === 4) q = makeReverseQ(lang, k);
      else if (idx === 2) q = (state.both && makeCrossQ(lang, k)) || makeSceneQ(lang, k) || makeMeaningQ(lang, k);
      else if (idx === 5) q = makeParadigmQ(lang, k) || makeSceneQ(lang, k) || makeReverseQ(lang, k);
      if (q) { qs.push(q); used.add(k); }
    });
  }

  // 짝 맞추기(Tap Pairs) 추가!
  const pairQ = makePairsQ(lang, sorted);
  if (pairQ) qs.splice(Math.min(3, qs.length), 0, pairQ);

  return {
    id: node.id,
    kind: "topic",
    nodeId: node.id,
    title: node.title,
    subtitle: node.sub,
    lang,
    xpReward: node.xp || 20,
    qs,
  };
}

/* ---------- 2. 실제 경기 문장 기반 실전 드릴 (quiz.js 로직 재사용 + Tap Pairs 결합) ---------- */
export function buildGameQuizLesson(lang, { limit = 10, nodeId, title, subtitle, xpReward = 35 } = {}) {
  state.quiz = null;
  buildQuiz();
  const raw = (state.quiz && state.quiz.qs) || [];
  const U = LEX[lang].units;

  const converted = raw.slice(0, limit).map(q => {
    if (q.type === "order") {
      return {
        type: "order",
        lang,
        badge: `${q.p.inning}회${q.p.top ? "초" : "말"} 문장 조립`,
        prompt: "단어 타일을 순서대로 눌러 실제 기록 문장을 완성하세요",
        p: q.p,
        at: q.at,
        order: q.order,
        n: q.n,
        explain: `${q.at.join(" ")}.${q.n > 1 ? ` 같은 틀의 문장이 이 경기에 ${q.n}번 나와요.` : ""}`,
      };
    }
    const u = U[q.key];
    const alts = (u.ev.length && u.ev[0][1] >= 0.5 ? u.alt || [] : [])
      .map(k => (U[k] || {}).fm).filter(Boolean).map(f => f[0]).slice(0, 3);
    return {
      type: q.type === "form" ? "context_form" : "context_meaning",
      key: q.key,
      lang,
      badge: `${q.o.p.inning}회${q.o.p.top ? "초" : "말"} ${q.o.kind}${q.was === "study" ? " · 복습" : ""}`,
      prompt: q.type === "form" ? "빈칸에 들어갈 야구 표현을 고르세요" : "강조된 표현의 알맞은 뜻을 고르세요",
      o: q.o,
      cue: q.cue,
      answer: q.answer,
      opts: q.opts,
      alts,
      explain: `${u.fm[0] || u.u}: ${fullKo(u.ko)}`,
    };
  });

  // 경기 속 glossed 표현으로 Tap Pairs 1문제 추가!
  if (state.g) {
    const guKeys = [...gameUnits(lang).keys()].filter(k => U[k]?.ko);
    const pairQ = makePairsQ(lang, guKeys);
    if (pairQ && converted.length >= 3) {
      converted.splice(Math.min(3, converted.length), 0, pairQ);
    }
  }

  return {
    id: nodeId || `game-quiz-${Date.now()}`,
    kind: "quiz",
    nodeId,
    title: title || "경기 실전 드릴",
    subtitle: subtitle || "실제 경기 문장으로 푸는 종합 문제",
    lang,
    xpReward,
    qs: converted,
  };
}

/* ---------- 3. 경기 전 핵심 표현 워밍업 스프린트 (prep.js 선별 로직 활용) ---------- */
export function buildPrepLesson(lang, { nodeId, xpReward = 20 } = {}) {
  state.prep = null;
  prepStart();
  const pr = state.prep;
  const U = LEX[lang].units;
  const list = (pr && pr.list) || [];

  const qs = list.map((it, idx) => {
    const u = U[it.key];
    const segs = it.ex ? tagged(it.ex, lang) : null;
    const seg = segs ? segs.find(s => s.key === it.key) || {} : {};
    const was = statusOf(lang, it.key) === "study";
    return {
      type: "flash",
      key: it.key,
      lang,
      badge: was ? "지난번 공부할 말" : `이 경기 ${it.n}회 등장`,
      prompt: "강조된 야구 표현의 뜻을 먼저 떠올려 보세요",
      segs,
      word: u.fm[0] || u.u,
      ko: fullKo(u.ko),
      base: baseLine(lang, u),
      hint: sceneHint(u),
      more: u.ko.includes(" / ") && seg.key
        ? `이 문장에서는 "${shortKo(u.ko, seg.obj)}"입니다. 뒤에 선수 이름이 ${seg.obj ? "오지 않으면" : "오면"} "${shortKo(u.ko, !seg.obj)}"입니다.`
        : "",
      idx,
    };
  });

  // 워밍업 카드 뒤에 방금 본 말로 4짝 맞추기 마무리!
  const pairQ = makePairsQ(lang, list.map(x => x.key));
  if (pairQ) qs.push(pairQ);

  return {
    id: nodeId || `game-prep-${Date.now()}`,
    kind: "prep",
    nodeId,
    title: "경기 전 핵심 워밍업",
    subtitle: "이 경기에 자주 등장하는 낯선 표현 먼저 익히기",
    lang,
    xpReward,
    qs,
  };
}

/* ---------- 4. 약점(공부할 말) 집중 복습 레슨 ---------- */
export function buildReviewLesson(lang) {
  const U = LEX[lang].units;
  let keys = [...store.study[lang]].filter(k => U[k] && U[k].ko);
  let isFallback = false;
  if (keys.length < 4) {
    isFallback = true;
    const extra = Object.entries(U)
      .filter(([k, v]) => v.ko && v.t === 1 && !keys.includes(k))
      .sort((a, b) => b[1].f - a[1].f)
      .map(([k]) => k);
    keys = [...keys, ...extra.slice(0, 8 - keys.length)];
  }
  const picked = shuffle(keys).slice(0, 6);
  const qs = [];
  picked.forEach((k, i) => {
    const q = i % 2 === 0 ? makeMeaningQ(lang, k) : makeReverseQ(lang, k);
    if (q) qs.push(q);
  });
  const pairQ = makePairsQ(lang, picked);
  if (pairQ) qs.splice(Math.min(2, qs.length), 0, pairQ);

  return {
    id: `review-${Date.now()}`,
    kind: "review",
    nodeId: null,
    title: isFallback ? "핵심 표현 빠른 복습" : "공부할 말 집중 복습",
    subtitle: isFallback ? "가장 자주 쓰이는 MLB 핵심 표현을 다져요" : `공부할 말 ${store.study[lang].size}개 중 핵심 표현을 복습해요`,
    lang,
    xpReward: 20,
    qs,
  };
}
