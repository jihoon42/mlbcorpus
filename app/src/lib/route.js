import { useSyncExternalStore } from "react";
import { P } from "./params.js";
import { ported } from "./screens.js";

/* 화면 전환은 주소의 hash로 한다. 라우터는 넣지 않았다. "#/"가 첫 화면, "#/read"가 읽기다.
   예전 화면처럼 ?tab=read로도 그 화면을 바로 열 수 있다 */
if (!window.location.hash && P.get("tab")) history.replaceState(null, "", window.location.pathname + window.location.search + "#/" + P.get("tab"));
const read = () => window.location.hash.replace(/^#\/?/, "") || "home";
const subscribe = f => { window.addEventListener("hashchange", f); return () => window.removeEventListener("hashchange", f); };
export const useRoute = () => useSyncExternalStore(subscribe, read);
export const href = name => (name === "home" ? "#/" : "#/" + name);

/* 탭 줄의 제자리. 탭 줄은 굴리면 위에 붙어 다니므로(sticky) 붙기 전의 자리를 잰다. 예전 화면의 goTab처럼 4px 위에서 멈춘다 */
function tabsTop() {
  const t = document.getElementById("tabs");
  if (!t) return 0;
  const was = t.style.position;
  t.style.position = "static";
  const y = t.getBoundingClientRect().top + window.scrollY;
  t.style.position = was;
  return Math.max(0, y - 4);
}
/* 화면을 옮긴 뒤 어디를 보일지 적어 둔다. "top"은 탭 줄이 맨 위에 오게 하라는 것이고(단추로 옮길 때. 예전 화면의 goTab(tab, true)),
   { half }는 읽기 화면의 그 회를 보이라는 것이다(다른 화면에서 점수판의 칸을 눌렀을 때) */
let after = null;
export function go(name, where) {
  after = where || null;
  if (read() !== name) window.location.hash = href(name);
  else requestAnimationFrame(() => settle(name, name));   // 같은 화면을 새로 그릴 때는 그린 뒤에 굴린다
}
/* 화면이 바뀐 뒤에 App.jsx가 부른다. 첫 화면이나 안내 화면을 오갈 때는 맨 위에서 시작한다.
   옮긴 화면끼리 탭으로 오갈 때는 탭 줄이 이미 위에 붙어 있을 때만 그 화면의 처음으로 올린다. 굴리지 않았으면 보던 자리에 둔다 */
export function settle(from, to) {
  const a = after;
  after = null;
  if (a && a.half) { const s = document.getElementById("h-" + a.half); if (s) { s.scrollIntoView({ block: "start" }); return; } }
  const byTabs = from === to ? a === "top" : ported(from) && ported(to);
  if (!byTabs) { window.scrollTo(0, 0); return; }
  const y = tabsTop();
  if (a === "top" || window.scrollY > y) window.scrollTo(0, y);
}
