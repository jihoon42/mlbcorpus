import { useRef } from "react";
import { motion } from "motion/react";
import { narrow } from "../lib/consts.js";
import { state } from "../lib/state.js";
import { cardData, idleData } from "../lib/card.js";
import { useVersion } from "../lib/hooks.js";
import { select, closeCard, mark } from "../lib/actions.js";
import { focusWord, focusCard } from "./keys.js";
import { tr } from "../lib/motion.js";

const ease = [0.2, 0.7, 0.2, 1];
const ST = { known: "아는 말", study: "공부할 말", new: "아직 안 본 말" };
/* 한 번에 움직이는 것이 셋을 넘지 않게 박자를 나눴다.
   첫 박자(0.3초까지)는 누른 말의 밑줄, 문장 아래의 뜻풀이 줄, 들어오는 카드다.
   둘째 박자(0.3초부터)는 카드의 장면 막대, 경기 머리의 막대, 숫자다(GameHead.jsx, base.css의 pop).
   셋째 박자(0.7초부터)는 말의 자리의 말이고 세로부터 하나씩, 한 번에 셋까지 나타난다 */
const BAR = { duration: 0.36, delay: 0.3, ease };
const chipAt = order => ({ initial: { opacity: 0, y: 6 }, animate: { opacity: 1, y: 0 }, transition: tr({ duration: 0.2, delay: 0.7 + order * 0.07 }) });

/* 키보드로 누른 단추인지. Enter나 스페이스로 누르면 click의 detail이 0이다 */
const byKey = e => e.detail === 0;
/* 다른 말의 카드로 넘어간다. 키보드로 넘어갔으면 초점도 새 카드로 따라간다 */
const jump = id => e => { const kb = byKey(e); select(id, true); if (kb) focusCard(); };

/* 상태 딱지. 카드가 열려 있는 동안 상태가 바뀌면 잠깐 커졌다 돌아온다. 카드가 열릴 때는 움직이지 않는다 */
function Status({ st }) {
  const first = useRef(st), moved = useRef(false);
  if (st !== first.current) moved.current = true;
  return <span key={st} className={"pill " + st + (moved.current ? " chg" : "")}>{ST[st]}</span>;
}

/* 다른 말로 넘어가는 단추. 누르면 그 말의 카드로 넘어간다 */
function Chip({ c, kind, order }) {
  const anim = order === undefined ? {} : chipAt(order);
  return (
    <motion.button type="button" className={"chip" + (kind ? " " + kind : "")} lang={c.lang} data-chip={c.id} onClick={jump(c.id)} {...anim}>
      {c.text}{c.extra && <small>{c.extra}</small>}
    </motion.button>
  );
}

/* 말의 자리: 고른 말을 가운데 두고 세로에 같은 장면에서 바꿔 쓸 말을, 가로에 한 문장에서 같이 쓰는 말을 놓는다 */
function Place({ d }) {
  const { alt, co, l } = d;
  if (!alt.length && !co.length) return null;
  const v = (c, i) => <Chip key={c.id} c={c} kind="v" order={i} />;
  const h = (c, i) => <Chip key={c.id} c={c} kind="h" order={alt.length + i} />;
  const cw = <b className="cw" lang={l}>{d.center}</b>;
  return alt.length ? (
    <>
      <h3>말의 자리</h3>
      <div className="cross">
        <div className="up rowc">{alt.slice(0, 3).map(v)}</div>
        <div className="lf col">{co.slice(0, 3).map(h)}</div>
        {cw}
        <div className="rt col">{co.slice(3, 6).map((c, i) => h(c, i + 3))}</div>
        <div className="dn rowc">{alt.slice(3, 6).map((c, i) => v(c, i + 3))}</div>
      </div>
      <p className="axl"><span><b className="v">세로</b> 같은 장면에 바꿔 쓸 말</span><span><b className="h">가로</b> 한 문장에 같이 쓰는 말</span></p>
    </>
  ) : (
    <>
      <h3>말의 자리</h3>
      <div className="cross flat">
        <div className="lf col">{co.slice(0, 3).map(h)}</div>
        {cw}
        <div className="rt col">{co.slice(3, 6).map((c, i) => h(c, i + 3))}</div>
      </div>
      <p className="axl"><span><b className="h">가로</b> 한 문장에 같이 쓰는 말</span></p>
    </>
  );
}

