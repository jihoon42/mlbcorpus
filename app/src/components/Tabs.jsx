import { state } from "../lib/state.js";
import { counts } from "../lib/progress.js";
import { useVersion } from "../lib/hooks.js";
import { href } from "../lib/route.js";
import { SCREENS } from "../lib/screens.js";
import Num from "./Num.jsx";

/* 단계: 예습, 읽기, 문제, 기사는 차례가 있어서 번호를 붙였다. 맞대결은 곁가지.
   아직 옮기지 않은 단계에는 "옮기는 중"이라고 적는다. 오른쪽의 작은 숫자는 읽는 동안에도 보이는 진도다 */
const STEPS = [["prep", "예습", 1], ["read", "읽기", 2], ["quiz", "문제", 3], ["recap", "기사", 4]];
const ported = id => (SCREENS.find(s => s.id === id) || {}).done;

export default function Tabs({ route }) {
  useVersion();
  const g = state.g, l = state.lang;
  let mini = null;
  if (g && g.plays.length && route !== "rel") {
    const c = counts(l), nRead = g.halves.filter(h => state.read.has(h.key)).length;
    mini = <span className="mini" id="mini"><b className="k">아는 말 <Num v={c.k} /></b><b className="s">공부할 말 <Num v={c.s} /></b><span>읽은 회 <Num v={nRead} />/{g.halves.length}</span></span>;
  }
  const tab = (id, name, n) => (
    <a className={"tab" + (n ? "" : " aux") + (ported(id) ? "" : " todo")} role="tab" href={href(id)} aria-selected={route === id} title={ported(id) ? undefined : "옮기는 중"} key={id}>
      {n ? <i>{n}</i> : null}{name}{!ported(id) && <small>옮기는 중</small>}
    </a>
  );
  return (
    <nav className="tabs" role="tablist" id="tabs">
      {STEPS.map(t => tab(...t))}<span className="sep" />{tab("rel", "맞대결")}{mini}
    </nav>
  );
}
