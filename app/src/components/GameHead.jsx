import { useEffect, useRef } from "react";
import { motion } from "motion/react";
import { LANG } from "../lib/consts.js";
import { state } from "../lib/state.js";
import { counts, cover } from "../lib/progress.js";

const ease = [0.2, 0.7, 0.2, 1];

/* 숫자 하나. 값이 바뀌면 잠깐 커졌다 돌아온다. 처음 그릴 때는 움직이지 않는다 */
function Num({ v }) {
  const first = useRef(true);
  useEffect(() => { first.current = false; }, []);
  return <span key={v} className={first.current ? "num" : "num pop"}>{v}</span>;
}

/* 경기 머리: 점수판이 곧 읽기 진도다. 읽은 회의 칸이 채워지고, 칸을 누르면 그 회로 간다.
   옆의 막대는 이 경기에 나오는 표현 가운데 아는 말과 공부할 말이 몇 개인지다. 계산은 예전 화면의 renderHead와 같다 */
export default function GameHead() {
  const g = state.g, l = state.lang;
  const c = counts(l);
  const cv = cover(l), n = c.n || 1, pct = x => (100 * x / n).toFixed(1), has = new Set(g.halves.map(h => h.key));
  const jump = key => { const s = document.getElementById("h-" + key); if (s) s.scrollIntoView({ block: "start", behavior: "smooth" }); };
  const cell = (v, key) => {
    if (!has.has(key)) return <td className="x" key={key}>x</td>;
    const rd = state.read.has(key);
    return <td key={key}><button type="button" className={rd ? "rd" : undefined} data-jump={key} onClick={() => jump(key)} title={`${key.slice(0, -1)}회${key.endsWith("T") ? "초" : "말"}${rd ? ", 읽음" : ""}`}>{v ?? 0}</button></td>;
  };
  /* 막대는 표현의 표시와 카드가 먼저 움직인 뒤에 따라 움직인다 */
  const grow = { duration: 0.4, delay: 0.25, ease };
  return (
    <div className="ghead" id="ghead">
      <div className="gsc">
        <h2>{g.away.name} {g.R.a} : {g.R.h} {g.home.name}</h2>
        <p className="gd">{g.date}</p>
        <table className="line">
          <tbody>
            <tr><th></th>{g.lines.map(i => <th key={i.n}>{i.n}</th>)}<th className="r">R</th></tr>
            <tr><td className="t">{g.away.abbr}</td>{g.lines.map(i => cell(i.a, i.n + "T"))}<td className="r">{g.R.a}</td></tr>
            <tr><td className="t">{g.home.abbr}</td>{g.lines.map(i => cell(i.h, i.n + "B"))}<td className="r">{g.R.h}</td></tr>
          </tbody>
        </table>
        <p className="lnote">읽은 회는 칸이 채워집니다. 칸을 누르면 그 회로 갑니다.</p>
      </div>
      <div className="meter">
        <h3>이 경기의 {LANG[l]} 표현 {c.n}개</h3>
        <div className="bar" role="img" aria-label={`아는 말 ${c.k}개, 공부할 말 ${c.s}개, 아직 안 본 말 ${c.n - c.k - c.s}개`}>
          <motion.i className="k" initial={false} animate={{ width: pct(c.k) + "%" }} transition={grow} />
          <motion.i className="s" initial={false} animate={{ width: pct(c.s) + "%" }} transition={grow} />
        </div>
        <p className="cnt"><b className="k">아는 말 <Num v={c.k} /></b><b className="s">공부할 말 <Num v={c.s} /></b><span>아직 안 본 말 {c.n - c.k - c.s}</span></p>
        <p className="rd">처음 보는 경기에서 만날 표현 가운데 캡션은 <b>{cv.cap}%</b>{cv.off !== null && <>, 기록 문장은 <b>{cv.off}%</b></>}를 이미 압니다.{" "}
          {cv.target ? `다음 목표는 캡션 ${cv.target}%입니다. 자주 쓰는 말부터 ${cv.need}개를 더 익히면 닿습니다.` : "캡션의 표현 95%를 넘겼습니다."}</p>
      </div>
    </div>
  );
}
