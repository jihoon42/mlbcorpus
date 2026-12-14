import { useEffect, useLayoutEffect, useMemo, useRef } from "react";
import { motion } from "motion/react";
import { state, statusOf } from "../lib/state.js";
import { loadRel, relView, relNames, relFind, relSentView, pickPlayer, pickEdge, showRelSent, drawWires } from "../lib/rel.js";
import Sent from "../components/Sent.jsx";
import { tr } from "../lib/motion.js";
import "../styles/rel.css";

const onKey = act => e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); act(); } };
let toMe = false;   // 줄에 있는 이름을 키보드로 눌러 선수를 바꿨을 때. 그 단추는 사라지므로 초점을 가운데 선수로 옮긴다

/* 한 줄: 선수 이름과 동사. 이름을 누르면 그 선수가 가운데로 오고, 동사를 누르면 그 줄이 골라지고 장면의 문장이 아래에 나온다.
   동사가 사전에 있는 말이면 읽기 화면의 표현과 같은 모양으로 보이고 카드가 열린다. 여기서 누른 말은 공부 기록에 넣지 않는다 */
function Row({ dir, r }) {
  const id = r.key ? r.vl + ":" + r.key : null, pick = () => pickEdge(r.e, id);
  const who = r.oid ? <button type="button" className="pl" data-rel={r.oid} onClick={e => { toMe = e.detail === 0; pickPlayer(r.oid, r.name); }}>{r.name}</button> : <span>{r.name}</span>;
  const verb = id
    ? <span className={"u " + statusOf(r.vl, r.key) + (state.sel === id ? " sel" : "")} tabIndex={0} role="button" data-id={id} data-o="1" data-e={r.e} onClick={pick} onKeyDown={onKey(pick)}>{r.shown}</span>
    : <button type="button" className="pl" data-e={r.e} onClick={pick}>{r.shown}</button>;
  return <li className={r.sel ? "sel" : undefined}>{dir === "i" ? <>{who} {verb}</> : <>{verb} {who}</>}<small>{r.fam} {r.n}번</small></li>;
}
function Side({ dir, cls, rows, n, sum, head }) {
  return (
    <div className={"relcol " + cls}>
      <p className="sidehead"><b>{head} {n}건</b>{sum ? <><br />{sum}</> : null}</p>
      {rows.length ? <ol className={"side " + cls}>{rows.map(r => <Row key={r.e} dir={dir} r={r} />)}</ol> : <p className="empty">캡션에 나온 장면이 없습니다.</p>}
    </div>
  );
}

/* 선수 찾기. 목록에서 고르면 바로, 직접 쳤으면 입력을 마쳤을 때 옮겨 간다. 그리는 일은 이벤트가 끝난 뒤로 미룬다.
   선수가 바뀌면 예전 화면처럼 칸을 비운다. 칸은 그대로 두므로 이어서 다른 이름을 찾을 수 있다 */
function Seek({ R, id }) {
  const ref = useRef(null);
  const list = useMemo(() => <datalist id="relnames">{relNames(R).map((n, i) => <option value={n} key={i} />)}</datalist>, [R]);
  useEffect(() => {
    const el = ref.current;
    const seek = e => {
      const k = relFind(el.value);
      if (k) { if (k !== String(state.relId)) setTimeout(() => pickPlayer(k), 0); }
      else if (el.value.trim() && e.type === "change") { el.value = ""; el.placeholder = "목록에 있는 이름을 골라 주세요"; }
    };
    el.addEventListener("input", seek); el.addEventListener("change", seek);
    return () => { el.removeEventListener("input", seek); el.removeEventListener("change", seek); };
  }, []);
  useEffect(() => { const el = ref.current; el.value = ""; el.placeholder = "영문 이름으로 찾기"; }, [id]);
  return (
    <>
      <label htmlFor="relq">선수</label>
      <input id="relq" ref={ref} list="relnames" placeholder="영문 이름으로 찾기" autoComplete="off" />
      {list}
    </>
  );
}

/* 고른 줄의 장면을 적은 기록 문장과 캡션. 문장은 그때 받아 와서 화면에만 쓴다.
   응답은 카드가 열리는 도중에도, 카드의 관련 표현이 차례로 나오는 도중에도 올 수 있다. 그때 같이 움직이면 한 번에 움직이는 것이 셋을 넘으므로 예전 화면처럼 움직임 없이 바로 보인다 */
