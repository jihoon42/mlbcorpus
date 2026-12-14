import { memo, useRef } from "react";
import { motion } from "motion/react";
import LEX from "../lib/lexicon.js";
import { BASIC_ES, split } from "../lib/consts.js";
import { state, statusOf } from "../lib/state.js";
import { tagged, shortKo, hint } from "../lib/tag.js";
import { useSnap } from "../lib/hooks.js";
import { lookup, basic, select } from "../lib/actions.js";
import { tr } from "../lib/motion.js";

const onKey = act => e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); act(); } };

/* 표현 하나. 아직 안 본 말은 옅은 점선, 공부할 말은 굵은 밑줄, 아는 말은 표시가 없다.
   제 상태만 보고 있다가 바뀌면 혼자 다시 그린다. 처음 그릴 때와 상태가 달라졌으면 chg를 붙여 바뀌는 순간이 보이게 한다 */
export const Unit = memo(function Unit({ seg, lang, sKey, hk, free }) {
  const id = lang + ":" + seg.key;
  const snap = useSnap(() => statusOf(lang, seg.key) + (state.sel === id ? " sel" : ""));
  const st = snap.split(" ")[0], first = useRef(st);
  const act = () => lookup({ id, w: seg.text, o: !!seg.obj, sKey, hk, free });
  return (
    <span className={"u " + snap + (st !== first.current ? " chg" : "")} tabIndex={0} role="button" data-id={id} data-o={seg.obj ? "1" : undefined}
      onClick={act} onKeyDown={onKey(act)}>{seg.text}</span>
  );
});

/* 표현이 아닌 낱말. 스페인어로 공부할 때는 관사, 전치사, 서수 같은 기초 낱말도 누를 수 있다 */
export function Plain({ seg, lang, sKey }) {
  if (lang !== "es" || seg.name || !seg.w) return seg.text;
  const low = seg.text.toLowerCase();
  if (!BASIC_ES[low]) return seg.text;
  const act = () => basic(sKey, low, seg.text);
  return <span className="b" tabIndex={0} role="button" data-b={low} onClick={act} onKeyDown={onKey(act)}>{seg.text}</span>;
}

/* 문장 아래의 뜻풀이 줄. 누른 말의 뜻이 누른 차례로 나타난다. 줄의 말을 누르면 카드가 열린다 */
export function Gloss({ sKey }) {
  useSnap(() => (state.gl[sKey] || []).length);
  const list = state.gl[sKey] || [];
  const anim = { initial: { opacity: 0, y: -4 }, animate: { opacity: 1, y: 0 }, transition: tr({ duration: 0.2 }) };
  return (
    <div className="gls" data-g={sKey}>
      {list.map(e => {
        if (e.b) return <motion.span className="ge b" key={"b" + e.b} {...anim}><b>{e.w}</b>{BASIC_ES[e.b]}</motion.span>;
        const [l, k] = split(e.id), u = LEX[l].units[k];
        return <motion.button className="ge" key={e.id} title="자세히 보기" onClick={() => select(e.id, true)} {...anim}><b>{e.w}</b>{u.ko ? shortKo(u.ko, e.o) : hint(u)}</motion.button>;
      })}
    </div>
  );
}

/* 문장 하나와 그 아래의 뜻풀이 줄. 문장에서 표현을 찾는 일은 lib/tag.js가 한다. as는 기사의 제목처럼 p가 아닌 것으로 그릴 때 준다.
   free는 누른 말을 공부 기록에 넣지 않는 자리(맞대결)에서 준다 */
export default function Sent({ text, lang, sKey, hk, cls, as: Tag = "p", free }) {
  return (
    <>
      <Tag className={"sent" + (cls ? " " + cls : "")} lang={lang} data-s={sKey}>
        {tagged(text, lang).map((s, i) => (s.key ? <Unit key={i} seg={s} lang={lang} sKey={sKey} hk={hk} free={free} /> : <Plain key={i} seg={s} lang={lang} sKey={sKey} />))}
      </Tag>
      <Gloss sKey={sKey} />
    </>
  );
}
