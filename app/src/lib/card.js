import LEX from "./lexicon.js";
import { CLS, LANG, TIER, split, other } from "./consts.js";
import { state, store, statusOf } from "./state.js";
import { evName, fullKo, hint } from "./tag.js";

export function nameOf(l, u) {   // 카드에 적는 이름. 묶인 스페인어 표현은 기본형을 이은 이름(primero base)이 글에 없는 꼴일 때가 있다. 그럴 때는 글에 가장 자주 나온 꼴(primera base)을 쓴다
  if (l !== "es" || u.c === "V" || !u.u.includes(" ") || !u.fm.length) return u.u;
  return u.fm.some(f => f.toLowerCase() === u.u.toLowerCase()) ? u.u : u.fm[0];
}
/* 기본형과 꼴. 스페인어 동사에는 입문자용 풀이를 한 줄 붙인다. 예전 화면은 HTML을 돌려줬고 여기서는 글자만 돌려준다 */
export function baseLine(l, u) {
  if (u.c !== "V" && u.fm.length < 2) return "";
  let s = `기본형 ${nameOf(l, u)}${u.fm.length ? `, 글에 나오는 꼴 ${u.fm.join(", ")}` : ""}.`;
  if (l === "es" && u.c === "V") s += u.u.endsWith("se") ? " se가 붙으면 주어 자신에게 일어나는 일입니다 (se poncha: 삼진을 당하다)." : " -a나 -e로 끝나면 '그가 ~한다', -ó는 '~했다', -ndo는 '~하면서'입니다.";
  return s;
}

/* ---------- 표현 카드: 뜻, 쓰이는 장면, 말의 자리(두 축) ----------
   예전 화면의 showCard에서 무엇을 보여 줄지 고르는 계산만 옮겼다. 그리는 일은 components/Card.jsx가 한다.
   alt는 같은 장면에 바꿔 쓸 말(세로), co는 한 문장에 같이 쓰는 말(가로), xs는 다른 언어의 표현이다 */
export function cardData(id) {
  const [l, key] = split(id), u = LEX[l].units[key], o = other(l);
  if (!u) return null;
  const st = statusOf(l, key);
  const chip = (ll, k, extra = "") => { const x = LEX[ll].units[k]; return x ? { id: ll + ":" + k, lang: ll, text: x.fm[0] || x.u, extra } : null; };
  const evs = (u.ev || []).map(([e, p]) => ({ name: evName(e), pct: Math.round(p * 100) }));
  const sg = x => (x > 0 ? "+" : "") + x;
  const nu = !u.num ? [] : Object.entries(u.num).map(([e, [n, sp, an, di, dsp, dan, ddi]]) =>
    `이 말로 적힌 ${evName(e)} ${n.toLocaleString()}개의 타구는 평균 ${sp} mph, 발사각 ${an}°, 비거리 ${di} ft입니다. 같은 사건 전체 평균과의 차이는 속도 ${sg(dsp)}, 발사각 ${sg(dan)}°, 비거리 ${sg(ddi)} ft.`);
  const e0 = u.ev[0] && u.ev[0][0];
  const seen = new Set([(u.fm[0] || u.u).toLowerCase()]), once = k => { const x = LEX[l].units[k], t = x && (x.fm[0] || x.u).toLowerCase(); if (!x || seen.has(t)) return false; seen.add(t); return true; };
  const alt = (u.alt || []).filter(once).slice(0, 6).map(k => { const x = LEX[l].units[k]; return chip(l, k, x.num && x.num[e0] ? `${x.num[e0][3]} ft` : ""); });
  const co = (u.co || []).filter(once).slice(0, 6).map(k => chip(l, k));
  const xs = !state.both ? [] : [...(u.x || [])].sort((a, b) => b[1] - a[1]).map(([k, p]) => chip(o, k, `${Math.round(p * 100)}%`)).filter(Boolean);
  return { id, l, o, st, name: nameOf(l, u), lang: LANG[l], cls: CLS[u.c] || "", group: u.g ? LEX.groups[u.g] || "" : "",
    ko: u.ko ? fullKo(u.ko) : "", hint: hint(u), base: baseLine(l, u),
    freq: `${TIER[u.t]}. 캡션에 ${u.f.toLocaleString()}번${u.fo ? `, 기록 문장에 ${u.fo.toLocaleString()}번` : ""} 나왔습니다.`,
    evs, nu, alt, co, xs, center: u.fm[0] || u.u };
}
/* 고른 말이 없을 때는 공부할 말 목록을 보여 준다 (예전 화면의 idleCard) */
export function idleData() {
  const l = state.lang, U = LEX[l].units, st = [...store.study[l]].filter(k => U[k]).reverse();
  return { l, n: st.length, chips: st.slice(0, 60).map(k => ({ id: l + ":" + k, text: U[k].fm[0] || U[k].u })), more: st.length > 60, known: store.known[l].size };
}
