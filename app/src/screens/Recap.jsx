import { memo } from "react";
import { motion } from "motion/react";
import { LANG, other } from "../lib/consts.js";
import { recapCount } from "../lib/recap.js";
import { useSnap } from "../lib/hooks.js";
import Sent from "../components/Sent.jsx";
import { tr } from "../lib/motion.js";
import "../styles/recap.css";

const ease = [0.2, 0.7, 0.2, 1];
/* 제목과 문단이 위에서부터 차례로 떠오른다. 0.3초씩 0.1초 간격이라 한 번에 셋까지만 움직인다.
   처음 화면에 들어오는 일곱 덩이만 그렇게 하고, 그 아래는 기다리지 않고 바로 보인다 */
const rise = i => (i < 7 ? { initial: { opacity: 0, y: 12 }, animate: { opacity: 1, y: 0 }, transition: tr({ duration: 0.3, delay: i * 0.1, ease }) } : {});

/* 안내 글. 아는 말의 수는 기록이 바뀌면 따라 바뀐다 */
function Lead({ r, lang: l }) {
  const [n, k] = useSnap(() => { const c = recapCount(r, l); return c.n + " " + c.k; }).split(" ");
  return <p className="lead">같은 경기를 다룬 기사입니다. 기록 문장과 캡션에서 익힌 말이 여기에도 나오는지 보세요. 이 기사에 나오는 표현 {n}개 가운데 {k}개가 아는 말입니다. 모르는 말은 여기서도 누를 수 있습니다.</p>;
}

/* 기사 한 편: 제목, 글쓴이, 문단. 열쇠는 예전 화면과 같다(제목은 enh, 문단은 enp0부터) */
function Article({ a, lang: ll, still }) {
  const up = i => (still ? {} : rise(i));
  return (
    <>
      <motion.div className="rise" {...up(0)}>
        <Sent as="h2" text={a.headline} lang={ll} sKey={ll + "h"} />
        <div className="by">{a.by}</div>
      </motion.div>
      {a.ps.map((p, i) => <motion.div className="rise" key={i} {...up(i + 1)}><Sent text={p} lang={ll} sKey={ll + "p" + i} /></motion.div>)}
    </>
  );
}

/* 기사 화면. 익힌 말이 다른 글에도 나오는 것을 본다. 두 언어 같이 보기를 켜면 다른 언어의 기사가 아래에 붙는다.
   상태가 바뀌어도 이 덩어리는 다시 그리지 않고, 표현과 뜻풀이 줄과 안내 글의 숫자가 제 것만 다시 그린다 */
export default memo(function Recap({ g, lang: l, both }) {
  const r = g.recap[l], o = other(l), r2 = both && g.recap[o];
  if (!r) return <div className="col"><p className="note">이 경기에는 {LANG[l]} 기사가 없습니다.</p></div>;
  return (
    <div className="col recap">
      <Lead r={r} lang={l} />
      <Article a={r} lang={l} />
      {r2 && <><hr /><Article a={r2} lang={o} still /></>}
    </div>
  );
});
