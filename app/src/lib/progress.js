import LEX from "./lexicon.js";
import { STEPS } from "./consts.js";
import { state, store, statusOf } from "./state.js";
import { evName } from "./tag.js";
import { gameUnits } from "./game.js";

/* 아는 말이 사전 전체의 쓰임 가운데 차지하는 몫 = 처음 보는 경기에서 만날 표현을 얼마나 아는가.
   다음 목표까지 몇 개가 남았는지는 '자주 쓰는 말부터' 센다. 빈도순이 가장 빨리 오른다는 것이 분석 결과였다 */
export const COV = {};
export function cover(l) {
  const U = LEX[l].units, K = store.known[l];
  if (!COV[l]) { const keys = Object.keys(U).sort((a, b) => U[b].f - U[a].f); let F = 0, O = 0; for (const k of keys) { F += U[k].f; O += U[k].fo || 0; } COV[l] = { keys, F, O }; }
  const { keys, F, O } = COV[l];
  let f = 0, o = 0;
  for (const k of K) { const u = U[k]; if (u) { f += u.f; o += u.fo || 0; } }
  const cur = F ? f / F : 0, target = STEPS.find(s => s > cur + 1e-9);
  let need = 0, acc = f;
  if (target) for (const k of keys) { if (acc / F >= target) break; if (!K.has(k)) { acc += U[k].f; need++; } }
  return { cap: Math.floor(100 * cur), off: O ? Math.floor(100 * o / O) : null, target: target ? Math.round(target * 100) : null, need };
}
export function counts(l) {
  const gu = gameUnits(l); let k = 0, s = 0;
  for (const key of gu.keys()) { const st = statusOf(l, key); if (st === "known") k++; else if (st === "study") s++; }
  return { n: gu.size, k, s };
}
export const ansText = p => `${evName(p.type, p.event)}${p.runs ? `, ${p.runs}점` : ""} (${state.g.away.abbr} ${p.away} : ${p.home} ${state.g.home.abbr})`;
export function gained() { const l = state.lang; return Math.max(0, store.known[l].size - state.base[l]); }
