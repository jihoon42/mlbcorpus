import { useEffect } from "react";
import { state } from "../lib/state.js";
import { closeCard } from "../lib/actions.js";

/* 키보드로 낱말 고르기. 표현에 초점이 있을 때 좌우 화살표는 앞뒤의 말로, 위아래 화살표는 앞뒤 문장의 첫 말로 옮긴다.
   고르는 것은 Enter나 스페이스다(Sent.jsx). 카드가 열려 있으면 고른 말에서 Tab으로 카드에 들어갔다가 돌아오고, Esc로 닫는다.
   옮기는 것만으로는 공부 기록이 바뀌지 않는다 */
const UNIT = ".u,.b", COL = ".read .col ";
const isUnit = el => !!(el && el.matches && el.matches(UNIT));
const units = () => [...document.querySelectorAll(COL + ".u," + COL + ".b")];
const inView = el => { const r = el.getBoundingClientRect(); return r.top >= 60 && r.bottom <= window.innerHeight; };
let last = null;   // 마지막으로 초점이 있던 말. 카드에서 돌아올 자리다

function go(el) {
  if (!el) return;
  el.focus({ preventScroll: true }); el.scrollIntoView({ block: "nearest", inline: "nearest" });   // 위에 붙은 탭 줄에 가리지 않게 한다 (scroll-margin)
  last = el;
}
/* 카드에서 읽던 자리로 돌아간다 */
export function focusWord() { go(last && last.isConnected ? last : document.querySelector(COL + ".u.sel")); }
/* 카드 안의 다른 말을 키보드로 골랐을 때, 새로 열린 카드로 초점을 옮긴다 */
export function focusCard() { requestAnimationFrame(() => { const b = document.querySelector("#card .close"); if (b) b.focus(); }); }
/* 열려 있는 카드의 단추들. 카드가 없거나 보이지 않으면 빈 목록 */
function cardButtons() {
  const c = document.getElementById("card");
  return c && !c.classList.contains("idle") && getComputedStyle(c).display !== "none" ? [...c.querySelectorAll("button")] : [];
}

export function useWordKeys() {
  useEffect(() => {
    const onKey = e => {
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      const el = document.activeElement, k = e.key;
      if (k === "Escape") { if (state.sel) { closeCard(); focusWord(); } return; }
      if (k === "Tab") {
        const bs = cardButtons();
        if (!bs.length) return;
        if (!e.shiftKey && isUnit(el) && el.classList.contains("sel")) { e.preventDefault(); last = el; bs[0].focus(); }
        else if (e.shiftKey ? el === bs[0] : el === bs[bs.length - 1]) { e.preventDefault(); focusWord(); }
        return;
      }
      if (k !== "ArrowRight" && k !== "ArrowLeft" && k !== "ArrowDown" && k !== "ArrowUp") return;
      if (!isUnit(el)) {
        /* 초점이 아무 데도 없을 때 좌우 화살표를 누르면 화면에 보이는 첫 말에서 시작한다. 위아래 화살표는 화면을 굴리는 데 그대로 둔다 */
        if ((k !== "ArrowRight" && k !== "ArrowLeft") || (el && el !== document.body)) return;
        const list = units();
        if (!list.length) return;
        e.preventDefault();
        go(last && last.isConnected && inView(last) ? last : list.find(inView) || list[0]);
        return;
      }
      e.preventDefault();
      if (k === "ArrowRight" || k === "ArrowLeft") { const list = units(); go(list[list.indexOf(el) + (k === "ArrowRight" ? 1 : -1)]); return; }
      const sents = [...document.querySelectorAll(COL + "[data-s]")].filter(s => s.querySelector(UNIT));
      const t = sents[sents.indexOf(el.closest("[data-s]")) + (k === "ArrowDown" ? 1 : -1)];
      go(t && t.querySelector(UNIT));
    };
    const onFocus = e => { if (isUnit(e.target)) last = e.target; };
    document.addEventListener("keydown", onKey);
    document.addEventListener("focusin", onFocus);
    return () => { document.removeEventListener("keydown", onKey); document.removeEventListener("focusin", onFocus); last = null; };
  }, []);
}
