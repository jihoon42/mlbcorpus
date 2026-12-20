import { useEffect, useState } from "react";
import { motion, AnimatePresence } from "motion/react";
import LEX from "../lib/lexicon.js";
import { LANG, other } from "../lib/consts.js";
import { state, addXp, markNodeDone, bump } from "../lib/state.js";
import { ensureDate, loadDate, loadGame, capText } from "../lib/game.js";
import { CURATED_DATES } from "../lib/course.js";
import { counts, ansText } from "../lib/progress.js";
import { recapCount } from "../lib/recap.js";
import { fullKo, hint } from "../lib/tag.js";
import { buildPrepLesson, buildGameQuizLesson } from "../lib/lesson.js";
import {
  setDate, doneHalf, review, showAnswer,
  setReaderView, setActiveHalf, launchLesson, showToast,
} from "../lib/actions.js";
import { useVersion, useSnap } from "../lib/hooks.js";
import { playSound } from "../lib/sound.js";
import { tr } from "../lib/motion.js";
import Sent from "../components/Sent.jsx";
import Patterns from "../components/Patterns.jsx";
import Num from "../components/Num.jsx";
import "../styles/reader.css";

/* 타석 카드 하나: 공식 기록 문장 + 결과 보기 + 하이라이트 캡션 */
function PlayCard({ p, lang: l, both, hk }) {
  const o = other(l);
  const cap = capText(p, l);
  const ocap = capText(p, o);
  const checked = useSnap(() => state.checked.has(p.abi));

  return (
    <article className={"play-card" + (p.runs ? " scoring" : "")}>
      <div className="pc-top">
        <div className="pc-badges">
          <span className={"pc-no" + (p.runs ? " sc" : "")}>#{p.no}</span>
          {p.runs > 0 && <span className="duo-badge green">⚾ +{p.runs}득점</span>}
        </div>
        {checked ? (
          <span className="pc-ans-val">{ansText(p)}</span>
        ) : (
          <button type="button" className="pc-ans-btn" onClick={() => showAnswer(p.abi)}>
            결과 보기
          </button>
        )}
      </div>

      <div className="pc-body">
        {p[l] ? (
          <Sent text={p[l]} lang={l} sKey={l + "r" + p.abi} hk={hk} />
        ) : (
          <p className="pc-empty">이 타석의 {LANG[l]} 기록 문장을 받지 못했습니다.</p>
        )}
        {both && p[o] && <Sent text={p[o]} lang={o} sKey={o + "r" + p.abi} hk={hk} cls="oth" />}
      </div>

      {cap && (
        <div className="pc-caption">
          <span className="pc-cap-tag">🎬 하이라이트 캡션</span>
          <Sent text={cap} lang={l} sKey={l + "c" + p.abi} hk={hk} />
          {both && ocap && <Sent text={ocap} lang={o} sKey={o + "c" + p.abi} hk={hk} cls="oth" />}
        </div>
      )}
    </article>
  );
}

