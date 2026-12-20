import { useEffect, useState } from "react";
import { motion, AnimatePresence } from "motion/react";
import { state, store } from "../lib/state.js";
import { ensureDate, loadDate, loadGame } from "../lib/game.js";
import { CURATED_DATES, buildGamePath, buildTopicPath } from "../lib/course.js";
import { buildTopicLesson, buildGameQuizLesson, buildPrepLesson } from "../lib/lesson.js";
import { setCourseMode, setDate, setReaderView, launchLesson } from "../lib/actions.js";
import { go } from "../lib/route.js";
import { useVersion } from "../lib/hooks.js";
import { playSound } from "../lib/sound.js";
import { tr } from "../lib/motion.js";
import Mascot from "../components/Mascot.jsx";
import { NodeIcon } from "../components/Icons.jsx";
import "../styles/path.css";

/* S자 커브 오프셋 (px) — 듀오링고 특유의 부드러운 지그재그 리듬 */
const OFFSETS = [0, -52, -74, -38, 22, 66, 48, -10];
const MASCOT_MOODS = ["happy", "idle", "streak", "cheer", "thinking"];

/* 경기 변경 서랍: 추천 2026 명경기 프리셋 + 날짜 피커 + 해당 날짜 경기 목록 */
function GamePickerDrawer({ onClose }) {
  const s = state.sched;
  const pickDate = d => {
    setDate(d);
  };
  return (
    <motion.div
      className="game-drawer"
      initial={{ opacity: 0, height: 0 }}
      animate={{ opacity: 1, height: "auto" }}
      exit={{ opacity: 0, height: 0 }}
      transition={tr({ duration: 0.22 })}
    >
      <div className="gd-inner">
        <div className="gd-top">
          <strong>추천 2026 MLB 경기 바로 가기</strong>
          <button type="button" className="duo-btn ghost sm" onClick={onClose}>닫기</button>
        </div>
        <div className="gd-presets">
          {CURATED_DATES.map(p => (
            <button
              key={p.date}
              type="button"
              className={"preset-chip" + (state.date === p.date ? " active" : "")}
              onClick={() => pickDate(p.date)}
            >
              <span className="preset-badge">{p.badge}</span>
              <b>{p.label}</b>
              <small>{p.sub}</small>
            </button>
          ))}
        </div>
        <div className="gd-custom">
          <label htmlFor="path-date">다른 날짜 고르기</label>
          <input
            id="path-date"
            type="date"
            value={state.date}
            onChange={e => pickDate(e.target.value)}
          />
        </div>
        <div className="gd-games">
          {s.status === "loading" && <span className="gd-note">경기 목록을 불러오는 중…</span>}
          {s.status === "empty" && <span className="gd-note">이 날은 경기가 없습니다. 위 추천 경기나 시즌 날짜를 골라 보세요.</span>}
          {s.games.map(g => (
            <button
              key={g.pk}
              type="button"
              className={"gd-game-btn" + (g.pk === state.pk ? " active" : "")}
              onClick={() => { loadGame(g.pk); onClose(); }}
            >
              <span>{g.label}</span>
              <small>{g.note}</small>
            </button>
          ))}
        </div>
      </div>
    </motion.div>
  );
}

