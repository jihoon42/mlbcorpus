import { useSyncExternalStore } from "react";

/* 화면 전환은 주소의 hash로 한다. 라우터는 넣지 않았다. "#/"가 첫 화면, "#/read"가 읽기다 */
const read = () => window.location.hash.replace(/^#\/?/, "") || "home";
const subscribe = f => { window.addEventListener("hashchange", f); return () => window.removeEventListener("hashchange", f); };
export const useRoute = () => useSyncExternalStore(subscribe, read);
export const href = name => (name === "home" ? "#/" : "#/" + name);
