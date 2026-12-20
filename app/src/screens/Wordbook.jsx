import { useMemo, useState } from "react";
import LEX from "../lib/lexicon.js";
import { CLS } from "../lib/consts.js";
import { state, store, statusOf } from "../lib/state.js";
import { shortKo } from "../lib/tag.js";
import { select, launchLesson } from "../lib/actions.js";
import { buildReviewLesson } from "../lib/lesson.js";
import { useVersion } from "../lib/hooks.js";
import Mascot from "../components/Mascot.jsx";
import "../styles/wordbook.css";

const DOMAINS = [
  { id: "all", label: "전체" },
  { id: "bat", label: "⚾ 타격·득점" },
  { id: "pitch", label: "🔥 투구·마무리" },
  { id: "field", label: "🧤 수비" },
  { id: "run", label: "🏃 주루·판정" },
  { id: "off", label: "📋 기록 문장" },
];

const STATUS_TABS = [
  { id: "all", label: "전체" },
  { id: "study", label: "공부할 말" },
  { id: "known", label: "아는 말" },
  { id: "new", label: "미학습" },
];

/* 내 단어장 & 1,052개 MLB 코퍼스 표현 사전 */
export default function Wordbook() {
  useVersion();
  const [query, setQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const [domainFilter, setDomainFilter] = useState("all");
  const [limit, setLimit] = useState(48);

  const l = state.lang;
  const U = LEX[l].units;
  const studyCount = store.study[l].size;
  const knownCount = store.known[l].size;

  const allEntries = useMemo(() => {
    return Object.entries(U)
      .sort((a, b) => (b[1].f + b[1].fo) - (a[1].f + a[1].fo));
  }, [U]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return allEntries.filter(([k, u]) => {
      if (domainFilter !== "all" && u.g !== domainFilter) return false;
      const st = statusOf(l, k);
      if (statusFilter !== "all" && st !== statusFilter) return false;
      if (!q) return true;
      const inWord = u.u.toLowerCase().includes(q) || (u.fm || []).some(f => f.toLowerCase().includes(q));
      const inKo = (u.ko || "").toLowerCase().includes(q);
      return inWord || inKo;
    });
  }, [allEntries, domainFilter, statusFilter, query, l, store.known[l].size, store.study[l].size]);

  const visible = filtered.slice(0, limit);

  return (
    <div className="wb-page">
      {/* 상단 약점 복습 히어로 배너 */}
      <section className="wb-hero">
        <div className="wb-hero-left">
          <Mascot mood={studyCount > 0 ? "thinking" : "happy"} size={74} />
          <div>
            <span className="duo-badge orange">내 단어장 · {l === "en" ? "영어" : "스페인어"}</span>
            <h1>표현 사전 & 약점 복습</h1>
            <p>
              아는 말 <b>{knownCount}개</b> · 공부할 말 <b>{studyCount}개</b> · 전체 코퍼스 {allEntries.length.toLocaleString()}표현
            </p>
          </div>
        </div>
        <button
          type="button"
          className="duo-btn orange"
          onClick={() => launchLesson(buildReviewLesson(l))}
        >
          {studyCount > 0 ? `공부할 말 복습 (${studyCount})` : "핵심 표현 빠른 복습"}
        </button>
      </section>

      {/* 검색 & 필터 바 */}
      <div className="wb-controls">
        <div className="wb-search-wrap">
          <span className="wb-search-ico" aria-hidden="true">🔍</span>
          <input
            type="search"
            className="wb-search"
            value={query}
            onChange={e => { setQuery(e.target.value); setLimit(48); }}
            placeholder={l === "en" ? "영어 표현 또는 한국어 뜻 검색 (예: fan, 삼진, lace)" : "스페인어 표현 또는 한국어 뜻 검색 (예: ponchar, 삼진)"}
          />
        </div>

        <div className="wb-filter-row">
          <div className="wb-pills">
            {STATUS_TABS.map(t => (
              <button
                key={t.id}
                type="button"
                className={"wb-pill" + (statusFilter === t.id ? " active" : "")}
                onClick={() => { setStatusFilter(t.id); setLimit(48); }}
              >
                {t.label}
                {t.id === "study" && <small>{studyCount}</small>}
                {t.id === "known" && <small>{knownCount}</small>}
              </button>
            ))}
          </div>
        </div>

        <div className="wb-domains">
          {DOMAINS.map(d => (
            <button
              key={d.id}
              type="button"
              className={"wb-dom" + (domainFilter === d.id ? " active" : "")}
              onClick={() => { setDomainFilter(d.id); setLimit(48); }}
            >
              {d.label}
            </button>
          ))}
        </div>
      </div>

      {/* 검색 결과 카운트 */}
      <div className="wb-meta">
        <span>표현 <b>{filtered.length.toLocaleString()}개</b>를 찾았어요. 카드를 누르면 계열·통합·Statcast 사전 카드가 열립니다.</span>
      </div>

      {/* 단어 카드 그리드 */}
      {visible.length === 0 ? (
        <div className="duo-card wb-empty">
          <p>조건에 맞는 표현이 없어요. 검색어나 필터를 바꿔 보세요.</p>
        </div>
      ) : (
        <div className="wb-grid">
          {visible.map(([k, u]) => {
            const id = l + ":" + k;
            const st = statusOf(l, k);
            const selected = state.sel === id;
            return (
              <button
                key={k}
                type="button"
                className={"wb-item " + st + (selected ? " sel" : "")}
                onClick={() => select(id, true)}
              >
                <div className="wbi-top">
                  <strong lang={l}>{u.fm[0] || u.u}</strong>
                  <span className={"wbi-dot " + st} title={st === "known" ? "아는 말" : st === "study" ? "공부할 말" : "미학습"} />
                </div>
                <p className="wbi-ko">{u.ko ? shortKo(u.ko, false) : "쓰이는 장면만 등록됨"}</p>
                <div className="wbi-foot">
                  <span>{CLS[u.c] || ""}</span>
                  <span>{LEX.groups[u.g] || ""}</span>
                  <span className="wbi-tier">T{u.t}</span>
                </div>
              </button>
            );
          })}
        </div>
      )}

      {visible.length < filtered.length && (
        <div className="wb-more">
          <button type="button" className="duo-btn outline" onClick={() => setLimit(n => n + 48)}>
            표현 더 보기 ({filtered.length - visible.length}개 남음)
          </button>
        </div>
      )}
    </div>
  );
}
