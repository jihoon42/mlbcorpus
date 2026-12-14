import { memo, useEffect, useRef } from "react";
import LEX from "../lib/lexicon.js";
import { LANG, other } from "../lib/consts.js";
import { state } from "../lib/state.js";
import { fullKo, hint } from "../lib/tag.js";
import { ensureDate, loadDate, loadGame, capText } from "../lib/game.js";
import { ansText } from "../lib/progress.js";
import { useVersion, useSnap } from "../lib/hooks.js";
import { doneHalf, review, showAnswer, setLang, setBoth, setDate } from "../lib/actions.js";
import { OLD_SCREEN } from "../lib/screens.js";
import Sent from "../components/Sent.jsx";
import GameHead from "../components/GameHead.jsx";
import CardPanel from "../components/Card.jsx";
import Tabs from "../components/Tabs.jsx";
import { useWordKeys } from "../components/keys.js";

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
function Skeleton({ note }) {
  return (
    <div className="skel" role="status">
      <div className="sk head" />
      <Tabs route="read" />
      {[86, 64, 92, 58, 78, 70].map((w, i) => <div className="sk row" key={i} style={{ width: w + "%" }} />)}
      {note && <p className="note">{note}</p>}
    </div>
  );
}

/* 타석 하나: 기록 문장, 결과 보기, 하이라이트 캡션 */
function Play({ p, lang: l, both, hk }) {
  const o = other(l), cap = capText(p, l), ocap = capText(p, o);
  const checked = useSnap(() => state.checked.has(p.abi));
  return (
    <article className={"pa" + (p.runs ? " sc" : "")}>
      <span className="no" title={p.runs ? "점수가 난 타석" : undefined}>{p.no}</span>
      <div className="tx">
        {p[l] ? <Sent text={p[l]} lang={l} sKey={l + "r" + p.abi} hk={hk} /> : <p className="empty">이 타석의 {LANG[l]} 기록 문장을 받지 못했습니다.</p>}
        {both && p[o] && <Sent text={p[o]} lang={o} sKey={o + "r" + p.abi} hk={hk} cls="oth" />}
      </div>
      {checked ? <span className="ansv">{ansText(p)}</span> : <button type="button" className="ans" data-ans={p.abi} onClick={() => showAnswer(p.abi)}>결과 보기</button>}
      {cap && (
        <div className="capb">
          <span className="capt">하이라이트 캡션. 같은 장면을 이렇게도 적습니다.</span>
          <Sent text={cap} lang={l} sKey={l + "c" + p.abi} hk={hk} />
          {both && ocap && <Sent text={ocap} lang={o} sKey={o + "c" + p.abi} hk={hk} cls="oth" />}
        </div>
      )}
    </article>
  );
}

/* 한 회의 끝: 다 읽었다고 누르면 누르지 않은 말은 아는 말이 되고, 눌러 본 말을 다시 떠올리는 복습이 열린다 */
function HalfEnd({ hk, lang: l }) {
  useVersion();
  const U = LEX[l].units;
  if (!state.read.has(hk)) return (
    <div className="hend" id={"e-" + hk}>
      <button type="button" className="btn ghost sm" data-done={hk} onClick={() => doneHalf(hk)}>이 회 다 읽었어요</button>
      <span className="empty">누르지 않고 읽은 말은 아는 말로 셉니다.</span>
    </div>
  );
  const ids = [...(state.looked[hk] || [])].filter(id => id.startsWith(l + ":"));
  return (
    <div className="hend" id={"e-" + hk}>
      <span className="done">읽음</span>
      {ids.length ? (
        <div className="rev">
          <h4>이 회에 눌러 본 말 {ids.length}개를 다시 떠올려 봅니다</h4>
          {ids.map(id => {
            const u = U[id.slice(3)], st = state.rv[id], ko = u.ko ? fullKo(u.ko) : hint(u);
            return (
              <div className="rv" key={id}>
                <span className="rw" lang={l}>{u.fm[0] || u.u}</span>
                {!st ? <><span className="rk">뜻을 떠올려 보세요.</span><button type="button" className="btn ghost sm" onClick={() => review(id, "open")}>뜻 보기</button></>
                  : st === "open" ? <><span className="rk">{ko}</span><button type="button" className="btn sm" onClick={() => review(id, "known")}>떠올렸어요</button><button type="button" className="btn ghost sm" onClick={() => review(id, "still")}>아직이에요</button></>
                  : <><span className="rk">{ko}</span><span className={st === "known" ? "done" : "kept"}>{st === "known" ? "아는 말로 옮겼습니다" : "공부할 말에 남겼습니다"}</span></>}
              </div>
            );
          })}
        </div>
      ) : <span className="empty">눌러 본 말 없이 읽었습니다.</span>}
    </div>
  );
}

