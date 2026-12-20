import { motion } from "motion/react";
import LEX from "../lib/lexicon.js";
import { CLS, LANG, TIER, split, other } from "../lib/consts.js";
import { statusOf } from "../lib/state.js";
import { evName, fullKo, hint } from "../lib/tag.js";
import { nameOf, baseLine } from "../lib/card.js";
import { select, closeCard, mark } from "../lib/actions.js";
import { tr } from "../lib/motion.js";
import "../styles/card.css";

const ST_LABEL = { known: "아는 말", study: "공부할 말", new: "아직 안 본 말" };

function buildRichCard(id) {
  const [l, key] = split(id);
  const u = LEX[l]?.units?.[key];
  if (!u) return null;
  const o = other(l);
  const st = statusOf(l, key);
  const chip = (ll, k, extra = "") => {
    const x = LEX[ll]?.units?.[k];
    return x ? { id: ll + ":" + k, lang: ll, text: x.fm[0] || x.u, extra } : null;
  };
  const evs = (u.ev || []).map(([e, p]) => ({ name: evName(e), pct: Math.round(p * 100) }));
  const sg = x => (x > 0 ? "+" : "") + x;
  const statcast = !u.num
    ? []
    : Object.entries(u.num).map(([e, [n, sp, an, di, dsp, dan, ddi]]) => ({
        event: evName(e),
        n,
        sp,
        an,
        di,
        dsp: sg(dsp),
        dan: sg(dan),
        ddi: sg(ddi),
      }));
  const e0 = u.ev[0] && u.ev[0][0];
  const seen = new Set([(u.fm[0] || u.u).toLowerCase()]);
  const once = k => {
    const x = LEX[l].units[k];
    const t = x && (x.fm[0] || x.u).toLowerCase();
    if (!x || seen.has(t)) return false;
    seen.add(t);
    return true;
  };
  const alt = (u.alt || []).filter(once).slice(0, 6).map(k => {
    const x = LEX[l].units[k];
    return chip(l, k, x.num && x.num[e0] ? `${x.num[e0][3]}ft` : "");
  });
  const co = (u.co || []).filter(once).slice(0, 6).map(k => chip(l, k));
  const xs = [...(u.x || [])].sort((a, b) => b[1] - a[1]).slice(0, 4).map(([k, p]) => chip(o, k, `${Math.round(p * 100)}%`)).filter(Boolean);

  return {
    id, l, o, st,
    name: nameOf(l, u),
    center: u.fm[0] || u.u,
    lang: LANG[l],
    cls: CLS[u.c] || "",
    group: u.g ? LEX.groups[u.g] || "" : "",
    tier: TIER[u.t] || "",
    ko: u.ko ? fullKo(u.ko) : "",
    hint: hint(u),
    base: baseLine(l, u),
    f: u.f,
    fo: u.fo,
    evs,
    statcast,
    alt,
    co,
    xs,
  };
}

function ChipBtn({ c, kind }) {
  return (
    <button
      type="button"
      className={"wc-chip" + (kind ? " " + kind : "")}
      lang={c.lang}
      onClick={() => select(c.id, true)}
    >
      <span>{c.text}</span>
      {c.extra && <small>{c.extra}</small>}
    </button>
  );
}

/* 업그레이드된 언어학 사전 카드:
   한국어 뜻 · 쓰이는 장면(지시) · 말의 자리(계열/통합 십자) · Statcast 타구 수치 · EN↔ES 병렬 대응 */