/* 개별 S자 경로 노드 + 클릭 시 펼쳐지는 듀오링고 말풍선 카드 */
function PathNode({ node, idx, color, openId, setOpenId, onStart }) {
  const offset = OFFSETS[idx % OFFSETS.length];
  const isOpen = openId === node.id;
  const stateCls = node.done ? "done" : node.current ? "current" : node.partial ? "partial" : "upcoming";

  const clickNode = () => {
    playSound("tap");
    setOpenId(isOpen ? null : node.id);
  };

  return (
    <div className="path-row" style={{ transform: `translateX(${offset}px)` }}>
      <div className="node-anchor">
        {node.current && !isOpen && (
          <motion.div
            className="start-float"
            animate={{ y: [0, -5, 0] }}
            transition={tr({ duration: 1.8, repeat: Infinity, ease: "easeInOut" })}
          >
            시작!
          </motion.div>
        )}

        <button
          type="button"
          className={`path-node ${color} ${stateCls}`}
          onClick={clickNode}
          aria-expanded={isOpen}
          aria-label={`${node.title} (${node.done ? "완료" : "학습 가능"})`}
        >
          {node.current && (
            <svg className="node-ring" viewBox="0 0 96 96" aria-hidden="true">
              <circle cx="48" cy="48" r="44" />
            </svg>
          )}
          <span className="node-disc">
            <NodeIcon kind={node.done ? "check" : node.icon} size={30} />
          </span>
        </button>

        <div className="node-caption">
          <strong>{node.title}</strong>
          {node.done && <span className="node-done-tag">완료</span>}
        </div>

        <AnimatePresence>
          {isOpen && (
            <motion.div
              className={`node-popover ${color}`}
              initial={{ opacity: 0, scale: 0.92, y: -6 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.94, y: -6 }}
              transition={tr({ duration: 0.16 })}
            >
              <div className="np-arrow" />
              <h4>{node.title}</h4>
              <p>{node.sub}</p>
              <button
                type="button"
                className="duo-btn full sm np-cta"
                onClick={() => { setOpenId(null); onStart(node); }}
              >
                {node.done ? `다시 복습하기 (+${node.xp} XP)` : `시작하기 (+${node.xp} XP)`}
              </button>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}

export default function LearnPath() {
  useVersion();
  const [openId, setOpenId] = useState(null);
  const [pickerOpen, setPickerOpen] = useState(false);

  const mode = store.courseMode;
  const l = state.lang;
  const g = state.g;

  useEffect(() => {
    if (mode === "game") ensureDate();
  }, [mode]);

  const units = mode === "topic" ? buildTopicPath(l) : buildGamePath(g, l);
  const totalNodes = units.reduce((s, u) => s + u.nodes.length, 0);
  const doneNodes = units.reduce((s, u) => s + u.nodes.filter(n => n.done).length, 0);

  const startNode = node => {
    if (node.kind === "topic") {
      launchLesson(buildTopicLesson(l, node));
    } else if (node.kind === "prep") {
      launchLesson(buildPrepLesson(l, { nodeId: node.id, xpReward: node.xp }));
    } else if (node.kind === "midquiz") {
      launchLesson(buildGameQuizLesson(l, {
        limit: 5,
        nodeId: node.id,
        title: "중반 체크포인트 퀴즈",
        subtitle: "이 경기의 핵심 표현 5문제로 점검해요",
        xpReward: node.xp,
      }));
    } else if (node.kind === "quiz") {
      launchLesson(buildGameQuizLesson(l, {
        limit: 10,
        nodeId: node.id,
        title: "경기 총정리 실전 드릴",
        subtitle: "실제 경기 문장으로 푸는 종합 문제",
        xpReward: node.xp,
      }));
    } else if (node.kind === "patterns") {
      setReaderView("patterns");
      go("games");
    } else if (node.kind === "inning") {
      setReaderView("inning", node.halfKey);
      go("games");
    } else if (node.kind === "recap") {
      setReaderView("recap");
      go("games");
    }
  };

  return (
    <div className="learn-page">
      {/* 상단 코스 모드 전환기: 오늘의 경기 코스 vs 주제별 기초 코스 */}
      <div className="course-switch" role="tablist" aria-label="학습 코스 선택">
        <button
          type="button"
          role="tab"
          aria-selected={mode === "game"}
          className={"cs-tab" + (mode === "game" ? " active" : "")}
          onClick={() => { setOpenId(null); setCourseMode("game"); }}
        >
          <span className="cs-ico">🏟️</span>
          <div>
            <b>오늘의 경기 코스</b>
            <small>실제 MLB 1경기를 9이닝 단계로</small>
          </div>
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={mode === "topic"}
          className={"cs-tab" + (mode === "topic" ? " active" : "")}
          onClick={() => { setOpenId(null); setCourseMode("topic"); }}
        >
          <span className="cs-ico">⚾</span>
          <div>
            <b>주제별 기초 코스</b>
            <small>타격·투구·수비·주루 즉시 드릴</small>
          </div>
        </button>
      </div>

      {/* 경기 코스 헤더 바 */}
      {mode === "game" && (
        <div className="active-game-bar">
          <div className="agb-row">
            <div className="agb-info">
              <span className="duo-badge green">LIVE MLB API</span>
              {g ? (
                <>
                  <h2>{g.away.name} {g.R.a} : {g.R.h} {g.home.name}</h2>
                  <p>{g.date} · 총 {g.plays.length}타석 · 완료 {doneNodes} / {totalNodes} 스테이지</p>
                </>
              ) : (
                <>
                  <h2>{state.date} 경기를 불러오는 중…</h2>
                  <p>실제 기록 문장과 하이라이트 캡션을 받아 코스를 만들고 있어요</p>
                </>
              )}
            </div>
            <button
              type="button"
              className="duo-btn outline sm"
              onClick={() => setPickerOpen(v => !v)}
            >
              {pickerOpen ? "닫기" : "경기 바꾸기"}
            </button>
          </div>

          <AnimatePresence>
            {pickerOpen && <GamePickerDrawer onClose={() => setPickerOpen(false)} />}
          </AnimatePresence>
        </div>
      )}

      {/* 주제별 코스 진행 바 */}
      {mode === "topic" && (
        <div className="topic-summary-bar">
          <div>
            <span className="duo-badge blue">{l === "en" ? "영어 야구 코퍼스" : "스페인어 야구 코퍼스"}</span>
            <h2>5개 야구 영역 마스터 코스</h2>
            <p>사전 통계와 계열·통합 관계로 만든 즉각 드릴 · 완료 {doneNodes} / {totalNodes} 레슨</p>
          </div>
          <div className="tsb-prog">
            <div className="prog-track">
              <div className="prog-fill blue" style={{ width: Math.round((doneNodes / (totalNodes || 1)) * 100) + "%" }} />
            </div>
          </div>
        </div>
      )}

      {/* API 에러 배너 */}
      {mode === "game" && state.msg && (
        <div className="err-banner" role="alert">
          <span>{state.msg.what} ({state.msg.detail}). 인터넷 연결을 확인하거나 주제별 기초 코스를 바로 이용해 보세요.</span>
          <div style={{ display: "flex", gap: 8 }}>
            <button type="button" className="duo-btn outline sm" onClick={loadDate}>다시 불러오기</button>
            <button type="button" className="duo-btn blue sm" onClick={() => setCourseMode("topic")}>주제별 코스 열기</button>
          </div>
        </div>
      )}

      {/* 로딩 스켈레톤 */}
      {mode === "game" && !g && !state.msg && (
        <div className="path-loading">
          <div className="skel-box" style={{ height: 96, marginBottom: 24 }} />
          <div className="path-skel-nodes">
            {[0, -48, -64, -20].map((x, i) => (
              <div key={i} className="skel-box" style={{ width: 76, height: 70, borderRadius: "50%", transform: `translateX(${x}px)` }} />
            ))}
          </div>
          <p className="path-loading-tip">
            잠시만 기다려 주세요! 기다리기 싫다면{" "}
            <button type="button" className="link-btn" onClick={() => setCourseMode("topic")}>
              주제별 기초 코스
            </button>
            를 먼저 풀 수 있어요.
          </p>
        </div>
      )}

      {/* S자 듀오링고 학습 경로 */}
      <div className="path-units">
        {units.map((unit, uIdx) => {
          const uDone = unit.nodes.filter(n => n.done).length;
          return (
            <section className="unit-block" key={unit.id}>
              <header className={`unit-banner ${unit.color}`}>
                <div className="ub-text">
                  <span className="ub-kicker">UNIT {unit.unitNum} · {unit.badge}</span>
                  <h3>{unit.title}</h3>
                  <p>{unit.subtitle}</p>
                </div>
                <div className="ub-stat">
                  <strong>{uDone}/{unit.nodes.length}</strong>
                  <small>완료</small>
                </div>
              </header>

              <div className="unit-track">
                {/* 경로 옆에서 응원하는 마스코트 */}
                <div className={"track-mascot " + (uIdx % 2 === 0 ? "right" : "left")}>
                  <Mascot mood={MASCOT_MOODS[uIdx % MASCOT_MOODS.length]} size={96} />
                </div>

                {unit.nodes.map((node, nIdx) => (
                  <PathNode
                    key={node.id}
                    node={node}
                    idx={uIdx * 2 + nIdx}
                    color={unit.color}
                    openId={openId}
                    setOpenId={setOpenId}
                    onStart={startNode}
                  />
                ))}
              </div>
            </section>
          );
        })}
      </div>
    </div>
  );
}