/* 사전 카드. 내용은 예전 카드와 같고(lib/card.js), 옆에서 미끄러져 들어온다. 좁은 화면에서는 아래에서 올라온다 */
function Entry({ d }) {
  const from = narrow() ? { y: 48, opacity: 0 } : { x: 40, opacity: 0 };
  return (
    <motion.div className="card-in" initial={from} animate={{ x: 0, y: 0, opacity: 1 }} transition={tr({ duration: 0.28, ease })}>
      <button type="button" className="close" onClick={e => { const kb = byKey(e); closeCard(); if (kb) focusWord(); }}>닫기</button>
      <h2 lang={d.l}>{d.name}</h2>
      <div className="tagline">
        <span className="pill l">{d.lang}</span><span className="pill">{d.cls}</span>{d.group && <span>{d.group}</span>}
        <Status st={d.st} />
      </div>
      <p className="ko">{d.ko || <span className="empty">{d.hint}</span>}</p>
      {d.base && <p className="base">{d.base}</p>}
      <p className="freq">{d.freq}</p>
      {d.evs.length > 0 && (
        <>
          <h3>쓰이는 장면</h3>
          {d.evs.map(e => (
            <div className="barx" key={e.name}>
              <span>{e.name}</span>
              <span className="track"><motion.i initial={{ width: 0 }} animate={{ width: e.pct + "%" }} transition={tr(BAR)} /></span>
              <b>{e.pct}%</b>
            </div>
          ))}
        </>
      )}
      <Place d={d} />
      {d.xs.length > 0 && <><h3>{d.o === "es" ? "스페인어로는" : "영어로는"}</h3><div className="chips">{d.xs.map(c => <Chip key={c.id} c={c} />)}</div></>}
      {/* 타구 숫자는 예전 카드에서 말의 자리 위에 있었다. 낮은 화면에서도 막대와 말의 자리가 한눈에 들어오게 아래로 내렸다 */}
      {d.nu.length > 0 && <><h3>실제 타구로 본 뉘앙스</h3>{d.nu.map(t => <p className="nu" key={t}>{t}</p>)}</>}
      <div className="row2 marks">
        <button type="button" className={"btn sm" + (d.st === "known" ? "" : " ghost")} data-mark="known" onClick={() => mark(d.id, "known")}>아는 말로</button>
        <button type="button" className={"btn sm" + (d.st === "study" ? "" : " ghost")} data-mark="study" onClick={() => mark(d.id, "study")}>공부할 말로</button>
      </div>
    </motion.div>
  );
}

/* 고른 말이 없을 때는 공부할 말 목록 */
function Idle() {
  const d = idleData();
  return (
    <motion.div className="card-in" initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={tr({ duration: 0.2 })}>
      <h3 className="nb">공부할 말 {d.n}개</h3>
      {d.n ? (
        <>
          <div className="chips">{d.chips.map(c => <button type="button" className="chip" lang={d.l} key={c.id} data-chip={c.id} onClick={jump(c.id)}>{c.text}</button>)}</div>
          {d.more && <p className="empty">최근 60개만 보입니다.</p>}
        </>
      ) : <p className="empty">문장에서 모르는 말을 누르면 여기에 모입니다. 다음 경기의 예습과 문제에 먼저 나옵니다.</p>}
      <p className="empty">아는 말은 {d.known}개입니다. 공부 기록은 이 브라우저에만 남습니다.</p>
    </motion.div>
  );
}

export default function CardPanel() {
  useVersion();
  const d = state.sel ? cardData(state.sel) : null;
  return (
    <aside className={"card" + (d ? "" : " idle") + (state.sheet ? " show" : "")} id="card" aria-live="polite">
      {d ? <Entry key={d.id} d={d} /> : <Idle />}
    </aside>
  );
}
