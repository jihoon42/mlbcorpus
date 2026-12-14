import { statusOf } from "./state.js";
import { tagged } from "./tag.js";

/* 기사(리캡) r의 제목과 문단에 나오는 표현의 수, 그 가운데 아는 말의 수. 예전 화면의 renderRecap에서 세는 부분을 옮겼다 */
export function recapCount(r, l) {
  const keys = new Set();
  [r.headline, ...r.ps].forEach(t => tagged(t, l).forEach(s => { if (s.key) keys.add(s.key); }));
  return { n: keys.size, k: [...keys].filter(x => statusOf(l, x) === "known").length };
}
