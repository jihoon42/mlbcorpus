import { useState } from "react";
import { motion } from "motion/react";
import { tr } from "../lib/motion.js";

/* 그날의 말 한 장. 누르거나 마우스를 올리면 뒤집힌다.
   앞면은 사전의 뜻으로 잘못 읽은 그림, 뒷면은 실제 장면과 야구 글에서의 쓰임이다 */
export default function FlipCard({ w }) {
  const [pinned, setPinned] = useState(false);
  const [hover, setHover] = useState(false);
  const flipped = pinned || hover;
  const press = () => { if (flipped) { setPinned(false); setHover(false); } else setPinned(true); };
  return (
    <button type="button" className="flip" aria-pressed={flipped} onClick={press}
      onPointerEnter={e => { if (e.pointerType === "mouse") setHover(true); }} onPointerLeave={() => setHover(false)}>
      <motion.span className="flip-in" initial={false} animate={{ rotateY: flipped ? 180 : 0 }} transition={tr({ duration: 0.4, ease: [0.2, 0.7, 0.2, 1] })}>
        <span className="face front" aria-hidden={flipped}>
          <img src={w.front} alt="" width="1200" height="800" />
          <span className="fw" lang="en">{w.word}</span>
          <span className="fl">사전의 뜻</span>
          <span className="fm">{w.dict}</span>
          <span className="fq">{w.wrong}</span>
        </span>
        <span className="face back" aria-hidden={!flipped}>
          <img src={w.back} alt="" width="1200" height="800" />
          <span className="fw" lang="en">{w.word}</span>
          <span className="fl">경기 글에서의 쓰임</span>
          <span className="fm">{w.use}</span>
          {w.num && <span className="fn">{w.num}</span>}
        </span>
      </motion.span>
    </button>
  );
}