/* 1회부터 전 타석. 상태가 바뀌어도 이 덩어리는 다시 그리지 않고, 표현과 뜻풀이 줄이 제 것만 다시 그린다 */
const Reading = memo(function Reading({ g, lang: l, both }) {
  return (
    <div className="col">
      <p className="lead">1회초부터 끝까지 모든 타석의 기록 문장입니다. 뜻은 가려 두었습니다. 모르는 말만 누르면 문장 아래에 뜻이 나오고 공부할 말로 적힙니다. 한 회를 다 읽었다고 누르면 누르지 않은 말은 아는 말로 셉니다.{l === "es" ? " 관사나 전치사 같은 기초 낱말도 누르면 풀이가 나옵니다." : ""}</p>
      <p className="legend"><span><b className="new">점선</b>아직 안 본 말</span><span><b className="study">굵은 밑줄</b>공부할 말</span><span><b>밑줄 없음</b>아는 말</span><span><i className="dot" />점수가 난 타석</span></p>
      <p className="keys">키보드로도 고를 수 있습니다. 좌우 화살표는 앞뒤의 말, 위아래 화살표는 앞뒤의 문장, Enter는 뜻 보기, Tab은 카드 안으로, Esc는 카드 닫기입니다.</p>
      {g.halves.map(h => (
        <section className="half" id={"h-" + h.key} data-h={h.key} key={h.key}>
          <h3><span className="hn">{h.inning}회{h.top ? "초" : "말"}</span><span className="ht">{(h.top ? g.away : g.home).name} 공격</span><span className="hr">{h.plays.reduce((s, p) => s + p.runs, 0) || "무"}득점</span></h3>
          {h.plays.map(p => <Play key={p.abi} p={p} lang={l} both={both} hk={h.key} />)}
          <HalfEnd hk={h.key} lang={l} />
        </section>
      ))}
      <div className="next"><p>마지막 타석까지 왔습니다. 이 경기의 문장으로 만든 문제는 옮기는 중입니다. {OLD_SCREEN}</p></div>
    </div>
  );
});

/* 읽기 화면. 처음 들어올 때 그날의 경기 목록과 경기 하나를 받는다 */
export default function Read() {
  useVersion();
  useEffect(() => { ensureDate(); }, []);
  useWordKeys();
  const g = state.g, m = state.msg;
  let body = null;
  if (state.pk && !g) body = <Skeleton note="이 경기의 기록과 캡션을 받아 오는 중…" />;
  else if (!state.pk) body = state.sched.status === "loading" || state.sched.status === "idle" ? <Skeleton /> : <Tabs route="read" />;
  else if (!g.plays.length) body = <><Tabs route="read" /><p className="note">이 경기에는 아직 타석 기록이 없습니다.</p></>;
  else body = (
    <>
      <GameHead />
      <div className="layout">
        <div>
          <Tabs route="read" />
          <Reading key={g.pk + state.lang} g={g} lang={state.lang} both={state.both} />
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
