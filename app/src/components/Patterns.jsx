import { Fragment, memo } from "react";
import { patterns } from "../lib/patterns.js";
import { Unit, Plain, Gloss } from "./Sent.jsx";

/* 이 경기의 문형. 가로로 읽으면 문장의 틀이고, 세로로 쌓인 말은 그 자리에 갈아 끼울 수 있는 말이다.
   틀을 고르는 계산은 lib/patterns.js에 있다. 여기의 말도 누르면 뜻풀이 줄과 카드가 열리고 공부할 말로 적힌다.
   틀에 그대로 적힌 낱말은 스페인어로 공부할 때 기초 낱말이면 누를 수 있다 */
export default memo(function Patterns({ lang: l }) {
  const ps = patterns(l);
  if (!ps.length) return null;
  return (
    <section className="ptns">
      <h3>이 경기의 문형</h3>
      <p className="note">기록 문장은 몇 가지 틀로 쓰입니다. 가로로 읽으면 문장의 틀이고, 세로로 쌓인 말은 그 자리에 갈아 끼울 수 있는 말입니다. 옆의 숫자는 이 경기에 나온 횟수입니다. 모르는 말은 눌러 보세요.</p>
      {ps.map((e, n) => {
        const sKey = "pt" + l + n;
        const lits = t => t.trim().split(/\s+/).filter(Boolean).map((w, i) => (
          <Fragment key={i}>{i ? " " : ""}{w.includes("#") ? w.replace("#", "숫자") : <Plain seg={{ text: w, w: /^[\wÀ-ÿ]/.test(w) }} lang={l} sKey={sKey} />}</Fragment>
        ));
        return (
          <div className="ptn" key={n}>
            <div className="pn">틀 {n + 1}. 이 경기에 {e.n}번</div>
            <div className="ptr" data-s={sKey}>
              {e.parts.map((pt, i) => {
                if (pt.t === "P") return <span className="nm" key={i}>선수</span>;
                if (pt.t === "L") return pt.text.trim() ? <span className="lt" key={i}>{lits(pt.text)}</span> : null;
                const fs = [...e.fill[i].entries()].sort((a, b) => b[1].n - a[1].n).slice(0, 5);
                return <span className="colx" key={i}>{fs.map(([key, f]) => <span key={key}><Unit seg={{ key, text: f.text }} lang={l} sKey={sKey} />{fs.length > 1 && <small>{f.n}</small>}</span>)}</span>;
              })}
            </div>
            <Gloss sKey={sKey} />
            <p className="pex" lang={l}>{e.ex}</p>
          </div>
        );
      })}
    </section>
  );
});