export default function WordCard({ id, onClose, modal = false }) {
  const d = buildRichCard(id);
  if (!d) return null;
  const close = onClose || closeCard;

  return (
    <motion.div
      key={d.id}
      className={"word-card" + (modal ? " is-modal" : "")}
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={tr({ duration: 0.22 })}
    >
      <div className="wc-head">
        <div>
          <div className="wc-tags">
            <span className="duo-badge blue">{d.lang}</span>
            {d.cls && <span className="duo-badge gray">{d.cls}</span>}
            {d.group && <span className="duo-badge gray">{d.group}</span>}
            <span className={"duo-badge " + (d.st === "known" ? "green" : d.st === "study" ? "orange" : "gray")}>
              {ST_LABEL[d.st]}
            </span>
          </div>
          <h2 className="wc-word" lang={d.l}>{d.name}</h2>
        </div>
        <button type="button" className="wc-close" onClick={close} aria-label="사전 카드 닫기">
          ✕
        </button>
      </div>

      <div className="wc-meaning-box">
        <p className="wc-ko">{d.ko || <span className="wc-muted">{d.hint}</span>}</p>
        {d.base && <p className="wc-base">{d.base}</p>}
        <p className="wc-freq">
          {d.tier} · 캡션 {d.f.toLocaleString()}회{d.fo ? ` · 기록 문장 ${d.fo.toLocaleString()}회` : ""}
        </p>
      </div>

      {/* 상태 전환 버튼 */}
      <div className="wc-marks">
        <button
          type="button"
          className={"duo-btn sm " + (d.st === "known" ? "green" : "outline")}
          onClick={() => mark(d.id, "known")}
        >
          ✓ 아는 말
        </button>
        <button
          type="button"
          className={"duo-btn sm " + (d.st === "study" ? "orange" : "outline")}
          onClick={() => mark(d.id, "study")}
        >
          ★ 공부할 말
        </button>
      </div>

      {/* 1. 지시 대상: 쓰이는 장면 */}
      {d.evs.length > 0 && (
        <div className="wc-sec">
          <h4>쓰이는 장면 (지시 대상)</h4>
          <div className="wc-bars">
            {d.evs.map(e => (
              <div className="wc-bar-row" key={e.name}>
                <span className="wc-bar-lbl">{e.name}</span>
                <span className="wc-bar-track">
                  <motion.i
                    initial={{ width: 0 }}
                    animate={{ width: e.pct + "%" }}
                    transition={tr({ duration: 0.35 })}
                  />
                </span>
                <b>{e.pct}%</b>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 2. 소쉬르 말의 자리: 계열(세로) + 통합(가로) */}
      {(d.alt.length > 0 || d.co.length > 0) && (
        <div className="wc-sec">
          <h4>말의 자리 (계열 · 통합 관계)</h4>
          <div className={"wc-cross" + (d.alt.length ? "" : " flat")}>
            {d.alt.length > 0 && (
              <div className="wc-up">{d.alt.slice(0, 3).map(c => <ChipBtn key={c.id} c={c} kind="v" />)}</div>
            )}
            <div className="wc-lf">{d.co.slice(0, 3).map(c => <ChipBtn key={c.id} c={c} kind="h" />)}</div>
            <div className="wc-center" lang={d.l}>{d.center}</div>
            <div className="wc-rt">{d.co.slice(3, 6).map(c => <ChipBtn key={c.id} c={c} kind="h" />)}</div>
            {d.alt.length > 3 && (
              <div className="wc-dn">{d.alt.slice(3, 6).map(c => <ChipBtn key={c.id} c={c} kind="v" />)}</div>
            )}
          </div>
          <div className="wc-ax-legend">
            {d.alt.length > 0 && <span><i className="dot-v" />세로: 같은 장면에 바꿔 쓸 말</span>}
            {d.co.length > 0 && <span><i className="dot-h" />가로: 한 문장에 같이 쓰는 말</span>}
          </div>
        </div>
      )}

      {/* 3. 영어 ↔ 스페인어 대응 */}
      {d.xs.length > 0 && (
        <div className="wc-sec">
          <h4>{d.o === "es" ? "스페인어 중계 대응" : "영어 중계 대응"}</h4>
          <div className="wc-chip-row">
            {d.xs.map(c => <ChipBtn key={c.id} c={c} kind="x" />)}
          </div>
        </div>
      )}

      {/* 4. Statcast 실제 타구 뉘앙스 */}
      {d.statcast.length > 0 && (
        <div className="wc-sec">
          <h4>Statcast 실제 타구 뉘앙스</h4>
          <div className="wc-stat-list">
            {d.statcast.map(s => (
              <div className="wc-stat-card" key={s.event}>
                <div className="wc-stat-head">
                  <b>{s.event}</b>
                  <span>{s.n.toLocaleString()}개 타구 평균</span>
                </div>
                <div className="wc-stat-grid">
                  <div>
                    <small>타구속도</small>
                    <strong>{s.sp} mph</strong>
                    <em className={s.dsp.startsWith("+") ? "pos" : "neg"}>{s.dsp}</em>
                  </div>
                  <div>
                    <small>발사각</small>
                    <strong>{s.an}°</strong>
                    <em className={s.dan.startsWith("+") ? "pos" : "neg"}>{s.dan}°</em>
                  </div>
                  <div>
                    <small>비거리</small>
                    <strong>{s.di} ft</strong>
                    <em className={s.ddi.startsWith("+") ? "pos" : "neg"}>{s.ddi}ft</em>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </motion.div>
  );
}
