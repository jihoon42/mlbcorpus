import { useEffect, useLayoutEffect, useMemo, useRef } from "react";
import { motion } from "motion/react";
import { state, statusOf } from "../lib/state.js";
import { loadRel, relView, relNames, relFind, relSentView, pickPlayer, pickEdge, showRelSent, drawWires } from "../lib/rel.js";
import { useVersion } from "../lib/hooks.js";
import { tr } from "../lib/motion.js";
import Sent from "../components/Sent.jsx";
import "../styles/rel.css";

const onKey = act => e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); act(); } };

function Row({ dir, r }) {
  const id = r.key ? r.vl + ":" + r.key : null;
  const pick = () => pickEdge(r.e, id);
  const who = r.oid
    ? <button type="button" className="rel-pl" onClick={() => pickPlayer(r.oid, r.name)}>{r.name}</button>
    : <span className="rel-pl-txt">{r.name}</span>;
  const verb = id
    ? <span className={"u " + statusOf(r.vl, r.key) + (state.sel === id ? " sel" : "")} tabIndex={0} role="button" onClick={pick} onKeyDown={onKey(pick)}>{r.shown}</span>
    : <button type="button" className="rel-vb" onClick={pick}>{r.shown}</button>;

  return (
    <li className={"rel-row" + (r.sel ? " sel" : "")}>
      <div className="rel-row-main">
        {dir === "i" ? <>{who} {verb}</> : <>{verb} {who}</>}
      </div>
      <small>{r.fam} · {r.n}번</small>
    </li>
  );
}

function Side({ dir, cls, rows, n, sum, head }) {
  return (
    <div className={"rel-col " + cls}>
      <div className="rel-sidehead">
        <b>{head} ({n}건)</b>
        {sum && <span>{sum}</span>}
      </div>
      {rows.length ? (
        <ol className={"side " + cls}>
          {rows.map(r => <Row key={r.e} dir={dir} r={r} />)}
        </ol>
      ) : (
        <p className="rel-empty">캡션에 나온 장면이 없어요.</p>
      )}
    </div>
  );
}

function Seek({ R, id }) {
  const ref = useRef(null);
  const list = useMemo(() => (
    <datalist id="relnames">
      {relNames(R).map((n, i) => <option value={n} key={i} />)}
    </datalist>
  ), [R]);

  useEffect(() => {
    const el = ref.current;
    const seek = e => {
      const k = relFind(el.value);
      if (k) {
        if (k !== String(state.relId)) setTimeout(() => pickPlayer(k), 0);
      } else if (el.value.trim() && e.type === "change") {
        el.value = "";
        el.placeholder = "목록에 있는 영문 이름을 골라 주세요";
      }
    };
    el.addEventListener("input", seek);
    el.addEventListener("change", seek);
    return () => {
      el.removeEventListener("input", seek);
      el.removeEventListener("change", seek);
    };
  }, []);

  useEffect(() => {
    const el = ref.current;
    if (el) { el.value = ""; el.placeholder = "영문 선수 이름으로 검색 (예: Shohei Ohtani)"; }
  }, [id]);

  return (
    <div className="rel-seek">
      <span aria-hidden="true">🔍</span>
      <input id="relq" ref={ref} list="relnames" placeholder="영문 선수 이름으로 검색" autoComplete="off" />
      {list}
    </div>
  );
}

function SceneBox() {
  const s = relSentView();
  if (!s) return null;
  if (s.kind === "wait") {
    return <div className="duo-card rel-scene"><p className="rel-empty">이 장면을 적은 실제 MLB 문장을 받아 오는 중…</p></div>;
  }
  if (s.kind === "err") {
    return <div className="err-banner">문장을 받지 못했어요 ({s.err}). 인터넷 연결을 확인한 뒤 다시 눌러 보세요.</div>;
  }
  return (
    <motion.div
      className="duo-card rel-scene"
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={tr({ duration: 0.2 })}
    >
      <div className="rs-head">
        <span className="duo-badge purple">실제 장면 문장 비교</span>
        <h4>{s.head}</h4>
        <p>{s.when} 화살표가 출발하는 선수가 캡션 문장의 주어예요.</p>
      </div>
      <div className="rs-rows">
        {s.rows.length ? s.rows.map(r => (
          <div className="rs-row" key={r.sKey}>
            {r.kind && <span className="duo-badge blue">{r.kind}</span>}
            <div className="rs-sent">
              <Sent text={r.text} lang={r.l} sKey={r.sKey} free />
            </div>
          </div>
        )) : <p className="rel-empty">이 장면의 문장을 찾지 못했습니다.</p>}
      </div>
    </motion.div>
  );
}

/* 선수 맞대결 동사 관계망 (Rel 화면 리디자인) */
export default function Matchups() {
  useVersion();
  const ego = useRef(null);
  const lang = state.lang;
  const both = state.both;

  useEffect(() => { loadRel(); }, []);
  useEffect(() => { if (state.relEdge) showRelSent(); }, [lang, both]);

  const v = relView();
  const id = v.kind === "ok" ? v.id : null;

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

  return (
    <div className="rel-page">
      <section className="rel-hero">
        <span className="duo-badge purple">캡션 동사 네트워크</span>
        <h1>선수 맞대결 관계망</h1>
        <p>
          MLB 하이라이트 캡션에서 <b>누가 누구에게 무엇을 했는지</b> 화살표로 이었어요.
          선수 이름을 누르면 그 선수가 중심이 되고, 동사를 누르면 실제 장면 문장과 사전 카드가 열립니다.
        </p>
      </section>

      {v.kind !== "ok" ? (
        <div className="duo-card rel-loading">
          {v.kind === "missing"
            ? "맞대결 자료(relations.js)를 찾지 못했습니다."
            : "맞대결 관계망 자료를 불러오는 중…"}
        </div>
      ) : (
        <>
          {v.miss && (
            <div className="err-banner">
              {v.miss} 선수는 다른 선수와 함께 나온 캡션이 적어 중심에 세울 수 없어요. 다른 선수를 골라 보세요.
            </div>
          )}

          <div className="rel-controls">
            <Seek R={v.R} id={v.id} />
            <div className="rel-quicks">
              {v.quick.map(([k, name]) => (
                <button
                  key={k}
                  type="button"
                  className={"rel-q-chip" + (k === v.id ? " active" : "")}
                  onClick={() => pickPlayer(k, name)}
                >
                  {name}
                </button>
              ))}
            </div>
          </div>

          <motion.div
            className="ego-stage duo-card"
            ref={ego}
            key={v.id}
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={tr({ duration: 0.25 })}
          >
            <svg className="wires" aria-hidden="true" />
            <Side dir="i" cls="in" rows={v.ins} n={v.ni} sum={v.topIn} head="이 선수에게 한 일" />
            <div className="me" tabIndex={-1}>
              <span className="me-tag">PLAYER</span>
              <strong>{v.name}</strong>
              <small>{v.note}</small>
            </div>
            <Side dir="o" cls="out" rows={v.outs} n={v.no} sum={v.topOut} head="이 선수가 한 일" />
          </motion.div>

          <SceneBox />
        </>
      )}
    </div>
  );
}
