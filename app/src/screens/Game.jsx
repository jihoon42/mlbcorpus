import { useEffect, useRef } from "react";
import { state } from "../lib/state.js";
import { ensureDate, loadDate, loadGame } from "../lib/game.js";
import { useVersion } from "../lib/hooks.js";
import { setLang, setBoth, setDate } from "../lib/actions.js";
import GameHead from "../components/GameHead.jsx";
import CardPanel from "../components/Card.jsx";
import Tabs from "../components/Tabs.jsx";
import { useWordKeys } from "../components/keys.js";
import { Reading } from "./Read.jsx";
import Recap from "./Recap.jsx";
import Prep from "./Prep.jsx";
import Quiz from "./Quiz.jsx";
import Rel from "./Rel.jsx";

/* 날짜와 경기 고르기, 언어 고르기. 예전 화면의 방식을 그대로 옮겼다 */
function Pick() {
  const s = state.sched, ref = useRef(null);
  useEffect(() => {   // 예전 화면처럼 날짜를 다 고른 뒤(change)에만 목록을 다시 받는다
    const el = ref.current, on = e => setDate(e.target.value);
    el.addEventListener("change", on);
    return () => el.removeEventListener("change", on);
  }, []);
  return (
    <div className="pick">
      <label htmlFor="date">경기 날짜</label>
      <input type="date" id="date" ref={ref} defaultValue={state.date} />
      <div className="games" id="games" aria-live="polite">
        {s.status === "loading" && <span className="note">경기 목록을 불러오는 중…</span>}
        {s.status === "empty" && <span className="note">이 날은 경기가 없습니다. 시즌 중인 날짜를 골라 보세요 (예: 2026-10-28 월드시리즈 5차전).</span>}
        {s.games.map(g => <button type="button" className="game" key={g.pk} data-pk={g.pk} aria-pressed={g.pk === state.pk} onClick={() => loadGame(g.pk)}>{g.label}<small>{g.note}</small></button>)}
      </div>
      <div className="langs">
        <div className="seg" role="group" aria-label="공부할 언어">
          <button type="button" aria-pressed={state.lang === "en"} onClick={() => setLang("en")}>영어</button>
          <button type="button" aria-pressed={state.lang === "es"} onClick={() => setLang("es")}>스페인어</button>
        </div>
        <label className="sw"><input type="checkbox" id="both" checked={state.both} onChange={e => setBoth(e.target.checked)} /> 두 언어 같이 보기</label>
      </div>
    </div>
  );
}

/* 불러오는 동안 보이는 뼈대 모양 */
function Skeleton({ route, note }) {
  return (
    <div className="skel" role="status">
      <div className="sk head" />
      <Tabs route={route} />
      {[86, 64, 92, 58, 78, 70].map((w, i) => <div className="sk row" key={i} style={{ width: w + "%" }} />)}
      {note && <p className="note">{note}</p>}
    </div>
  );
}

/* 경기를 여는 화면들의 틀: 날짜와 경기 고르기, 경기 머리, 탭, 화면 하나, 사전 카드.
   처음 들어올 때 그날의 경기 목록과 경기 하나를 받는다. 탭을 오가도 틀은 그대로 있고 가운데 화면만 바뀐다.
   맞대결은 예전 화면처럼 경기와 상관없이 열린다 */
export default function Game({ route }) {
  useVersion();
  useEffect(() => { ensureDate(); }, []);
  useWordKeys();
  const g = state.g, m = state.msg, l = state.lang;
  const rel = route === "rel";   // 맞대결은 경기를 받기 전에도 열리고 경기 머리는 감춘다. 탭과 카드는 다른 화면과 같은 자리에 두어 오갈 때 새로 그리지 않게 한다
  let body = null;
  if (!rel && state.pk && !g) body = <Skeleton route={route} note="이 경기의 기록과 캡션을 받아 오는 중…" />;
  else if (!rel && !state.pk) body = state.sched.status === "loading" || state.sched.status === "idle" ? <Skeleton route={route} /> : <Tabs route={route} />;
  else if (!rel && !g.plays.length) body = <><Tabs route={route} /><p className="note">이 경기에는 아직 타석 기록이 없습니다.</p></>;
  else body = (
    <>
      {rel ? null : <GameHead />}
      <div className="layout">
        <div>
          <Tabs route={route} />
          {rel ? <Rel lang={l} both={state.both} />
            : route === "recap" ? <Recap key={g.pk + l} g={g} lang={l} both={state.both} />
            : route === "prep" ? <Prep key={g.pk + l} lang={l} />
            : route === "quiz" ? <Quiz key={g.pk + l} lang={l} />
            : <Reading key={g.pk + l} g={g} lang={l} both={state.both} />}
        </div>
        <CardPanel />
      </div>
    </>
  );
  return (
    <main className="read">
      <Pick />
      {m && (
        <div className="err" role="alert" id="msg">
          <p>{m.what} ({m.detail}). 인터넷 연결을 확인해 주세요.</p>
          <button type="button" className="btn ghost sm" onClick={loadDate}>다시 불러오기</button>
        </div>
      )}
      {body}
    </main>
  );
}
