import { MotionConfig } from "motion/react";
import { useRoute, href } from "./lib/route.js";
import { OLD_SCREEN } from "./lib/screens.js";
import { useEffect } from "react";
import Home from "./screens/Home.jsx";
import Read from "./screens/Read.jsx";

/* 뼈대: 머리, 화면 하나, 발. 화면 전환은 주소의 hash로 한다 */
export default function App() {
  const route = useRoute();
  useEffect(() => { window.scrollTo(0, 0); }, [route]);   // 화면을 바꾸면 맨 위에서 시작한다
  return (
    <MotionConfig reducedMotion="user">
      <div className="wrap">
        <header className="top">
          <a className="brand" href={href("home")}>Play-by-Word</a>
          {route !== "home" && <span className="wip">12월 14일, React로 옮기는 중</span>}
        </header>
        {route === "home" ? <Home /> : route === "read" ? <Read /> : (
          <section className="soon">
            <h2>이 화면은 옮기는 중입니다</h2>
            <p>{OLD_SCREEN}</p>
            <p><a className="btn ghost sm" href={href("home")}>첫 화면으로</a></p>
          </section>
        )}
        <footer className="foot">
          문장은 MLB Stats API에서 그때그때 받아 오며 저작권은 MLB에 있습니다. 표현 사전은 2019년부터 2026년 8월까지의 기록 문장 135만 타석과 하이라이트 캡션 18만 건을 네트워크로 분석해 만들었고, 원문은 담고 있지 않습니다. 공부 기록은 이 브라우저에만 남습니다. 홍익대학교 〈언어의미와정보〉 2026-2 프로젝트.
        </footer>
      </div>
    </MotionConfig>
  );
}
