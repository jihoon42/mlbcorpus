import { motion } from "motion/react";
import LEX from "../lib/lexicon.js";
import { store } from "../lib/state.js";
import { quizNow, qDone, qRight, pickOpt, pickChunk, quizAgain } from "../lib/quiz.js";
import { select } from "../lib/actions.js";
import { gained } from "../lib/progress.js";
import { evName, fullKo } from "../lib/tag.js";
import { go } from "../lib/route.js";
import { tr } from "../lib/motion.js";
import "../styles/quiz.css";

/* 답한 뒤의 풀이는 아래에서 떠오른다. 경기 머리의 막대와 숫자는 그 뒤에 따라 움직인다 (둘째 박자, components/Card.jsx의 설명) */
const rise = () => ({ initial: { opacity: 0, y: 8 }, animate: { opacity: 1, y: 0 }, transition: tr({ duration: 0.24, ease: [0.2, 0.7, 0.2, 1] }) });

/* 낱말 문제: 빈칸에 넣을 말 고르기(form)와 칠한 말의 뜻 고르기(meaning). 맞히면 아는 말로, 틀리면 공부할 말로 옮긴다 */
function Choice({ q, n, lang: l }) {
  const U = LEX[l].units, u = U[q.key], ans = q.picked !== null, ok = q.picked === q.answer;
  const alts = (u.ev.length && u.ev[0][1] >= 0.5 ? u.alt || [] : []).map(k => (U[k] || {}).fm).filter(Boolean).map(f => f[0]).slice(0, 4);
  return (
    <div className="q">
      <div className="meta">{n + 1}번. {q.o.p.inning}회{q.o.p.top ? "초" : "말"} {q.o.kind}{q.was === "study" ? ". 공부할 말" : ""}</div>
      <p className="sent" lang={l}>{q.o.segs.map((x, i) => (i !== q.o.i ? x.text : !ans && q.type === "form" ? <span className="blank" key={i}>?</span> : <mark className="tgt" key={i}>{x.text}</mark>))}</p>
      <p className="cue">{q.type === "form" ? <>빈칸에 들어갈 말을 고르세요. 뜻: <b>{q.cue}</b></> : "칠한 말의 뜻을 고르세요."}</p>
      <div className="opts">
        {q.opts.map(o => (
          <button type="button" key={o} className={"opt" + (q.type === "meaning" ? " ko" : "") + (ans && o === q.answer ? " right" : "") + (q.picked === o && o !== q.answer ? " wrong" : "")}
            data-q={n} data-o={o} disabled={ans} onClick={() => pickOpt(n, o)}>{o}</button>
        ))}
      </div>
      {ans && (
        <motion.div className={"fb " + (ok ? "ok" : "no")} {...rise()}>
          <b>{ok ? "맞았습니다. 아는 말로 옮겼습니다." : `정답은 ${q.answer}입니다. 공부할 말에 넣었습니다.`}</b> <span lang={l}>{u.fm[0] || u.u}</span>: {fullKo(u.ko)}.
          {alts.length > 0 && <> 같은 장면에 쓰는 다른 말: <span lang={l}>{alts.join(", ")}</span>.</>}
          {" "}<button type="button" className="lk" data-chip={l + ":" + q.key} onClick={() => select(l + ":" + q.key, true)}>쓰임 더 보기</button>
        </motion.div>
      )}
    </div>
  );
}

/* 순서 맞추기: 아래의 말을 순서대로 눌러 기록 문장을 만든다. 놓인 말을 다시 누르면 빠진다. 다 놓으면 채점한다 */
function Order({ q, n, lang: l }) {
  const done = q.done !== null, used = new Set(q.picked), p = q.p;
  const chunk = (i, where) => (
    <button type="button" key={i} className={"chunk" + (where === "pool" && used.has(i) ? " used" : "")} lang={l} data-oq={n} data-oi={i} data-ow={where}
      disabled={done || (where === "pool" && used.has(i))} onClick={() => pickChunk(n, i, where)}>{q.at[i]}</button>
  );
  return (
    <div className="q">
      <div className="meta">{n + 1}번. {p.inning}회{p.top ? "초" : "말"} 기록 문장. 순서 맞추기</div>
      <p className="cue">말을 순서대로 눌러 이 타석의 기록 문장을 만드세요. 타자는 <b>{q.at[0]}</b>, 결과는 <b>{evName(p.type, p.event)}</b>입니다.</p>
      <div className={"built" + (done ? (q.done ? " ok" : " no") : "")}>
        {q.picked.length ? q.picked.map(i => chunk(i, "built")) : <span className="ph">누른 말이 여기에 놓입니다. 놓인 말을 다시 누르면 빠집니다.</span>}
      </div>
      {done ? (
        <motion.div className={"fb " + (q.done ? "ok" : "no")} {...rise()}>
          <b>{q.done ? "맞았습니다." : "순서가 다릅니다."}</b> <span lang={l}>{q.at.join(" ")}.</span>{q.n > 1 ? ` 같은 틀의 문장이 이 경기에 ${q.n}번 나옵니다.` : ""}
        </motion.div>
      ) : <div className="pool">{q.order.map(i => chunk(i, "pool"))}</div>}
    </div>
  );
}

/* 문제 화면. 이 경기의 문장으로 만든 문제를 푼다. 무엇을 낼지와 답했을 때의 기록은 lib/quiz.js가 한다.
   상태가 바뀌면 틀(Game.jsx)이 이 화면을 다시 그린다 */
export default function Quiz({ lang: l }) {
  const qs = quizNow().qs;
  if (!qs.length) return <div className="col quiz"><p className="note">이 경기의 문장으로는 문제를 만들지 못했습니다.</p></div>;
  const done = qs.filter(qDone).length, right = qs.filter(qRight).length;
  return (
    <div className="col quiz">
      <p className="lead">이 경기의 문장으로 만든 문제입니다. 공부할 말부터 나옵니다. 낱말 문제는 맞히면 아는 말로, 틀리면 공부할 말로 옮깁니다. 순서 맞추기는 문장의 틀을 익히는 문제입니다.</p>
      {qs.map((q, n) => (q.type === "order" ? <Order key={n} q={q} n={n} lang={l} /> : <Choice key={n} q={q} n={n} lang={l} />))}
      {done < qs.length ? <p className="note">{qs.length}문제 가운데 {done}문제를 풀었습니다.</p> : (
        <motion.div className="next" {...rise()}>
          <p>{qs.length}문제 가운데 {right}문제를 맞혔습니다. 이 경기에서 아는 말이 {gained()}개 늘었고, 공부할 말은 모두 {store.study[l].size}개입니다. 틀린 말은 다음 경기의 예습에 먼저 나옵니다.</p>
          <div className="row2"><button type="button" className="btn" onClick={() => go("recap", "top")}>기사 읽기</button><button type="button" className="btn ghost" data-quiz="again" onClick={() => { quizAgain(); go("quiz", "top"); }}>다른 문제 풀기</button></div>
        </motion.div>
      )}
    </div>
  );
}
