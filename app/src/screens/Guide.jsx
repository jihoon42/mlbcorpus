import LEX from "../lib/lexicon.js";
import { FOUR, THREE, ONE_SENTENCE } from "../lib/home.js";
import { go } from "../lib/route.js";
import FlipCard from "../components/FlipCard.jsx";
import Mascot from "../components/Mascot.jsx";
import "../styles/guide.css";

/* 언어학 노트 (Guide):
   홍익대 불문과 〈언어의미와정보〉 졸업 프로젝트의 언어학적 배경(소쉬르 계열·통합·지시 3축,
   4개의 반전 표현 카드, 실제 코퍼스 규모)을 깔끔한 학습 가이드 형태로 정리했다. */
export default function Guide() {
  return (
    <div className="guide-page">
      <section className="guide-hero">
        <div className="gh-copy">
          <span className="duo-badge green">홍익대 〈언어의미와정보〉</span>
          <h1>왜 사전만 봐선 야구 중계가 안 읽힐까요?</h1>
          <p>{ONE_SENTENCE}</p>
        </div>
        <Mascot mood="coach" size={96} />
      </section>

      {/* 1. 4개의 반전 표현 플립 카드 */}
      <section className="guide-sec">
        <div className="gs-head">
          <span className="duo-badge orange">직접 뒤집어 보세요</span>
          <h2>아는 단어인데도 사전을 다시 찾게 되는 4가지 말</h2>
          <p>카드를 누르거나 마우스를 올리면 사전의 뜻과 실제 MLB 경기 글에서의 쓰임을 비교할 수 있어요.</p>
        </div>
        <ul className="guide-four">
          {FOUR.map(w => (
            <li key={w.key}>
              <FlipCard w={w} />
            </li>
          ))}
        </ul>
      </section>

      {/* 2. 말의 쓰임을 나누는 세 가지 축 */}
      <section className="guide-sec">
        <div className="gs-head">
          <span className="duo-badge blue">언어학적 설계 원리</span>
          <h2>사전 카드가 보여 주는 '쓰임'의 세 가지 축</h2>
          <p>사전 카드에서 볼 수 있는 모든 관계와 막대는 실제 코퍼스 네트워크 분석 결과입니다.</p>
        </div>
        <ul className="guide-three">
          {THREE.map(t => (
            <li key={t.n} className="duo-card gt-card">
              <div className="gt-img-wrap">
                <img src={t.img} alt="" width="1200" height="800" loading="lazy" />
              </div>
              <div className="gt-body">
                <div className="gt-top">
                  <span className="gt-num">{t.n}</span>
                  <span className="duo-badge gray">{t.tag}</span>
                </div>
                <h3>{t.name}</h3>
                <p>{t.ask}</p>
              </div>
            </li>
          ))}
        </ul>
      </section>

      {/* 3. 코퍼스 데이터 규모 & 저작권 안내 */}
      <section className="guide-stats duo-card">
        <div className="gst-head">
          <h3>데이터 규모와 실시간 구조</h3>
          <span className="duo-badge green">2019–2026 MLB 코퍼스</span>
        </div>
        <div className="gst-grid">
          <div>
            <strong>135만+</strong>
            <span>분석한 공식 타석 문장</span>
          </div>
          <div>
            <strong>18만+</strong>
            <span>분석한 하이라이트 캡션</span>
          </div>
          <div>
            <strong>{LEX.meta.n_en.toLocaleString()}</strong>
            <span>영어 야구 표현 사전</span>
          </div>
          <div>
            <strong>{LEX.meta.n_es.toLocaleString()}</strong>
            <span>스페인어 야구 표현 사전</span>
          </div>
        </div>
        <p className="gst-note">
          저작권 원칙에 따라 경기 문장 원문은 저장소에 두지 않고 열 때마다 MLB Stats API에서 실시간으로 받아 화면에만 표시합니다.
          학습 기록은 현재 브라우저에만 안전하게 저장됩니다.
        </p>
        <div className="gst-cta">
          <button type="button" className="duo-btn green" onClick={() => go("learn")}>
            학습 경로로 돌아가기
          </button>
          <button type="button" className="duo-btn outline" onClick={() => go("words")}>
            전체 표현 사전 탐색하기
          </button>
        </div>
      </section>
    </div>
  );
}