function Scene() {
  const s = relSentView();
  if (!s) return <div id="relsent" aria-live="polite" />;
  if (s.kind === "wait") return <div id="relsent" aria-live="polite"><p className="note">이 장면을 적은 문장을 받아 오는 중…</p></div>;
  if (s.kind === "err") return <div id="relsent" aria-live="polite"><div className="err">문장을 받지 못했습니다 ({s.err}). 인터넷 연결을 확인한 뒤 다시 눌러 보세요.</div></div>;
  return (
    <div id="relsent" aria-live="polite">
      <div className="relsent">
        <h4>{s.head}</h4>
        <p className="when">{s.when} 기록 문장과 캡션에서 주어가 누구인지 견줘 보세요. 화살표가 출발하는 선수가 캡션의 주어입니다.</p>
        {s.rows.length ? s.rows.map(r => <div className="rrow" key={r.sKey}><span className="kind">{r.kind}</span><div><Sent text={r.text} lang={r.l} sKey={r.sKey} free /></div></div>)
          : <p className="note">이 장면의 문장을 찾지 못했습니다.</p>}
      </div>
    </div>
  );
}

/* 맞대결 화면. 경기를 받기 전에도 열린다. 무엇을 보일지는 lib/rel.js가 정하고, 상태가 바뀌면 틀(Game.jsx)이 이 화면을 다시 그린다.
   선은 줄의 자리를 잰 뒤에 그려야 해서 그릴 때마다, 그리고 너비가 바뀔 때마다 다시 긋는다 */
export default function Rel({ lang, both }) {
  const ego = useRef(null);
  useEffect(() => { loadRel(); }, []);
  useEffect(() => { if (state.relEdge) showRelSent(); }, [lang, both]);   // 이 화면에 돌아왔을 때와 언어를 바꿨을 때. 받아 둔 경기는 다시 부르지 않는다
  const v = relView(), id = v.kind === "ok" ? v.id : null;
  useLayoutEffect(() => { drawWires(ego.current); });
  useEffect(() => {
    const el = ego.current;
    if (!el) return;
    let raf = 0;
    const draw = () => { cancelAnimationFrame(raf); raf = requestAnimationFrame(() => drawWires(ego.current)); };
    const ro = new ResizeObserver(draw);
    ro.observe(el);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(draw);
    return () => { ro.disconnect(); cancelAnimationFrame(raf); };
  }, [id]);
  useEffect(() => { if (toMe) { toMe = false; const me = ego.current && ego.current.querySelector(".me"); if (me) me.focus(); } }, [id]);
  if (v.kind !== "ok") {
    return <div className="col rel"><p className="note">{v.kind === "missing" ? "맞대결 자료(relations.js)를 찾지 못했습니다. 인터넷 연결을 확인해 주세요." : "맞대결 자료를 불러오는 중…"}</p></div>;
  }
  return (
    <div className="col rel" data-free="1">
      <p className="lead">캡션에서 한 선수가 다른 선수에게 한 일을 화살표로 이었습니다. 화살표가 출발하는 쪽이 문장의 주어입니다. 이름을 누르면 그 선수로 옮겨 가고, 동사를 누르면 그 장면을 적은 문장이 아래에 나옵니다. 여기서 누른 말은 공부 기록에 넣지 않습니다.</p>
      {v.miss && <div className="err">{v.miss}는 다른 선수와 함께 나온 캡션이 적어서 가운데에 세울 수 없습니다. 다른 선수를 골라 보세요.</div>}
      <div className="relpick">
        <Seek R={v.R} id={v.id} />
        {v.quick.map(([k, name]) => <button type="button" className="quick" key={k} data-rel={k} onClick={() => pickPlayer(k, name)}>{name}</button>)}
      </div>
      <motion.div className="ego" id="ego" ref={ego} key={v.id} initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={tr({ duration: 0.3 })}>
        <svg className="wires" aria-hidden="true" />
        <Side dir="i" cls="in" rows={v.ins} n={v.ni} sum={v.topIn} head="이 선수에게 한 일" />
        <div className="me" tabIndex={-1}><strong>{v.name}</strong><small>{v.note}</small></div>
        <Side dir="o" cls="out" rows={v.outs} n={v.no} sum={v.topOut} head="이 선수가 한 일" />
      </motion.div>
      <Scene />
    </div>
  );
}
