import { useSyncExternalStore } from "react";

/* 움직임을 줄이라는 설정(prefers-reduced-motion)을 따른다.
   켜져 있으면 motion으로 만든 움직임은 기다림도 길이도 없이 바로 끝나고, CSS의 움직임은 styles/base.css의 맨 끝에서 끈다 */
const mq = typeof matchMedia === "function" ? matchMedia("(prefers-reduced-motion: reduce)") : null;
export const reduced = () => !!(mq && mq.matches);
const subscribe = f => { if (!mq) return () => {}; mq.addEventListener("change", f); return () => mq.removeEventListener("change", f); };
/* 설정이 바뀌면 다시 그린다 */
export const useReduced = () => useSyncExternalStore(subscribe, reduced);
const NOW = { duration: 0, delay: 0, staggerChildren: 0, delayChildren: 0 };
/* transition을 이것으로 감싼다. 움직임을 꺼야 하면 바로 끝나는 transition으로 바꿔 준다 */
export const tr = t => (reduced() ? NOW : t);
