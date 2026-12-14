import LEX from "./lexicon.js";
import { EVENT_KO } from "./consts.js";
import { state } from "./state.js";

/* ---------- 문장에서 표현 찾기: 이름을 건너뛰고, 사전의 '글에 나오는 꼴'과 가장 길게 맞는 것을 고른다 ---------- */
export const WORD = /[A-Za-zÀ-ÖØ-öø-ÿ0-9][A-Za-zÀ-ÖØ-öø-ÿ0-9'’\-]*/g;
export function tag(text, lang) {
  const forms = LEX[lang].forms, toks = [];
  let m, last = 0;
  WORD.lastIndex = 0;
  while ((m = WORD.exec(text))) {
    if (m.index > last) toks.push({ s: text.slice(last, m.index), w: false });
    toks.push({ s: m[0], w: true, i: m.index });
    last = m.index + m[0].length;
  }
  if (last < text.length) toks.push({ s: text.slice(last), w: false });
  let start = true;
  toks.forEach((t, n) => {
    if (!t.w) { if (/[.!?:]\s*$/.test(t.s)) start = true; return; }
    const base = t.s.replace(/['’]s$/, ""), low = base.toLowerCase(), nx = toks[n + 1];
    const cap = /^[A-ZÀ-Þ]/.test(base) && /[a-zß-ÿ]/.test(base);
    const caps = /^[A-Z]{2,3}$/.test(base) && state.nameTok.has(low);          // TJ, CJ 같은 이름
    const init = /^[A-Z]$/.test(base) && nx && !nx.w && nx.s.startsWith(".");   // J.T. 같은 머리글자
    t.name = (cap && (state.nameTok.has(low) || !start)) || caps || !!init;
    t.low = t.s.toLowerCase().replace(/’/g, "'");
    start = false;
  });
  const out = [];
  for (let i = 0; i < toks.length;) {
    const t = toks[i];
    if (!t.w || t.name || /^\d/.test(t.s)) { out.push({ text: t.s, name: !!t.name, w: t.w }); i++; continue; }
    let hit = null;
    for (let n = 4; n >= 1 && !hit; n--) {
      let j = i, ok = true; const parts = [];
      for (let k = 0; k < n; k++) {
        const w = toks[j];
        if (!w || !w.w || w.name) { ok = false; break; }
        parts.push(w.low);
        if (k < n - 1) { const sep = toks[j + 1]; if (!sep || sep.w || sep.s !== " ") { ok = false; break; } j += 2; }
      }
      if (ok && forms[parts.join(" ")]) hit = { end: j, keys: forms[parts.join(" ")] };
    }
    if (!hit) { out.push({ text: t.s, w: true }); i++; continue; }
    let prev = null;
    for (let k = out.length - 1; k >= 0; k--) if (out[k].text.trim()) { prev = out[k]; break; }
    let key = hit.keys[0];
    if (prev && prev.name) { const v = hit.keys.find(k => k.endsWith("|V")); if (v) key = v; }   // 이름 바로 뒤는 동사로 읽는다
    const e = toks[hit.end];
    out.push({ text: text.slice(t.i, e.i + e.s.length), key });
    i = hit.end + 1;
  }
  out.forEach((s, i) => { if (s.key) { const nx = out.slice(i + 1).find(x => x.text.trim()); s.obj = !!(nx && nx.name); } });   // 뒤에 사람 이름이 오는가
  return out;
}
export const TAGC = new Map();
export function tagged(text, lang) {
  const k = lang + "\n" + text;
  if (!TAGC.has(k)) TAGC.set(k, tag(text, lang));
  return TAGC.get(k);
}
/* 뜻이 "A / B" 꼴이면 A 는 뒤에 사람이 올 때(…을 삼진으로 잡다), B 는 아닐 때(삼진을 당하다). 짧은 뜻은 첫 풀이만 */
export function shortKo(ko, obj) {
  const p = ko.split(" / "), s = p.length > 1 ? p[obj ? 0 : 1] : ko;
  const t = s.split(" (")[0].split(",")[0].replace(/^\([^)]*\)\s*/, "").trim();
  if (t) return t;
  const m = s.match(/:\s*([^)]+)\)/);   // 뜻 전체가 괄호 속 설명일 때
  return m ? m[1].trim() : s.replace(/[()]/g, "").trim();
}
export const fullKo = ko => ko.replace(" / ", ", ");
export const evName = (e, fallback) => LEX.events[e] || EVENT_KO[e] || fallback || e;
export function hint(u) { return u.ev.length && u.ev[0][1] >= 0.4 ? `주로 ${evName(u.ev[0][0])} 장면에 쓰는 말 (뜻 준비 중)` : "뜻 준비 중"; }
