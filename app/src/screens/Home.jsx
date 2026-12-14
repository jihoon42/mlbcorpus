import { motion } from "motion/react";
import { href } from "../lib/route.js";
import { FOUR, THREE, ONE_SENTENCE } from "../lib/home.js";
import { SCREENS } from "../lib/screens.js";
import FlipCard from "../components/FlipCard.jsx";
import { useReduced, tr } from "../lib/motion.js";

const ease = [0.2, 0.7, 0.2, 1];
const rise = { hidden: { opacity: 0, y: 18 }, show: { opacity: 1, y: 0, transition: { duration: 0.36, ease } } };

export default function Home() {
  /* 움직임을 줄이라는 설정이면 떠오르는 것 없이 처음부터 다 보인다 */
  const still = useReduced(), first = still ? false : "hidden";
  /* 아래 구역은 화면에 들어올 때 한 번 떠오른다 */
  const inView = still ? { initial: false } : { initial: "hidden", whileInView: "show", viewport: { once: true, margin: "-70px" } };
  return (
    <main className="home">
      {/* 처음 들어올 때 제목, 한 문장, 단추가 차례로 떠오르고 그 뒤에 카드가 한 장씩 떠오른다 */}
      <motion.section className="hero" initial={first} animate="show" variants={{ show: { transition: tr({ staggerChildren: 0.1 }) } }}>
        <motion.div variants={rise}>
          <p className="wip">12월 14일, React로 옮기는 중</p>
          <h1>Play-by-Word</h1>
        </motion.div>
        <motion.p className="one" variants={rise}>{ONE_SENTENCE}</motion.p>
        <motion.div className="cta" variants={rise}>
          <a className="btn" href={href("read")}>그날의 경기 읽기</a>
          <span>2026년 10월 28일, 월드시리즈 5차전</span>
        </motion.div>
      </motion.section>

      <section className="sec">
        <p className="kicker">그날 아침</p>
        <h2>아는 단어인데도 사전을 다시 찾았습니다</h2>
        <p className="lead">카드를 누르거나 마우스를 올리면 그 말이 경기 글에서 어떻게 쓰이는지 나옵니다.</p>
        <motion.ul className="four" initial={first} animate="show" variants={{ show: { transition: tr({ delayChildren: 0.42, staggerChildren: 0.14 }) } }}>
          {FOUR.map(w => <motion.li key={w.key} variants={rise}><FlipCard w={w} /></motion.li>)}
        </motion.ul>
      </section>

      <motion.section className="sec" {...inView} variants={rise}>
        <p className="kicker">세어 보기로 했다</p>
        <h2>쓰임을 세 가지 질문으로 나눴습니다</h2>
        <ul className="three">
          {THREE.map(t => (
            <li key={t.n}>
              <img src={t.img} alt="" width="1200" height="800" loading="lazy" />
              <b className="tn">{t.n}</b>
              <strong>{t.name}</strong>
              <span className="ta">{t.ask}</span>
              <span className="tt">{t.tag}</span>
            </li>
          ))}
        </ul>
      </motion.section>

      <motion.section className="sec go" {...inView} variants={rise}>
        <div>
          <p className="kicker">만든 것</p>
          <h2>그 사전으로 경기를 처음부터 끝까지 읽습니다</h2>
        </div>
        <a className="btn" href={href("read")}>그날의 경기 읽기</a>
      </motion.section>

      <motion.section className="sec" {...inView} variants={rise}>
        <p className="kicker">옮기는 중</p>
        <h2>옮긴 화면</h2>
        <ul className="check">
          {SCREENS.map(s => (
            <li key={s.id}>
              <strong>{s.name}</strong>
              <span>{s.note}</span>
              <b className={s.done ? "done" : "todo"}>{s.done ? "옮김" : "옮기는 중"}</b>
            </li>
          ))}
        </ul>
        {SCREENS.some(s => !s.done) && <p className="lead">옮기는 중인 화면은 하나씩 옮겨 채웁니다.</p>}
      </motion.section>
    </main>
  );
}