/* 반 이닝 완료 & 미니 복습 카드 */
function HalfFooter({ hk, lang: l, nextHalf, onNextHalf }) {
  useVersion();
  const U = LEX[l].units;
  const isDone = state.read.has(hk);
  const ids = [...(state.looked[hk] || [])].filter(id => id.startsWith(l + ":"));

  if (!isDone) {
    return (
      <div className="half-end-card">
        <div className="hec-copy">
          <h4>이 회를 다 읽으셨나요?</h4>
          <p>누르지 않고 읽은 표현은 자동으로 '아는 말'로 기록되고 +10 XP를 받아요.</p>
        </div>
        <button type="button" className="duo-btn green" onClick={() => doneHalf(hk)}>
          이 회 읽기 완료 (+10 XP)
        </button>
      </div>
    );
  }

  return (
    <div className="half-end-card done">
      <div className="hec-done-head">
        <span className="duo-badge green">✓ 읽기 완료</span>
        {nextHalf && onNextHalf && (
          <button type="button" className="duo-btn blue sm" onClick={() => onNextHalf(nextHalf.key)}>
            다음 이닝 ({nextHalf.inning}회{nextHalf.top ? "초" : "말"}) →
          </button>
        )}
      </div>

      {ids.length > 0 ? (
        <div className="mini-rev">
          <h4>이 회에서 찾아본 표현 {ids.length}개 미니 복습</h4>
          <div className="mini-rev-list">
            {ids.map(id => {
              const u = U[id.slice(3)];
              const st = state.rv[id];
              const ko = u.ko ? fullKo(u.ko) : hint(u);
              return (
                <div className="mr-row" key={id}>
                  <strong className="mr-word" lang={l}>{u.fm[0] || u.u}</strong>
                  {!st ? (
                    <>
                      <span className="mr-hint">뜻을 떠올려 보세요</span>
                      <button type="button" className="duo-btn outline sm" onClick={() => review(id, "open")}>뜻 보기</button>
                    </>
                  ) : st === "open" ? (
                    <>
                      <span className="mr-ko">{ko}</span>
                      <div className="mr-acts">
                        <button type="button" className="duo-btn green sm" onClick={() => review(id, "known")}>기억해요</button>
                        <button type="button" className="duo-btn outline sm" onClick={() => review(id, "still")}>더 볼래요</button>
                      </div>
                    </>
                  ) : (
                    <>
                      <span className="mr-ko">{ko}</span>
                      <span className={"duo-badge " + (st === "known" ? "green" : "orange")}>
                        {st === "known" ? "아는 말로 이동!" : "공부할 말 유지"}
                      </span>
                    </>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      ) : (
        <p className="hec-clean">모르는 말 없이 깔끔하게 읽었어요!</p>
      )}
    </div>
  );
}

/* 듀오링고 스토리 스타일 MLB.com 공식 리캡 기사 */
function RecapStory({ g, lang: l, both }) {
  const r = g.recap[l];
  const o = other(l);
  const r2 = both && g.recap[o];
  const [readDone, setReadDone] = useState(false);

  if (!r) {
    return (
      <div className="duo-card story-empty">
        <h3>이 경기에는 {LANG[l]} 공식 리캡 기사가 아직 없어요</h3>
        <p>다른 날짜의 종료 경기를 고르거나 중계 읽기로 돌아가 보세요.</p>
      </div>
    );
  }

  const c = recapCount(r, l);
  const pct = c.n ? Math.round((c.k / c.n) * 100) : 0;

  const finishStory = () => {
    if (!readDone) {
      setReadDone(true);
      addXp(25);
      markNodeDone(`game:${g.pk}:recap`, l);
      playSound("complete");
      showToast("리캡 스토리 완독! +25 XP", "green");
      bump();
    }
  };

  return (
    <div className="story-wrap">
      <div className="story-meter-card">
        <div className="sm-top">
          <span className="duo-badge purple">📰 리캡 스토리</span>
          <b>이 기사의 표현 {c.n}개 중 {c.k}개({pct}%)를 이미 알아요!</b>
        </div>
        <div className="prog-track">
          <div className="prog-fill" style={{ width: Math.max(5, pct) + "%" }} />
        </div>
        <p>중계와 퀴즈에서 익힌 표현이 실제 기사에서 어떻게 쓰이는지 확인해 보세요. 모르는 말은 눌러 뜻을 볼 수 있어요.</p>
      </div>

      <article className="story-article duo-card">
        <Sent as="h2" text={r.headline} lang={l} sKey={l + "h"} />
        {r.by && <div className="story-by">{r.by}</div>}
        <div className="story-ps">
          {r.ps.map((p, i) => (
            <div className="story-p" key={i}>
              <Sent text={p} lang={l} sKey={l + "p" + i} />
            </div>
          ))}
        </div>

        {r2 && (
          <div className="story-other">
            <span className="duo-badge blue">{LANG[o]} 원문 기사 비교</span>
            <Sent as="h3" text={r2.headline} lang={o} sKey={o + "h"} />
            <div className="story-ps">
              {r2.ps.map((p, i) => (
                <div className="story-p" key={i}>
                  <Sent text={p} lang={o} sKey={o + "p" + i} />
                </div>
              ))}
            </div>
          </div>
        )}

        <div className="story-done-bar">
          <button
            type="button"
            className={"duo-btn lg " + (readDone ? "outline" : "purple")}
            onClick={finishStory}
          >
            {readDone ? "✓ 리캡 스토리 완독 완료!" : "리캡 기사 다 읽었어요 (+25 XP)"}
          </button>
        </div>
      </article>
    </div>
  );
}

/* 경기 실전 스튜디오: 경기 선택 + 인터랙티브 스코어보드 + 이닝별/전체/문형/리캡 전환 */
export default function GameReader({ initialView }) {
  useVersion();
  const [pickerOpen, setPickerOpen] = useState(false);

  useEffect(() => { ensureDate(); }, []);
  useEffect(() => {
    if (initialView) state.readerView = initialView;
  }, [initialView]);

  const g = state.g;
  const l = state.lang;
  const s = state.sched;
  const view = state.readerView || "inning";

  // 현재 포커스할 반 이닝 결정
  let curHalf = null;
  if (g && g.halves.length) {
    curHalf =
      g.halves.find(h => h.key === state.activeHalf) ||
      g.halves.find(h => !state.read.has(h.key)) ||
      g.halves[0];
  }

  const c = g ? counts(l) : { n: 0, k: 0, s: 0 };
  const knownPct = c.n ? Math.round((c.k / c.n) * 100) : 0;

  return (
    <div className="reader-page">
      {/* 상단 경기 헤더 & 빠른 드릴 런처 */}
      <section className="stadium-card">
        <div className="sc-head">
          <div>
            <span className="sc-date">{g ? g.date : state.date} · MLB LIVE</span>
            {g ? (
              <h1>{g.away.name} <span className="sc-score">{g.R.a} : {g.R.h}</span> {g.home.name}</h1>
            ) : (
              <h1>경기 자료를 불러오는 중…</h1>
            )}
          </div>
          <button
            type="button"
            className="sc-pick-btn"
            onClick={() => setPickerOpen(v => !v)}
          >
            {pickerOpen ? "닫기" : "다른 경기"}
          </button>
        </div>

        {/* 접이식 경기 선택기 */}
        <AnimatePresence>
          {pickerOpen && (
            <motion.div
              className="sc-picker"
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: "auto" }}
              exit={{ opacity: 0, height: 0 }}
              transition={tr({ duration: 0.2 })}
            >
              <div className="sc-presets">
                {CURATED_DATES.map(p => (
                  <button
                    key={p.date}
                    type="button"
                    className={"sc-pre" + (state.date === p.date ? " active" : "")}
                    onClick={() => setDate(p.date)}
                  >
                    <b>{p.badge}</b> {p.sub}
                  </button>
                ))}
                <input
                  type="date"
                  className="sc-date-in"
                  value={state.date}
                  onChange={e => setDate(e.target.value)}
                  aria-label="경기 날짜 선택"
                />
              </div>
              <div className="sc-game-list">
                {s.status === "loading" && <span className="sc-note">경기 목록 불러오는 중…</span>}
                {s.status === "empty" && <span className="sc-note">이 날은 경기가 없어요.</span>}
                {s.games.map(item => (
                  <button
                    key={item.pk}
                    type="button"
                    className={"sc-game-pill" + (item.pk === state.pk ? " active" : "")}
                    onClick={() => { loadGame(item.pk); setPickerOpen(false); }}
                  >
                    {item.label} <small>{item.note}</small>
                  </button>
                ))}
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        {/* 인터랙티브 점수판: 칸을 누르면 해당 이닝으로 점프! */}
        {g && g.lines.length > 0 && (
          <div className="sc-board-wrap">
            <table className="sc-board">
              <thead>
                <tr>
                  <th />
                  {g.lines.map(i => <th key={i.n}>{i.n}</th>)}
                  <th className="r">R</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td className="tm">{g.away.abbr}</td>
                  {g.lines.map(i => {
                    const key = i.n + "T";
                    const exists = g.halves.some(h => h.key === key);
                    const rd = state.read.has(key);
                    const active = view === "inning" && curHalf?.key === key;
                    return (
                      <td key={key}>
                        {exists ? (
                          <button
                            type="button"
                            className={"inn-cell" + (rd ? " rd" : "") + (active ? " cur" : "")}
                            onClick={() => setReaderView("inning", key)}
                            title={`${i.n}회초${rd ? " (읽음)" : ""}`}
                          >
                            {i.a ?? 0}
                          </button>
                        ) : <span className="inn-x">-</span>}
                      </td>
                    );
                  })}
                  <td className="r">{g.R.a}</td>
                </tr>
                <tr>
                  <td className="tm">{g.home.abbr}</td>
                  {g.lines.map(i => {
                    const key = i.n + "B";
                    const exists = g.halves.some(h => h.key === key);
                    const rd = state.read.has(key);
                    const active = view === "inning" && curHalf?.key === key;
                    return (
                      <td key={key}>
                        {exists ? (
                          <button
                            type="button"
                            className={"inn-cell" + (rd ? " rd" : "") + (active ? " cur" : "")}
                            onClick={() => setReaderView("inning", key)}
                            title={`${i.n}회말${rd ? " (읽음)" : ""}`}
                          >
                            {i.h ?? 0}
                          </button>
                        ) : <span className="inn-x">x</span>}
                      </td>
                    );
                  })}
                  <td className="r">{g.R.h}</td>
                </tr>
              </tbody>
            </table>
          </div>
        )}

        {/* 경기 내 표현 진도 + 즉시 드릴 버튼 */}
        {g && (
          <div className="sc-foot">
            <div className="sc-meter">
              <div className="sc-m-row">
                <span>이 경기 표현 {c.n}개 중 <b>아는 말 <Num v={c.k} /></b> · <em className="st">공부할 말 <Num v={c.s} /></em></span>
                <b>{knownPct}%</b>
              </div>
              <div className="sc-bar">
                <i className="k" style={{ width: (c.n ? (c.k / c.n) * 100 : 0) + "%" }} />
                <i className="s" style={{ width: (c.n ? (c.s / c.n) * 100 : 0) + "%" }} />
              </div>
            </div>
            <div className="sc-quick-drills">
              <button
                type="button"
                className="duo-btn green sm"
                onClick={() => launchLesson(buildPrepLesson(l, { nodeId: `game:${g.pk}:prep` }))}
              >
                ✨ 워밍업
              </button>
              <button
                type="button"
                className="duo-btn orange sm"
                onClick={() => launchLesson(buildGameQuizLesson(l, { limit: 10, nodeId: `game:${g.pk}:quiz` }))}
              >
                🎯 실전 퀴즈
              </button>
            </div>
          </div>
        )}
      </section>

      {state.msg && (
        <div className="err-banner" role="alert">
          <span>{state.msg.what} ({state.msg.detail}).</span>
          <button type="button" className="duo-btn outline sm" onClick={loadDate}>다시 불러오기</button>
        </div>
      )}

      {/* 서브 뷰 전환 탭 */}
      {g && (
        <div className="reader-tabs" role="tablist">
          <button type="button" role="tab" aria-selected={view === "inning"} className={"rtab" + (view === "inning" ? " active" : "")} onClick={() => setReaderView("inning")}>
            ⚾ 이닝별 읽기
          </button>
          <button type="button" role="tab" aria-selected={view === "all"} className={"rtab" + (view === "all" ? " active" : "")} onClick={() => setReaderView("all")}>
            📜 전체 타석 ({g.plays.length})
          </button>
          <button type="button" role="tab" aria-selected={view === "patterns"} className={"rtab" + (view === "patterns" ? " active" : "")} onClick={() => setReaderView("patterns")}>
            🧩 중계 문형
          </button>
          <button type="button" role="tab" aria-selected={view === "recap"} className={"rtab" + (view === "recap" ? " active" : "")} onClick={() => setReaderView("recap")}>
            📰 리캡 기사
          </button>
        </div>
      )}

      {/* 로딩 스켈레톤 */}
      {!g && !state.msg && (
        <div className="reader-skel">
          {[1, 2, 3, 4].map(i => <div key={i} className="skel-box" style={{ height: 104, marginBottom: 12 }} />)}
        </div>
      )}

      {/* 뷰 1: 집중 이닝별 읽기 (기본 — 압도감 제로!) */}
      {g && view === "inning" && curHalf && (
        <div className="inning-focus">
          {/* 밑줄 범례 */}
          <div className="reader-legend">
            <span><b className="lg-new">파란 점선</b> 아직 안 본 말</span>
            <span><b className="lg-study">주황 밑줄</b> 공부할 말</span>
            <span><b>표시 없음</b> 아는 말</span>
            <span className="lg-tip">모르는 말을 눌러 뜻과 사전 카드를 열어 보세요</span>
          </div>

          {/* 이닝 이동 헤더 */}
          {(() => {
            const hIdx = g.halves.findIndex(h => h.key === curHalf.key);
            const prevH = hIdx > 0 ? g.halves[hIdx - 1] : null;
            const nextH = hIdx < g.halves.length - 1 ? g.halves[hIdx + 1] : null;
            const runs = curHalf.plays.reduce((acc, p) => acc + p.runs, 0);
            return (
              <>
                <div className="inn-nav-bar">
                  <button
                    type="button"
                    className="duo-btn outline sm"
                    disabled={!prevH}
                    onClick={() => prevH && setActiveHalf(prevH.key)}
                  >
                    ← 이전 회
                  </button>
                  <div className="inn-title">
                    <h2>{curHalf.inning}회{curHalf.top ? "초" : "말"}</h2>
                    <span>{(curHalf.top ? g.away : g.home).name} 공격 · {runs ? `${runs}득점` : "무득점"}</span>
                  </div>
                  <button
                    type="button"
                    className="duo-btn outline sm"
                    disabled={!nextH}
                    onClick={() => nextH && setActiveHalf(nextH.key)}
                  >
                    다음 회 →
                  </button>
                </div>

                <div className="play-list">
                  {curHalf.plays.map(p => (
                    <PlayCard key={p.abi} p={p} lang={l} both={state.both} hk={curHalf.key} />
                  ))}
                </div>

                <HalfFooter
                  hk={curHalf.key}
                  lang={l}
                  nextHalf={nextH}
                  onNextHalf={key => { setActiveHalf(key); window.scrollTo({ top: 0, behavior: "smooth" }); }}
                />
              </>
            );
          })()}
        </div>
      )}

      {/* 뷰 2: 전체 이닝 스크롤 보기 */}
      {g && view === "all" && (
        <div className="all-innings">
          <div className="reader-legend">
            <span><b className="lg-new">파란 점선</b> 아직 안 본 말</span>
            <span><b className="lg-study">주황 밑줄</b> 공부할 말</span>
            <span><b>표시 없음</b> 아는 말</span>
          </div>
          {g.halves.map(h => (
            <section className="all-half-sec" key={h.key} id={"h-" + h.key}>
              <div className="all-half-head">
                <h3>{h.inning}회{h.top ? "초" : "말"}</h3>
                <span>{(h.top ? g.away : g.home).name} 공격</span>
                <b>{h.plays.reduce((acc, p) => acc + p.runs, 0) || "무"}득점</b>
              </div>
              <div className="play-list">
                {h.plays.map(p => <PlayCard key={p.abi} p={p} lang={l} both={state.both} hk={h.key} />)}
              </div>
              <HalfFooter hk={h.key} lang={l} />
            </section>
          ))}
        </div>
      )}

      {/* 뷰 3: 이 경기의 문형 */}
      {g && view === "patterns" && (
        <div className="patterns-panel">
          <Patterns lang={l} />
        </div>
      )}

      {/* 뷰 4: 리캡 스토리 기사 */}
      {g && view === "recap" && (
        <RecapStory g={g} lang={l} both={state.both} />
      )}
    </div>
  );
}
