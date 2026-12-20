import { useEffect, useState } from "react";
import { motion, AnimatePresence } from "motion/react";
import LEX from "../lib/lexicon.js";
import { store, markKnown, markStudy, addXp, markNodeDone, saveStore, bump } from "../lib/state.js";
import { cover } from "../lib/progress.js";
import { evName } from "../lib/tag.js";
import { closeLesson, setSound } from "../lib/actions.js";
import { playSound } from "../lib/sound.js";
import { tr } from "../lib/motion.js";
import Mascot from "../components/Mascot.jsx";
import WordCard from "../components/WordCard.jsx";
import { IconSound, IconBolt, IconFlame } from "../components/Icons.jsx";
import "../styles/lesson.css";

const PRAISE = ["정답이에요!", "완벽해요!", "나이스 스윙!", "정확히 맞혔어요!", "대단해요!"];

/* 풀스크린 듀오링고 집중 레슨 실행기.
   1문제씩 집중, 콤보·효과음·마스코트 표정 반응, 하단 초록/빨강 피드백 시트,
   오답 시 하트 차단 대신 레슨 끝부분 복습 큐로 자동 재출제! */
export default function LessonRunner({ lesson }) {
  const [queue, setQueue] = useState(() => lesson.qs.map((q, i) => ({ ...q, _uid: i, _retry: false })));
  const [idx, setIdx] = useState(0);
  const [selected, setSelected] = useState(null);      // 객관식 선택 값
  const [built, setBuilt] = useState([]);              // 순서 맞추기 놓인 인덱스 배열
  const [flashOpen, setFlashOpen] = useState(false);   // 워밍업 플래시카드 뜻 공개 여부
  /* 짝 맞추기 상태 */
  const [pairL, setPairL] = useState(null);
  const [pairR, setPairR] = useState(null);
  const [matched, setMatched] = useState(() => new Set());
  const [pairErr, setPairErr] = useState(null);

  const [checked, setChecked] = useState(null);        // null | { ok: bool, msg: string, explain: string, key?: string }
  const [combo, setCombo] = useState(0);
  const [stats, setStats] = useState({ total: 0, right: 0, learned: 0 });
  const [done, setDone] = useState(false);
  const [inspectId, setInspectId] = useState(null);    // 레슨 중 사전 카드 모달

  const q = queue[idx];
  const progress = done ? 100 : Math.round((idx / Math.max(1, queue.length)) * 100);
  const l = lesson.lang;

  // 문항이 바뀔 때마다 로컬 선택 상태 초기화
  const resetStep = () => {
    setSelected(null);
    setBuilt([]);
    setFlashOpen(false);
    setPairL(null);
    setPairR(null);
    setMatched(new Set());
    setPairErr(null);
    setChecked(null);
  };

  // 레슨 완료 처리
  const finishLesson = finalStats => {
    const acc = finalStats.total ? Math.round((finalStats.right / finalStats.total) * 100) : 100;
    const bonus = acc >= 90 ? 5 : 0;
    addXp((lesson.xpReward || 20) + bonus);
    if (lesson.nodeId) markNodeDone(lesson.nodeId, l);
    bump();
    playSound("complete");
    setDone(true);
  };

  const nextStep = () => {
    playSound("tap");
    if (idx + 1 >= queue.length) {
      finishLesson(stats);
    } else {
      setIdx(i => i + 1);
      resetStep();
    }
  };

  // 오답 시 레슨 끝부분에 1회 재출제 큐 추가
  const enqueueRetry = item => {
    if (item._retry) return;
    setQueue(prev => [...prev, { ...item, _uid: `${item._uid}-r`, _retry: true }]);
  };

  // 일반 객관식 & 어순 맞추기 채점
  const handleCheck = () => {
    if (!q || checked) return;

    if (q.type === "order") {
      if (built.length !== q.at.length) return;
      const ok = built.map(i => q.at[i]).join(" ") === q.at.join(" ");
      if (ok) {
        const nextCombo = combo + 1;
        setCombo(nextCombo);
        playSound(nextCombo >= 3 ? "combo" : "correct");
        setStats(s => ({ ...s, total: s.total + 1, right: s.right + 1 }));
        setChecked({ ok: true, msg: nextCombo >= 3 ? `${nextCombo}연속 콤보!` : PRAISE[idx % PRAISE.length], explain: q.explain });
      } else {
        setCombo(0);
        playSound("wrong");
        setStats(s => ({ ...s, total: s.total + 1 }));
        enqueueRetry(q);
        setChecked({ ok: false, msg: "순서를 다시 확인해 보세요", explain: q.explain });
      }
      return;
    }

    if (selected === null) return;
    const ok = selected === q.answer;
    const wasKnown = q.key ? store.known[l].has(q.key) : true;
    if (q.key) {
      if (ok) markKnown(l, q.key);
      else markStudy(l, q.key);
      saveStore();
      bump();
    }

    if (ok) {
      const nextCombo = combo + 1;
      setCombo(nextCombo);
      playSound(nextCombo >= 3 ? "combo" : "correct");
      setStats(s => ({ ...s, total: s.total + 1, right: s.right + 1, learned: s.learned + (!wasKnown ? 1 : 0) }));
      setChecked({
        ok: true,
        msg: nextCombo >= 3 ? `${nextCombo}연속 콤보!` : PRAISE[idx % PRAISE.length],
        explain: q.explain,
        key: q.key,
        alts: q.alts,
      });
    } else {
      setCombo(0);
      playSound("wrong");
      setStats(s => ({ ...s, total: s.total + 1 }));
      enqueueRetry(q);
      setChecked({
        ok: false,
        msg: `정답은 "${q.answer}"예요`,
        explain: q.explain,
        key: q.key,
        alts: q.alts,
      });
    }
  };

  // 워밍업 플래시카드 답하기
  const handleFlashAnswer = known => {
    const wasKnown = store.known[l].has(q.key);
    if (known) {
      markKnown(l, q.key);
      playSound("correct");
      setCombo(c => c + 1);
      setStats(s => ({ ...s, total: s.total + 1, right: s.right + 1, learned: s.learned + (!wasKnown ? 1 : 0) }));
    } else {
      markStudy(l, q.key);
      playSound("tap");
      setCombo(0);
      setStats(s => ({ ...s, total: s.total + 1 }));
      enqueueRetry(q);
    }
    saveStore();
    bump();
    if (idx + 1 >= queue.length) {
      finishLesson({
        total: stats.total + 1,
        right: stats.right + (known ? 1 : 0),
        learned: stats.learned + (known && !wasKnown ? 1 : 0),
      });
    } else {
      setIdx(i => i + 1);
      resetStep();
    }
  };

  // 짝 맞추기(Tap Pairs) 선택
  const tapPair = (side, id) => {
    if (checked || matched.has(id)) return;
    playSound("tap");
    const nextL = side === "L" ? (pairL === id ? null : id) : pairL;
    const nextR = side === "R" ? (pairR === id ? null : id) : pairR;
    setPairL(nextL);
    setPairR(nextR);

    if (nextL && nextR) {
      if (nextL === nextR) {
        const nextMatched = new Set(matched);
        nextMatched.add(nextL);
        setMatched(nextMatched);
        setPairL(null);
        setPairR(null);
        markKnown(l, nextL);
        saveStore();
        bump();
        playSound("correct");

        if (nextMatched.size === q.pairs.length) {
          const nextCombo = combo + 1;
          setCombo(nextCombo);
          setStats(s => ({ ...s, total: s.total + 1, right: s.right + 1, learned: s.learned + 1 }));
          setChecked({
            ok: true,
            msg: "모든 짝을 완벽하게 연결했어요!",
            explain: `${q.pairs.map(p => `${p.word} (${p.ko})`).join(" · ")}`,
          });
        }
      } else {
        setPairErr({ l: nextL, r: nextR });
        playSound("wrong");
        setTimeout(() => {
          setPairErr(null);
          setPairL(null);
          setPairR(null);
        }, 420);
      }
    }
  };

  // 키보드 단축키: 1~4 보기 선택, Enter 확인/계속, Space 플래시카드 뒤집기, Esc 닫기
  useEffect(() => {
    const onKey = e => {
      if (inspectId) {
        if (e.key === "Escape") setInspectId(null);
        return;
      }
      if (done) {
        if (e.key === "Enter") closeLesson();
        return;
      }
      if (!q) return;
      if (e.key === "Enter") {
        if (checked) { e.preventDefault(); nextStep(); }
        else if (q.type === "order" && built.length === q.at.length) { e.preventDefault(); handleCheck(); }
        else if (selected !== null) { e.preventDefault(); handleCheck(); }
      } else if (q.type === "flash") {
        if (e.key === " " && !flashOpen) { e.preventDefault(); playSound("flip"); setFlashOpen(true); }
        else if (e.key === "1") handleFlashAnswer(true);
        else if (e.key === "2" && flashOpen) handleFlashAnswer(false);
      } else if (q.opts && !checked && ["1", "2", "3", "4"].includes(e.key)) {
        const o = q.opts[Number(e.key) - 1];
        if (o !== undefined) { playSound("tap"); setSelected(o); }
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  if (!queue.length) {
    return (
      <div className="lesson-overlay">
        <div className="lesson-empty">
          <Mascot mood="happy" size={120} />
          <h2>이 단계의 표현을 이미 모두 익혔어요!</h2>
          <p>다른 이닝이나 주제로 넘어가 볼까요?</p>
          <button type="button" className="duo-btn green lg" onClick={closeLesson}>경로로 돌아가기</button>
        </div>
      </div>
    );
  }

  /* ---------- 레슨 완료 축하 화면 ---------- */
  if (done) {
    const acc = stats.total ? Math.round((stats.right / stats.total) * 100) : 100;
    const earned = (lesson.xpReward || 20) + (acc >= 90 ? 5 : 0);
    const cv = cover(l);
    return (
      <div className="lesson-overlay">
        <motion.div
          className="lesson-complete"
          initial={{ opacity: 0, scale: 0.94 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={tr({ duration: 0.32 })}
        >
          <div className="confetti-burst" aria-hidden="true">
            {["#58CC02", "#1CB0F6", "#FFC800", "#FF9600", "#CE82FF", "#FF4B4B"].map((c, i) => (
              <motion.i
                key={i}
                style={{ background: c }}
                initial={{ opacity: 0, x: 0, y: 0, scale: 0 }}
                animate={{
                  opacity: [0, 1, 0],
                  x: Math.cos((i / 6) * Math.PI * 2) * 110,
                  y: Math.sin((i / 6) * Math.PI * 2) * 80 - 20,
                  scale: [0.4, 1.3, 0.5],
                }}
                transition={tr({ duration: 0.9, delay: 0.08 * i })}
              />
            ))}
          </div>

          <Mascot mood="cheer" size={148} />
          <h1>레슨 완료!</h1>
          <p className="lc-sub">{lesson.title} 단계를 멋지게 끝냈어요.</p>

          <div className="lc-stats">
            <div className="lc-stat gold">
              <span>획득 XP</span>
              <strong><IconBolt size={20} /> +{earned}</strong>
            </div>
            <div className="lc-stat green">
              <span>정확도</span>
              <strong>{acc}%</strong>
            </div>
            <div className="lc-stat blue">
              <span>새로 아는 말</span>
              <strong>+{stats.learned}개</strong>
            </div>
          </div>

          <div className="lc-cov">
            <div className="lc-cov-head">
              <span>현재 MLB 캡션 이해도</span>
              <b>{cv.cap}%</b>
            </div>
            <div className="prog-track">
              <div className="prog-fill" style={{ width: Math.max(4, cv.cap) + "%" }} />
            </div>
          </div>

          <button type="button" className="duo-btn green lg full" onClick={closeLesson}>
            계속하기
          </button>
        </motion.div>
      </div>
    );
  }

  const mascotMood = checked ? (checked.ok ? (combo >= 3 ? "cheer" : "happy") : "oops") : q._retry ? "thinking" : "idle";
  const canCheck =
    q.type === "order"
      ? built.length === q.at.length
      : q.type === "pairs" || q.type === "flash"
      ? false
      : selected !== null;

  return (
    <div className="lesson-overlay" role="dialog" aria-modal="true" aria-label={lesson.title}>
      {/* 상단 진행 바 헤더 */}
      <header className="ls-top">
        <button type="button" className="ls-exit" onClick={closeLesson} aria-label="레슨 나가기">
          ✕
        </button>
        <div className="prog-track ls-prog">
          <div className="prog-fill" style={{ width: Math.max(6, progress) + "%" }} />
        </div>
        <div className="ls-top-right">
          {combo >= 2 && (
            <motion.span
              key={combo}
              className="ls-combo"
              initial={{ scale: 0.7 }}
              animate={{ scale: 1 }}
              transition={tr({ duration: 0.2 })}
            >
              <IconFlame size={16} /> {combo}연속
            </motion.span>
          )}
          <button
            type="button"
            className="hud-pill sound-btn"
            onClick={() => setSound(!store.sound)}
            aria-label={store.sound ? "효과음 끄기" : "효과음 켜기"}
          >
            <IconSound on={store.sound} size={18} />
          </button>
        </div>
      </header>

      {/* 중앙 문제 본문 */}
      <main className="ls-body">
        <AnimatePresence mode="wait">
          <motion.div
            key={q._uid}
            className="ls-stage"
            initial={{ opacity: 0, x: 24 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -24 }}
            transition={tr({ duration: 0.2 })}
          >
            {/* 상단 배지 + 재도전 표시 */}
            <div className="ls-badges">
              <span className="duo-badge blue">{q.badge}</span>
              {q._retry && <span className="duo-badge orange">🔁 틀린 문제 다시 도전!</span>}
              <span className="ls-step-count">{idx + 1} / {queue.length}</span>
            </div>

            {/* 마스코트 말풍선 */}
            <div className="ls-prompt-row">
              <Mascot mood={mascotMood} size={64} />
              <div className="ls-bubble">
                <h2>{q.prompt}</h2>
              </div>
            </div>

            {/* ---------- 유형 1: 워밍업 플래시카드 ---------- */}
            {q.type === "flash" && (
              <div className="ls-flash-card">
                {q.segs ? (
                  <p className="ls-sent" lang={l}>
                    {q.segs.map((s, i) => (s.key === q.key ? <mark className="ls-mark" key={i}>{s.text}</mark> : s.text))}
                  </p>
                ) : (
                  <p className="ls-big-word" lang={l}>{q.word}</p>
                )}
                {q.hint && <p className="ls-hint">{q.hint}</p>}

                {flashOpen ? (
                  <motion.div
                    className="ls-flash-ans"
                    initial={{ opacity: 0, y: 8 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={tr({ duration: 0.2 })}
                  >
                    <p className="ls-flash-ko">{q.ko}</p>
                    {q.more && <p className="ls-flash-more">{q.more}</p>}
                    {q.base && <p className="ls-flash-base">{q.base}</p>}
                    <div className="ls-flash-btns">
                      <button type="button" className="duo-btn green lg" onClick={() => handleFlashAnswer(true)}>
                        알고 있었어요 (1)
                      </button>
                      <button type="button" className="duo-btn orange lg" onClick={() => handleFlashAnswer(false)}>
                        다시 익힐래요 (2)
                      </button>
                    </div>
                  </motion.div>
                ) : (
                  <div className="ls-flash-btns">
                    <button type="button" className="duo-btn blue lg" onClick={() => { playSound("flip"); setFlashOpen(true); }}>
                      뜻 확인하기 (Space)
                    </button>
                    <button type="button" className="duo-btn outline lg" onClick={() => handleFlashAnswer(true)}>
                      이미 알아요 (1)
                    </button>
                  </div>
                )}
              </div>
            )}

            {/* ---------- 유형 2: 짝 맞추기 (Tap Pairs) ---------- */}
            {q.type === "pairs" && (
              <div className="ls-pairs-grid">
                <div className="ls-pairs-col">
                  {q.left.map(item => {
                    const isDone = matched.has(item.id);
                    const isSel = pairL === item.id;
                    const isErr = pairErr && pairErr.l === item.id;
                    return (
                      <button
                        key={item.id}
                        type="button"
                        lang={l}
                        disabled={isDone}
                        className={"pair-tile" + (isDone ? " matched" : isErr ? " err" : isSel ? " sel" : "")}
                        onClick={() => tapPair("L", item.id)}
                      >
                        {item.text}
                      </button>
                    );
                  })}
                </div>
                <div className="ls-pairs-col">
                  {q.right.map(item => {
                    const isDone = matched.has(item.id);
                    const isSel = pairR === item.id;
                    const isErr = pairErr && pairErr.r === item.id;
                    return (
                      <button
                        key={item.id}
                        type="button"
                        disabled={isDone}
                        className={"pair-tile ko" + (isDone ? " matched" : isErr ? " err" : isSel ? " sel" : "")}
                        onClick={() => tapPair("R", item.id)}
                      >
                        {item.text}
                      </button>
                    );
                  })}
                </div>
              </div>
            )}

            {/* ---------- 유형 3: 실제 기록 문장 어순 조립 ---------- */}
            {q.type === "order" && (
              <div className="ls-order-box">
                <div className="ls-order-cue">
                  <span>타자 <b>{q.at[0]}</b></span>
                  <span>결과 <b>{evName(q.p.type, q.p.event)}</b></span>
                </div>
                <div className={"ls-built-tray" + (checked ? (checked.ok ? " ok" : " no") : "")}>
                  {built.length === 0 ? (
                    <span className="ls-tray-ph">아래 단어 타일을 순서대로 눌러 문장을 완성하세요</span>
                  ) : (
                    built.map(i => (
                      <button
                        key={i}
                        type="button"
                        lang={l}
                        disabled={!!checked}
                        className="word-tile placed"
                        onClick={() => { playSound("tap"); setBuilt(b => b.filter(x => x !== i)); }}
                      >
                        {q.at[i]}
                      </button>
                    ))
                  )}
                </div>
                <div className="ls-tile-pool">
                  {q.order.map(i => {
                    const used = built.includes(i);
                    return (
                      <button
                        key={i}
                        type="button"
                        lang={l}
                        disabled={!!checked || used}
                        className={"word-tile" + (used ? " used" : "")}
                        onClick={() => { playSound("tap"); setBuilt(b => [...b, i]); }}
                      >
                        {q.at[i]}
                      </button>
                    );
                  })}
                </div>
              </div>
            )}

            {/* ---------- 유형 4: 객관식 (뜻/표현/계열/장면/교차언어/문맥빈칸/문맥뜻) ---------- */}
            {q.opts && (
              <div className="ls-choice-wrap">
                {/* 문맥 문장 또는 핵심 단어 카드 */}
                {(q.type === "context_form" || q.type === "context_meaning") && q.o ? (
                  <div className="ls-stimulus">
                    <p className="ls-sent" lang={l}>
                      {q.o.segs.map((x, i) =>
                        i !== q.o.i ? (
                          x.text
                        ) : q.type === "context_form" && !checked ? (
                          <span className="ls-blank" key={i}>{selected || "______"}</span>
                        ) : (
                          <mark className="ls-mark" key={i}>{x.text}</mark>
                        )
                      )}
                    </p>
                    {q.type === "context_form" && <p className="ls-cue-pill">뜻 힌트: <b>{q.cue}</b></p>}
                  </div>
                ) : q.word ? (
                  <div className="ls-stimulus center">
                    <p className="ls-big-word" lang={l}>{q.word}</p>
                    {q.wordKo && <p className="ls-sub-ko">{q.wordKo}</p>}
                    <div className="ls-stim-meta">
                      {q.pos && <span className="duo-badge gray">{q.pos}</span>}
                      {q.hint && <span className="duo-badge orange">{q.hint}</span>}
                    </div>
                  </div>
                ) : (
                  <div className="ls-stimulus center">
                    <p className="ls-big-ko">{q.cue}</p>
                    <div className="ls-stim-meta">
                      {q.pos && <span className="duo-badge gray">{q.pos}</span>}
                      {q.hint && <span className="duo-badge orange">{q.hint}</span>}
                    </div>
                  </div>
                )}

                <div className="ls-opts-grid">
                  {q.opts.map((opt, oIdx) => {
                    const isSel = selected === opt;
                    const isRight = checked && opt === q.answer;
                    const isWrong = checked && isSel && opt !== q.answer;
                    const isForeign = q.type === "reverse" || q.type === "paradigm" || q.type === "cross" || q.type === "context_form";
                    return (
                      <button
                        key={opt}
                        type="button"
                        disabled={!!checked}
                        lang={isForeign ? (q.targetLang || l) : "ko"}
                        className={
                          "choice-tile" +
                          (isForeign ? " foreign" : "") +
                          (isSel && !checked ? " sel" : "") +
                          (isRight ? " right" : "") +
                          (isWrong ? " wrong" : "")
                        }
                        onClick={() => { playSound("tap"); setSelected(opt); }}
                      >
                        <span className="ct-num">{oIdx + 1}</span>
                        <span className="ct-text">{opt}</span>
                      </button>
                    );
                  })}
                </div>
              </div>
            )}
          </motion.div>
        </AnimatePresence>
      </main>

      {/* 하단 확인 / 피드백 드로어 */}
      {q.type !== "flash" && (
        <footer className={"ls-footer" + (checked ? (checked.ok ? " ok" : " no") : "")}>
          <div className="ls-footer-in">
            {checked ? (
              <>
                <div className="ls-fb-copy">
                  <div className="ls-fb-title">
                    <span className="ls-fb-icon">{checked.ok ? "✓" : "!"}</span>
                    <strong>{checked.msg}</strong>
                  </div>
                  <p className="ls-fb-exp">
                    {checked.explain}
                    {checked.alts && checked.alts.length > 0 && (
                      <> · 바꿔 쓸 말: <b lang={l}>{checked.alts.join(", ")}</b></>
                    )}
                  </p>
                </div>
                <div className="ls-fb-acts">
                  {checked.key && LEX[l].units[checked.key] && (
                    <button
                      type="button"
                      className="duo-btn outline sm"
                      onClick={() => setInspectId(l + ":" + checked.key)}
                    >
                      사전 카드
                    </button>
                  )}
                  <button
                    type="button"
                    className={"duo-btn lg " + (checked.ok ? "green" : "red")}
                    onClick={nextStep}
                  >
                    계속하기
                  </button>
                </div>
              </>
            ) : (
              <>
                <button
                  type="button"
                  className="duo-btn outline"
                  onClick={() => {
                    if (q.type === "pairs") {
                      setChecked({ ok: true, msg: "다음 문제로 넘어가요", explain: q.pairs.map(p => `${p.word}: ${p.ko}`).join(" · ") });
                    } else {
                      enqueueRetry(q);
                      setCombo(0);
                      setStats(s => ({ ...s, total: s.total + 1 }));
                      setChecked({ ok: false, msg: q.answer ? `정답은 "${q.answer}"예요` : "정답 문장을 확인하세요", explain: q.explain, key: q.key });
                    }
                  }}
                >
                  건너뛰기
                </button>
                {q.type !== "pairs" && (
                  <button
                    type="button"
                    className="duo-btn green lg"
                    disabled={!canCheck}
                    onClick={handleCheck}
                  >
                    확인하기
                  </button>
                )}
              </>
            )}
          </div>
        </footer>
      )}

      {/* 레슨 중 언어학 사전 카드 팝업 */}
      <AnimatePresence>
        {inspectId && (
          <motion.div
            className="sheet-backdrop center-modal"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={e => { if (e.target === e.currentTarget) setInspectId(null); }}
          >
            <motion.div
              className="sheet-panel"
              initial={{ scale: 0.94, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.94, opacity: 0 }}
              transition={tr({ duration: 0.18 })}
            >
              <WordCard id={inspectId} modal onClose={() => setInspectId(null)} />
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
