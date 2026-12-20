import { MotionConfig } from "motion/react";
import { state } from "./lib/state.js";
import { useRoute } from "./lib/route.js";
import { useVersion } from "./lib/hooks.js";
import { useReduced } from "./lib/motion.js";
import Shell from "./components/Shell.jsx";
import Welcome from "./screens/Welcome.jsx";
import LearnPath from "./screens/LearnPath.jsx";
import GameReader from "./screens/GameReader.jsx";
import Wordbook from "./screens/Wordbook.jsx";
import Matchups from "./screens/Matchups.jsx";
import Guide from "./screens/Guide.jsx";
import LessonRunner from "./screens/LessonRunner.jsx";

/* Play-by-Word v2 (Duolingo Ballpark Edition)
   - 첫 방문(welcome): 10초 실전 맛보기 + 언어 선택 온보딩
   - 앱 본체(Shell): 좌측 아이콘 메뉴 / 중앙 학습 화면 / 우측 HUD·사전 카드
   - 풀스크린 레슨(LessonRunner): state.lesson이 열리면 1문제씩 집중 드릴 모드로 전환 */
export default function App() {
  const route = useRoute();
  useVersion();
  useReduced();

  if (route === "welcome") {
    return (
      <MotionConfig reducedMotion="user">
        <Welcome />
      </MotionConfig>
    );
  }

  let screen = null;
  if (route === "learn") screen = <LearnPath />;
  else if (route === "games" || route === "read") screen = <GameReader />;
  else if (route === "recap") screen = <GameReader initialView="recap" />;
  else if (route === "prep") screen = <GameReader initialView="patterns" />;
  else if (route === "quiz") screen = <LearnPath />;
  else if (route === "words") screen = <Wordbook />;
  else if (route === "rel") screen = <Matchups />;
  else if (route === "guide") screen = <Guide />;
  else screen = <LearnPath />;

  return (
    <MotionConfig reducedMotion="user">
      <Shell route={route}>
        {screen}
      </Shell>
      {state.lesson && <LessonRunner key={state.lesson.id} lesson={state.lesson} />}
    </MotionConfig>
  );
}
