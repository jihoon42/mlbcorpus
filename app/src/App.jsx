import { useRoute, href } from "./lib/route.js";

/* 뼈대. 화면은 차례로 옮긴다 */
export default function App() {
  const route = useRoute();
  return (
    <div className="wrap">
      <header className="top">
        <a className="brand" href={href("home")}>Play-by-Word</a>
        <span className="wip">12월 14일, React로 옮기는 중</span>
      </header>
      <section className="soon">
        <h2>{route === "home" ? "첫 화면" : "이 화면"}은 옮기는 중입니다</h2>
        <p>지금은 예전 화면(web/index.html)에서 됩니다.</p>
      </section>
    </div>
  );
}
