import { state } from "./state.js";
import { tagged } from "./tag.js";

/* ---------- 문형: 기록 문장은 몇 가지 틀로 쓰인다. 가로가 틀(통합 관계), 세로가 그 자리에 갈아 끼우는 말(계열 관계) ----------
   예전 화면의 sentences, skeleton, patterns를 그대로 옮겼다. 순서 맞추기 문제도 문장을 나누는 데 이것을 쓴다 */
export function sentences(segs) {
  const out = []; let cur = [], prev = "";
  for (const s of segs) {
    cur.push(s);
    if (s.key || s.w) { prev = s.text; continue; }
    if (/[.!?]/.test(s.text) && !/^(Jr|Sr|[A-Z])$/.test(prev)) { out.push(cur); cur = []; }
  }
  if (cur.some(s => s.key || s.w)) out.push(cur);
  return out;
}
export function skeleton(sen) {
  const parts = [], lit = t => { const last = parts[parts.length - 1]; if (last && last.t === "L") last.text += t; else parts.push({ t: "L", text: t }); };
  for (const s of sen) {
    const last = parts[parts.length - 1];
    if (s.name) { if (!last || last.t !== "P") parts.push({ t: "P" }); }
    else if (s.key) parts.push({ t: "S", key: s.key, text: s.text });
    else if (s.w) { if (last && last.t === "P" && /^(Jr|Sr|II|III)$/.test(s.text)) continue; lit(/^\d/.test(s.text) ? "#" : s.text.toLowerCase()); }
    else if (last && last.t === "P" && !/[^\s.'’\-]/.test(s.text)) parts.push({ t: "L", text: " " });   // 이름 사이의 빈칸과 점
    else lit(s.text.replace(/\s+/g, " "));
  }
  const merged = [];
  for (const p of parts) {   // 이름 뒤 빈칸 다음에 또 이름이 오면 한 사람이다
    const a = merged[merged.length - 1], b = merged[merged.length - 2];
    if (p.t === "P" && a && a.t === "L" && a.text === " " && b && b.t === "P") { merged.pop(); continue; }
    merged.push(p);
  }
  return { key: merged.map(p => (p.t === "P" ? "<P>" : p.t === "S" ? "<S>" : p.text)).join("").replace(/\s+/g, " ").trim(), parts: merged };
}
export function patterns(l) {
  const g = state.g;
  if (g.pt[l]) return g.pt[l];
  const m = new Map();
  for (const p of g.plays) {
    if (!p[l]) continue;
    for (const sen of sentences(tagged(p[l], l))) {
      const sk = skeleton(sen);
      if (!sk.parts.some(x => x.t === "S")) continue;
      const e = m.get(sk.key) || { n: 0, parts: sk.parts, fill: sk.parts.map(() => new Map()), ex: sen.map(s => s.text).join("").trim() };
      e.n++;
      sk.parts.forEach((pt, i) => { if (pt.t === "S" && e.fill[i]) { const f = e.fill[i].get(pt.key) || { n: 0, text: pt.text }; f.n++; e.fill[i].set(pt.key, f); } });
      m.set(sk.key, e);
    }
  }
  g.pn[l] = m;
  return (g.pt[l] = [...m.values()].filter(e => e.n >= 4).sort((a, b) => b.n - a.n).slice(0, 5));   // 네 번 넘게 나온 틀만, 다섯 개까지
}
