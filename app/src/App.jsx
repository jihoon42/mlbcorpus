import { useEffect, useRef } from "react";
import { MotionConfig } from "motion/react";
import { useRoute, href, settle } from "./lib/route.js";
import { ported } from "./lib/screens.js";
import Home from "./screens/Home.jsx";
import Game from "./screens/Game.jsx";
import Soon from "./screens/Soon.jsx";
import { useReduced } from "./lib/motion.js";

/* 뼈대: 머리, 화면 하나, 발. 화면 전환은 주소의 hash로 한다.
   "#/"가 첫 화면이고, 경기를 여는 화면(read, recap, prep, quiz, rel) 가운데 옮긴 것은 Game이, 아직인 것은 안내(Soon)가 그린다 */
export default function App() {
  const route = useRoute();
  const prev = useRef(route);
  useEffect(() => { settle(prev.current, route); prev.current = route; }, [route]);   // 화면을 바꾸면 맨 위에서 시작한다. 옮긴 화면끼리는 탭 줄을 기준으로 한다 (lib/route.js)
  useReduced();   // 움직임을 줄이라는 설정이 바뀌면 다시 그린다 (lib/motion.js)
  return (
    <MotionConfig reducedMotion="user">
      <div className="wrap">
        <header className="top">
          <a className="brand" href={href("home")}>Play-by-Word</a>
          {route !== "home" && <span className="wip">12월 14일, React로 옮기는 중</span>}
        </header>
        {route === "home" ? <Home /> : ported(route) ? <Game route={route} /> : <Soon route={route} />}
        <footer className="foot">
          문장은 MLB Stats API에서 그때그때 받아 오며 저작권은 MLB에 있습니다. 표현 사전은 2019년부터 2026년 8월까지의 기록 문장 135만 타석과 하이라이트 캡션 18만 건을 네트워크로 분석해 만들었고, 원문은 담고 있지 않습니다. 공부 기록은 이 브라우저에만 남습니다. 홍익대학교 〈언어의미와정보〉 2026-2 프로젝트.
        </footer>
      </div>
    </MotionConfig>
  );
}
