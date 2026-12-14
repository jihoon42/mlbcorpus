import { useEffect, useRef } from "react";
import { motion } from "motion/react";
import { prepAct, prepView } from "../lib/prep.js";
import { go } from "../lib/route.js";
import { tr } from "../lib/motion.js";
import Patterns from "../components/Patterns.jsx";
import "../styles/prep.css";

/* 카드가 옆에서 들어온다. 다 넘긴 뒤의 안내도 마지막 카드의 자리에 같은 모양으로 들어온다 */
const slide = () => ({ initial: { opacity: 0, x: 28 }, animate: { opacity: 1, x: 0 }, transition: tr({ duration: 0.26, ease: [0.2, 0.7, 0.2, 1] }) });

/* 위의 점들: 답한 카드는 결과의 색으로(알았다 k, 몰랐다 s), 지금 카드는 진하게 */
function Dots({ pr }) {
  return <div className="dots" aria-hidden="true">{pr.list.map((x, i) => <i key={i} className={pr.res[i] || (i === pr.i ? "cur" : "")} />)}</div>;
}

/* 카드 묶음. 칠한 말의 뜻을 먼저 떠올리고, 뜻을 본 다음 알고 있었는지 답한다. 답하면 다음 카드가 옆에서 들어온다.
   경기 머리의 막대와 숫자는 그 뒤에 따라 움직인다 (둘째 박자, components/Card.jsx의 설명).
   카드와 마친 안내는 같은 상자를 쓴다. 키보드로 단추를 눌렀으면 초점을 그 상자에 둔다.
   단추가 바뀌면서 초점이 사라져 처음부터 다시 Tab을 눌러야 하는 일이 없게 한다 */
function Deck({ v }) {
  const box = useRef(null);
  const act = what => e => { const kb = e.detail === 0; prepAct(what); if (kb && box.current) box.current.focus({ preventScroll: true }); };
  const read = <button type="button" className="btn" onClick={() => go("read", "top")}>읽기 시작</button>;
  if (v.kind === "none") return <div className="sum"><p>이 경기의 표현 가운데 예습할 낯선 말이 없습니다. 바로 읽어도 됩니다.</p>{read}</div>;
  return (
    <div className={v.kind === "card" ? "flash" : "sum"} ref={box} tabIndex={-1}>
      <Dots pr={v.pr} />
      {v.kind === "card" ? (
        <motion.div className="fc" key={v.i} {...slide()}>
          <p className="cnt">{v.cnt}</p>
          {v.segs ? <p className="sent" lang={v.l}>{v.segs.map((s, i) => (s.key === v.key ? <mark className="tgt" key={i}>{s.text}</mark> : s.text))}</p>
            : <p className="sent lone" lang={v.l}><mark className="tgt">{v.lone}</mark></p>}
          {v.shown ? (
            <motion.div key="ans" initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={tr({ duration: 0.2 })}>
              <p className="a">{v.ko}</p>
              {v.more && <p className="more">{v.more}</p>}
              {v.base && <p className="base">{v.base}</p>}
              <div className="row2"><button type="button" className="btn" data-prep="k" onClick={act("k")}>알고 있었어요</button><button type="button" className="btn ghost" data-prep="s" onClick={act("s")}>몰랐어요</button></div>
            </motion.div>
          ) : (
            <div key="ask">
              <p className="ask">칠한 말의 뜻을 먼저 떠올려 보세요.</p>
              <div className="row2"><button type="button" className="btn" data-prep="show" onClick={act("show")}>뜻 보기</button><button type="button" className="btn ghost" data-prep="k" onClick={act("k")}>이미 알아요</button></div>
            </div>
          )}
        </motion.div>
      ) : (
        <motion.div className="fc" key="done" {...slide()}>
          <p>예습 {v.n}개를 마쳤습니다. 알고 있던 말이 {v.k}개, 공부할 말이 {v.n - v.k}개입니다. 공부할 말은 읽는 동안 굵은 밑줄로 표시되고 문제에 먼저 나옵니다.</p>
          <div className="row2">{read}<button type="button" className="btn ghost" data-prep="again" onClick={act("again")}>낯선 말 더 예습하기</button></div>
        </motion.div>
      )}
      {v.kind === "card" && <p className="keys">키보드로도 넘길 수 있습니다. 스페이스는 뜻 보기, 1은 아는 말, 2는 모르는 말입니다.</p>}
    </div>
  );
}

/* 예습 화면. 읽기 전에 낯선 말을 열 개까지 카드로 넘기고, 아래에 이 경기의 문형을 보인다.
   무엇을 낼지와 답했을 때의 기록은 lib/prep.js가 한다. 상태가 바뀌면 틀(Game.jsx)이 이 화면을 다시 그린다 */
export default function Prep({ lang: l }) {
  /* 예전 화면처럼 스페이스는 뜻 보기, 1은 아는 말, 2는 모르는 말. 단추나 입력 칸, 표현에 초점이 있을 때는 가로채지 않는다 */
  useEffect(() => {
    const onKey = e => {
      const el = e.target;
      if (e.metaKey || e.ctrlKey || e.altKey || (el.matches && el.matches("button,input,select,textarea,a,[role=button]"))) return;
      if (e.key === " ") { e.preventDefault(); prepAct("show"); } else if (e.key === "1") prepAct("k"); else if (e.key === "2") prepAct("s");
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, []);
  return (
    <div className="col prep">
      <p className="lead">읽기 전에 이 경기에 자주 나오는 낯선 말을 먼저 떠올려 봅니다. 지난 경기에서 몰랐던 말이 있으면 그것부터 나옵니다.</p>
      <Deck v={prepView()} />
      <Patterns lang={l} />
    </div>
  );
}
