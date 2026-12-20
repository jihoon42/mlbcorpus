import { useSyncExternalStore } from "react";
import { P } from "./params.js";
import { store } from "./state.js";

/* 화면 전환은 주소의 hash로 한다. 예전 주소(?tab=read, #/recap, #/rel 등)도 모두 호환한다. */
const LEGACY_TAB = P.get("tab");
if (!window.location.hash && LEGACY_TAB) {
  history.replaceState(null, "", window.location.pathname + window.location.search + "#/" + LEGACY_TAB);
}

const VALID = new Set(["home", "welcome", "learn", "games", "read", "prep", "quiz", "recap", "words", "rel", "guide"]);

export function readRoute() {
  const raw = window.location.hash.replace(/^#\/?/, "").split("?")[0] || "home";
  if (!VALID.has(raw)) return "learn";
  if (raw === "home") return store.onboarded ? "learn" : "welcome";
  return raw;
}

const subscribe = f => {
  window.addEventListener("hashchange", f);
  return () => window.removeEventListener("hashchange", f);
};

export const useRoute = () => useSyncExternalStore(subscribe, readRoute);
export const href = name => (name === "home" ? "#/" : "#/" + name);

export function go(name) {
  const target = href(name);
  if (window.location.hash !== target) {
    window.location.hash = target;
  }
  window.scrollTo({ top: 0, behavior: "auto" });
}

/* 사이드바/하단탭에서 어느 메뉴를 활성화할지 매핑 */
export function navKey(route) {
  if (route === "games" || route === "read" || route === "prep" || route === "quiz" || route === "recap") return "games";
  if (route === "words" || route === "rel" || route === "guide") return route;
  return "learn";
}
