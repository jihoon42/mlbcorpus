import { motion } from "motion/react";
import { href } from "../lib/route.js";
import { SCREENS, OLD_SCREEN } from "../lib/screens.js";
import Tabs from "../components/Tabs.jsx";
import { tr } from "../lib/motion.js";

/* 아직 옮기지 않은 화면의 자리. 탭과 안내 카드만 둔다 */
export default function Soon({ route }) {
  const s = SCREENS.find(x => x.id === route && !x.done);
  return (
    <main>
      <Tabs route={route} />
      <motion.section className="soon" key={route} initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={tr({ duration: 0.3, ease: [0.2, 0.7, 0.2, 1] })}>
        <p className="kicker">옮기는 중</p>
        <h2>{s ? s.name : "이 화면"}</h2>
        {s && <p className="what">{s.desc}</p>}
        <p className="state">옮기는 중입니다. {OLD_SCREEN}</p>
        <p className="row2"><a className="btn" href={href("read")}>읽기로 가기</a><a className="btn ghost" href={href("home")}>첫 화면으로</a></p>
      </motion.section>
    </main>
  );
}
