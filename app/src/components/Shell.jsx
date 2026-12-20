import { useEffect, useRef, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import LEX from "../lib/lexicon.js";
import { state, store } from "../lib/state.js";
import { cover } from "../lib/progress.js";
import { setLang, setBoth, setSound, select, closeCard, launchLesson } from "../lib/actions.js";
import { buildReviewLesson } from "../lib/lesson.js";
import { href, navKey } from "../lib/route.js";
import { useVersion } from "../lib/hooks.js";
import { tr } from "../lib/motion.js";
import Mascot from "./Mascot.jsx";
import WordCard from "./WordCard.jsx";
import Num from "./Num.jsx";
import {
  IconBaseball, IconLearn, IconGames, IconWords, IconMatchups, IconGuide,
  IconFlame, IconBolt, IconSound, FlagIcon,
} from "./Icons.jsx";

const NAV_ITEMS = [
  { id: "learn", label: "학습", Icon: IconLearn },
  { id: "games", label: "경기 실전", Icon: IconGames },
  { id: "words", label: "단어장", Icon: IconWords },
  { id: "rel", label: "맞대결", Icon: IconMatchups },
  { id: "guide", label: "언어학 노트", Icon: IconGuide },
];

function LangPopover() {
  const [open, setOpen] = useState(false);
  const wrap = useRef(null);
  const l = state.lang;

  useEffect(() => {
    if (!open) return;
    const onDown = e => { if (wrap.current && !wrap.current.contains(e.target)) setOpen(false); };
    document.addEventListener("pointerdown", onDown);
    return () => document.removeEventListener("pointerdown", onDown);
  }, [open]);

  return (
    <div className="lang-pop-wrap" ref={wrap}>
      <button
        type="button"
        className="hud-pill lang-btn"
        aria-expanded={open}
        onClick={() => setOpen(v => !v)}
        title="공부할 언어 바꾸기"
      >
        <FlagIcon lang={l} size={20} />
        <span>{l === "en" ? "영어" : "스페인어"}</span>
      </button>
      {open && (
        <div className="lang-pop" role="menu">
          <p className="lang-pop-title">학습 언어 선택</p>
          <button
            type="button"
            className={"lang-opt" + (l === "en" ? " active" : "")}
            onClick={() => { setLang("en"); setOpen(false); }}
          >
            <FlagIcon lang="en" size={24} />
            <div>
              영어 (MLB EN)
              <small>표현 {LEX.meta.n_en.toLocaleString()}개 · Statcast 뉘앙스</small>
            </div>
          </button>
          <button
            type="button"
            className={"lang-opt" + (l === "es" ? " active" : "")}
            onClick={() => { setLang("es"); setOpen(false); }}
          >
            <FlagIcon lang="es" size={24} />
            <div>
              스페인어 (MLB ES)
              <small>표현 {LEX.meta.n_es.toLocaleString()}개 · 기초 낱말 풀이</small>
            </div>
          </button>
          <label className="lang-both-row">
            <span>두 언어 같이 보기</span>
            <input type="checkbox" checked={state.both} onChange={e => setBoth(e.target.checked)} />
          </label>
        </div>
      )}
    </div>
  );
}

function RightRail() {
  const l = state.lang;
  const cv = cover(l);
  const goalPct = Math.min(100, Math.round((store.dailyXp / store.dailyGoal) * 100));
  const U = LEX[l].units;
  const studyList = [...store.study[l]].filter(k => U[k]).reverse();

  return (
    <aside className="right-rail">
      <div className="hud-strip">
        <LangPopover />
        <span className="hud-pill streak" title="연속 학습일">
          <IconFlame size={19} />
          <Num v={store.streak} />
        </span>
        <span className="hud-pill xp" title="오늘 획득한 XP">
          <IconBolt size={19} />
          <Num v={store.dailyXp} />
        </span>
        <button
          type="button"
          className="hud-pill sound-btn"
          onClick={() => setSound(!store.sound)}
          aria-label={store.sound ? "효과음 끄기" : "효과음 켜기"}
          title={store.sound ? "효과음 켜짐" : "효과음 꺼짐"}
        >
          <IconSound on={store.sound} size={18} />
        </button>
      </div>

      {/* 단어를 선택하면 우측 레일에 언어학 사전 카드가 바로 펼쳐진다 */}
      {state.sel ? (
        <WordCard id={state.sel} />
      ) : (
        <>
          {/* 오늘의 목표 카드 */}
          <div className="rail-card">
            <div className="rail-card-head">
              <h3>오늘의 학습 목표</h3>
              <span className="rail-meta">{goalPct}%</span>
            </div>
            <div className="goal-row">
              <Mascot mood={goalPct >= 100 ? "cheer" : store.dailyXp > 0 ? "happy" : "idle"} size={58} />
              <div className="goal-info">
                <div className="goal-num">
                  <b><Num v={store.dailyXp} /> / {store.dailyGoal} XP</b>
                  <span>누적 {store.xp} XP</span>
                </div>
                <div className="prog-track">
                  <div className="prog-fill gold" style={{ width: goalPct + "%" }} />
                </div>
              </div>
            </div>
          </div>

          {/* 실제 MLB 코퍼스 이해도 카드 */}
          <div className="rail-card">
            <div className="rail-card-head">
              <h3>MLB 캡션 이해도</h3>
              <span className="duo-badge green">아는 말 {store.known[l].size}</span>
            </div>
            <div className="cov-big">
              <strong>{cv.cap}%</strong>
              {cv.off !== null && <span>기록 문장 {cv.off}%</span>}
            </div>
            <div className="prog-track">
              <div className="prog-fill" style={{ width: Math.max(4, cv.cap) + "%" }} />
            </div>
            <p className="cov-desc">
              {cv.target
                ? <>다음 목표 <b>{cv.target}%</b>까지 자주 쓰는 표현 <b>{cv.need}개</b>가 남았어요.</>
                : <>캡션 핵심 표현 <b>95% 이상</b>을 마스터했어요!</>}
            </p>
          </div>

          {/* 약점 집중 복습 큐 */}
          <div className="rail-card">
            <div className="rail-card-head">
              <h3>공부할 말 복습</h3>
              <span className="duo-badge orange">{studyList.length}개</span>
            </div>
            {studyList.length > 0 ? (
              <div className="study-chips">
                {studyList.slice(0, 8).map(k => (
                  <button
                    key={k}
                    type="button"
                    className="study-chip"
                    lang={l}
                    onClick={() => select(l + ":" + k, true)}
                  >
                    {U[k].fm[0] || U[k].u}
                  </button>
                ))}
              </div>
            ) : (
              <p className="cov-desc" style={{ marginTop: 0, marginBottom: 12 }}>
                경기에서 모르는 말을 누르거나 퀴즈에서 틀린 말이 여기에 모여요.
              </p>
            )}
            <button
              type="button"
              className="duo-btn orange sm full"
              onClick={() => launchLesson(buildReviewLesson(l))}
            >
              {studyList.length > 0 ? "약점 집중 복습 (+20 XP)" : "핵심 표현 빠른 복습 (+20 XP)"}
            </button>
          </div>
        </>
      )}
    </aside>
  );
}

export default function Shell({ route, children }) {
  useVersion();
  const active = navKey(route);

  return (
    <div className="app-shell">
      {/* 모바일 상단바 */}
      <header className="mob-top">
        <a className="mob-top-brand" href={href("learn")}>
          <IconBaseball size={24} />
          <span>Play-by-Word</span>
        </a>
        <div className="mob-hud">
          <LangPopover />
          <span className="hud-pill streak"><IconFlame size={17} /><Num v={store.streak} /></span>
          <span className="hud-pill xp"><IconBolt size={17} /><Num v={store.dailyXp} /></span>
          <button
            type="button"
            className="hud-pill sound-btn"
            onClick={() => setSound(!store.sound)}
            aria-label={store.sound ? "효과음 끄기" : "효과음 켜기"}
          >
            <IconSound on={store.sound} size={17} />
          </button>
        </div>
      </header>

      {/* 데스크톱 좌측 네비게이션 */}
      <nav className="side-nav" aria-label="주 메뉴">
        <a className="nav-brand" href={href("learn")}>
          <IconBaseball size={32} />
          <div>
            <span>Play-by-Word</span>
            <span className="brand-sub">MLB 야구 언어 학습</span>
          </div>
        </a>
        <div className="nav-list">
          {NAV_ITEMS.map(({ id, label, Icon }) => (
            <a
              key={id}
              href={href(id)}
              className={"nav-item" + (active === id ? " active" : "")}
              aria-current={active === id ? "page" : undefined}
            >
              <Icon size={26} active={active === id} />
              <span>{label}</span>
            </a>
          ))}
        </div>
        <div className="nav-foot">
          <a href={href("welcome")}>처음 소개 다시 보기</a>
          <br />
          홍익대 〈언어의미와정보〉
          <br />
          MLB Stats API 실시간 연동
        </div>
      </nav>

      {/* 중앙 화면 */}
      <main className="app-main">
        {children}
      </main>

      {/* 데스크톱 우측 HUD + 사전 카드 */}
      <RightRail />

      {/* 모바일 하단 탭바 */}
      <nav className="mob-nav" aria-label="모바일 주 메뉴">
        {NAV_ITEMS.map(({ id, label, Icon }) => (
          <a
            key={id}
            href={href(id)}
            className={"mob-nav-item" + (active === id ? " active" : "")}
            aria-current={active === id ? "page" : undefined}
          >
            <Icon size={22} active={active === id} />
            <span>{label}</span>
          </a>
        ))}
      </nav>

      {/* 모바일 전용 사전 바텀 시트 (데스크톱에서는 우측 레일이 담당) */}
      <AnimatePresence>
        {state.sel && state.sheet && (
          <MobileWordSheet id={state.sel} />
        )}
      </AnimatePresence>

      {/* 토스트 알림 */}
      <AnimatePresence>
        {state.toast && (
          <motion.div
            key={state.toast.id}
            className="toast-wrap"
            initial={{ opacity: 0, y: -16 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -12 }}
            transition={tr({ duration: 0.22 })}
          >
            <div className={"toast-pill " + (state.toast.tone || "green")}>
              {state.toast.text}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

/* 900px 이하 모바일에서만 바텀 시트를 띄운다 */
function MobileWordSheet({ id }) {
  const [isMob, setIsMob] = useState(() => typeof window !== "undefined" && window.innerWidth <= 900);
  useEffect(() => {
    const onResize = () => setIsMob(window.innerWidth <= 900);
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, []);
  if (!isMob) return null;
  return (
    <motion.div
      className="sheet-backdrop"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      onClick={e => { if (e.target === e.currentTarget) closeCard(); }}
    >
      <motion.div
        className="sheet-panel"
        initial={{ y: "100%" }}
        animate={{ y: 0 }}
        exit={{ y: "100%" }}
        transition={tr({ duration: 0.26 })}
      >
        <WordCard id={id} modal />
      </motion.div>
    </motion.div>
  );
}
