import { useState } from "react";
import { motion } from "motion/react";
import LEX from "../lib/lexicon.js";
import { completeOnboarding } from "../lib/actions.js";
import { go } from "../lib/route.js";
import { playSound } from "../lib/sound.js";
import { tr } from "../lib/motion.js";
import Mascot from "../components/Mascot.jsx";
import { IconBaseball, FlagIcon } from "../components/Icons.jsx";
import "../styles/welcome.css";

/* 첫 방문 온보딩 화면: 들어오자마자 '야구 영어·스페인어 인터랙티브 학습 앱'임을 직관적으로 드러낸다.
   10초 맛보기 퀴즈로 학습 재미를 즉시 체감하고, 영어/스페인어 중 하나를 눌러 바로 학습 경로로 진입한다. */
const TASTE_OPTS = [
  { id: "fans", text: "열렬한 야구 팬들" },
  { id: "wind", text: "부채로 바람을 일으키다" },
  { id: "k", text: "삼진으로 돌려세우다", right: true },
];

export default function Welcome() {
  const [picked, setPicked] = useState(null);
  const fanUnit = LEX.en.units["fan|V"];
  const fanPct = fanUnit?.ev?.[0] ? Math.round(fanUnit.ev[0][1] * 100) : 89;
  const fanFreq = fanUnit ? fanUnit.f.toLocaleString() : "";
  const isRight = picked === "k";
  const mascotMood = !picked ? "idle" : isRight ? "cheer" : "oops";

  const choose = opt => {
    setPicked(opt.id);
    playSound(opt.right ? "correct" : "wrong");
  };

  const start = lang => {
    completeOnboarding(lang);
    go("learn");
  };

  return (
    <div className="welcome-page">
      <header className="welcome-top">
        <div className="welcome-brand">
          <IconBaseball size={30} />
          <span>Play-by-Word</span>
        </div>
        <div className="welcome-top-acts">
          <button type="button" className="duo-btn ghost sm" onClick={() => { completeOnboarding("en"); go("guide"); }}>
            언어학 원리
          </button>
          <button type="button" className="duo-btn outline sm" onClick={() => start("en")}>
            바로 입장
          </button>
        </div>
      </header>

      <main className="welcome-main">
        <motion.section
          className="welcome-visual"
          initial={{ opacity: 0, y: 18 }}
          animate={{ opacity: 1, y: 0 }}
          transition={tr({ duration: 0.4 })}
        >
          <div className="welcome-mascot-stage">
            <div className="stage-ring" />
            <Mascot mood={mascotMood} size={172} />
            <div className="float-pill p1">
              <span>⚾</span> 실제 MLB 실시간 중계
            </div>
            <div className="float-pill p2">
              <span>⚡</span> 영어 {LEX.meta.n_en.toLocaleString()} · 스페인어 {LEX.meta.n_es.toLocaleString()} 표현
            </div>
          </div>

          {/* 10초 인터랙티브 맛보기 퀴즈 */}
          <div className="taste-card">
            <div className="taste-head">
              <span className="duo-badge green">10초 실전 맛보기</span>
              <span className="taste-sub">MLB 캡션 {fanFreq}회 등장</span>
            </div>
            <p className="taste-q">
              투수가 타자를 향해 쓰는 동사 <mark className="taste-word" lang="en">fans</mark>,
              야구 중계에서는 무슨 뜻일까요?
            </p>
            <div className="taste-opts">
              {TASTE_OPTS.map(opt => {
                const chosen = picked === opt.id;
                const cls =
                  "taste-opt" +
                  (picked && opt.right ? " right" : "") +
                  (chosen && !opt.right ? " wrong" : "");
                return (
                  <button key={opt.id} type="button" className={cls} onClick={() => choose(opt)}>
                    <span>{opt.text}</span>
                    {picked && opt.right && <b>정답!</b>}
                  </button>
                );
              })}
            </div>
            {picked && (
              <motion.p
                className={"taste-fb " + (isRight ? "ok" : "no")}
                initial={{ opacity: 0, y: 6 }}
                animate={{ opacity: 1, y: 0 }}
                transition={tr({ duration: 0.22 })}
              >
                {isRight
                  ? `정확해요! 사전엔 '팬·부채'라고 나오지만, MLB 실제 캡션의 ${fanPct}%는 '삼진으로 돌려세우다'로 쓰여요.`
                  : `사전 뜻은 그렇지만, 실제 MLB 캡션의 ${fanPct}%에서 fans는 '삼진으로 돌려세우다'예요!`}
              </motion.p>
            )}
          </div>
        </motion.section>

        <motion.section
          className="welcome-copy"
          initial={{ opacity: 0, y: 18 }}
          animate={{ opacity: 1, y: 0 }}
          transition={tr({ duration: 0.4, delay: 0.08 })}
        >
          <div className="welcome-mob-mascot">
            <Mascot mood={mascotMood} size={88} />
          </div>
          <span className="duo-badge blue">MLB 실전 언어 학습 앱</span>
          <h1>
            사전만 봐선 안 읽히는 야구 영어·스페인어,
            <br />
            <span className="hl-green">실제 경기</span>로 게임처럼 배우세요
          </h1>
          <p className="welcome-lead">
            135만 타석과 18만 하이라이트 캡션에서 뽑은 실제 표현을 단계별 퀴즈와
            이닝별 중계 읽기로 익힙니다.
          </p>

          <div className="welcome-ctas">
            <button type="button" className="duo-btn green lg full" onClick={() => start("en")}>
              <FlagIcon lang="en" size={24} />
              <span>영어 학습 시작하기</span>
            </button>
            <button type="button" className="duo-btn blue lg full" onClick={() => start("es")}>
              <FlagIcon lang="es" size={24} />
              <span>스페인어 학습 시작하기</span>
            </button>
          </div>

          <div className="welcome-pillars">
            <div className="pillar">
              <strong className="p-green">1. 단계별 드릴</strong>
              <span>빈칸·뜻·어순 조립·짝 맞추기까지 1문제씩 즉각 피드백</span>
            </div>
            <div className="pillar">
              <strong className="p-blue">2. 9이닝 실전 읽기</strong>
              <span>실제 MLB 경기를 이닝별로 읽고 모르는 말만 탭해 수집</span>
            </div>
            <div className="pillar">
              <strong className="p-orange">3. 쓰임 네트워크 사전</strong>
              <span>바꿔 쓸 말(계열)·같이 쓰는 말(통합)·Statcast 타구 수치</span>
            </div>
          </div>
        </motion.section>
      </main>

      <footer className="welcome-foot">
        문장은 MLB Stats API에서 실시간으로 받아 오며 저장소에 보관하지 않습니다. 홍익대학교 불어불문학과 〈언어의미와정보〉 졸업 프로젝트.
      </footer>
    </div>
  );
}
