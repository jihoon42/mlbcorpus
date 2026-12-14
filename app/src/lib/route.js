import { useSyncExternalStore } from "react";
import { P } from "./params.js";

/* 화면 전환은 주소의 hash로 한다. 라우터는 넣지 않았다. "#/"가 첫 화면, "#/read"가 읽기다.
   예전 화면처럼 ?tab=read로도 그 화면을 바로 열 수 있다 */
if (!window.location.hash && P.get("tab")) history.replaceState(null, "", window.location.pathname + window.location.search + "#/" + P.get("tab"));
const read = () => window.location.hash.replace(/^#\/?/, "") || "home";
const subscribe = f => { window.addEventListener("hashchange", f); return () => window.removeEventListener("hashchange", f); };
export const useRoute = () => useSyncExternalStore(subscribe, read);
export const href = name => (name === "home" ? "#/" : "#/" + name);
