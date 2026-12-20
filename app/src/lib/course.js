import LEX from "./lexicon.js";
import { state, isNodeDone } from "./state.js";

/* 추천 2026 실제 MLB 경기 날짜 프리셋 (문장은 저장하지 않고 공식 날짜만 제공) */
export const CURATED_DATES = [
  { date: "2026-10-28", badge: "WS 5차전", label: "월드시리즈 5차전", sub: "2026.10.28" },
  { date: "2026-10-23", badge: "WS 1차전", label: "월드시리즈 1차전", sub: "2026.10.23" },
  { date: "2026-10-15", badge: "CS", label: "챔피언십 시리즈", sub: "2026.10.15" },
  { date: "2026-09-27", badge: "최종일", label: "정규시즌 최종일", sub: "2026.09.27" },
  { date: "2026-09-17", badge: "정규시즌", label: "LAD @ CIN 경기", sub: "2026.09.17" },
];

/* 도메인별 표현 목록 (한국어 뜻이 있고 빈도 높은 순) */
function glossedByGroup(lang, groups) {
  const U = LEX[lang].units;
  const set = new Set(groups);
  return Object.entries(U)
    .filter(([, v]) => v.ko && set.has(v.g) && v.fm && v.fm.length > 0)
    .sort((a, b) => (b[1].f + b[1].fo) - (a[1].f + a[1].fo))
    .map(([k]) => k);
}

function topTier1Mixed(lang) {
  const U = LEX[lang].units;
  return Object.entries(U)
    .filter(([, v]) => v.ko && v.t === 1 && v.fm && v.fm.length > 0)
    .sort((a, b) => b[1].f - a[1].f)
    .slice(0, 24)
    .map(([k]) => k);
}

function sliceStage(pool, start, count) {
  if (pool.length <= start) return pool.slice(0, Math.min(count, pool.length));
  return pool.slice(start, start + count);
}

/* ---------- 1. 야구 주제별 기초 코스 (lexicon.json 기반, 오프라인 즉시 실행) ---------- */
export function buildTopicPath(lang) {
  const bat = glossedByGroup(lang, ["bat"]);
  const pitch = glossedByGroup(lang, ["pitch"]);
  const field = glossedByGroup(lang, ["field"]);
  const run = glossedByGroup(lang, ["run"]);
  const offEtc = glossedByGroup(lang, ["off", "etc"]);
  const top100 = topTier1Mixed(lang);

  const units = [
    {
      id: "topic-bat",
      unitNum: 1,
      title: "타격과 득점",
      subtitle: "안타·홈런·타구 강도와 득점 핵심 표현",
      color: "green",
      badge: "BAT",
      nodes: [
        { id: "topic:bat:1", title: "타격 필수 동사", sub: "가장 자주 나오는 타격 표현", kind: "topic", icon: "bat", focus: "core", keys: sliceStage(bat, 0, 8), xp: 20 },
        { id: "topic:bat:2", title: "장타와 타구 묘사", sub: "홈런·2루타·라인드라이브", kind: "topic", icon: "spark", focus: "core", keys: sliceStage(bat, 8, 8), xp: 20 },
        { id: "topic:bat:3", title: "득점과 클러치 표현", sub: "역전·결승타·타점 장면", kind: "topic", icon: "star", focus: "mixed", keys: sliceStage(bat, 16, 8), xp: 25 },
        { id: "topic:bat:4", title: "타격 바꿔 쓸 말 마스터", sub: "계열관계·뉘앙스 집중 드릴", kind: "topic", icon: "trophy", focus: "paradigm", keys: sliceStage(bat, 0, 28), xp: 30 },
      ],
    },
    {
      id: "topic-pitch",
      unitNum: 2,
      title: "투구와 삼진",
      subtitle: "삼진·구종·마무리 투수의 언어",
      color: "blue",
      badge: "PITCH",
      nodes: [
        { id: "topic:pitch:1", title: "삼진과 아웃 기초", sub: "fans·whiffs·punches out", kind: "topic", icon: "pitch", focus: "core", keys: sliceStage(pitch, 0, 8), xp: 20 },
        { id: "topic:pitch:2", title: "구종과 제구 표현", sub: "패스트볼·변화구·스트라이크존", kind: "topic", icon: "target", focus: "core", keys: sliceStage(pitch, 8, 8), xp: 20 },
        { id: "topic:pitch:3", title: "위기 탈출과 불펜", sub: "무실점·세이브·이닝 마무리", kind: "topic", icon: "flame", focus: "mixed", keys: sliceStage(pitch, 16, 8), xp: 25 },
        { id: "topic:pitch:4", title: "투구 바꿔 쓸 말 마스터", sub: "삼진 동의어 계열관계 드릴", kind: "topic", icon: "trophy", focus: "paradigm", keys: sliceStage(pitch, 0, 28), xp: 30 },
      ],
    },
    {
      id: "topic-field",
      unitNum: 3,
      title: "수비와 송구",
      subtitle: "다이빙 캐치·송구·병살타의 수비 어휘",
      color: "orange",
      badge: "FIELD",
      nodes: [
        { id: "topic:field:1", title: "수비 포지션과 아웃", sub: "내야·외야 수비 기본 표현", kind: "topic", icon: "glove", focus: "core", keys: sliceStage(field, 0, 8), xp: 20 },
        { id: "topic:field:2", title: "호수비와 레이아웃", sub: "몸을 던지는 캐치와 송구", kind: "topic", icon: "spark", focus: "mixed", keys: sliceStage(field, 8, 8), xp: 25 },
        { id: "topic:field:3", title: "병살과 실책 마스터", sub: "수비 장면·계열관계 드릴", kind: "topic", icon: "trophy", focus: "paradigm", keys: sliceStage(field, 0, 24), xp: 30 },
      ],
    },
    {
      id: "topic-run",
      unitNum: 4,
      title: "주루와 판정",
      subtitle: "도루·진루·심판 콜과 볼카운트",
      color: "purple",
      badge: "RUN",
      nodes: [
        { id: "topic:run:1", title: "도루와 베이스 러닝", sub: "swipes·steals·진루 표현", kind: "topic", icon: "shoe", focus: "core", keys: sliceStage(run, 0, 8), xp: 20 },
        { id: "topic:run:2", title: "볼넷과 심판 판정", sub: "카운트·출루·견제 표현", kind: "topic", icon: "target", focus: "mixed", keys: sliceStage(run, 8, 8), xp: 25 },
        { id: "topic:run:3", title: "주루 종합 체크포인트", sub: "주루 표현 총정리 드릴", kind: "topic", icon: "trophy", focus: "mixed", keys: sliceStage(run, 0, 18), xp: 30 },
      ],
    },
    {
      id: "topic-master",
      unitNum: 5,
      title: "기록 문장과 핵심 100선",
      subtitle: "공식 플레이 기록과 최빈도 야구 표현 총정리",
      color: "gold",
      badge: "PRO",
      nodes: [
        { id: "topic:off:1", title: "공식 기록·경기 용어", sub: "이닝·선발·기록 문장 표현", kind: "topic", icon: "book", focus: "core", keys: sliceStage(offEtc, 0, 10), xp: 25 },
        { id: "topic:top:1", title: "MLB 최빈도 핵심 챌린지", sub: "실제 캡션 커버리지 급상승 드릴", kind: "topic", icon: "crown", focus: "mixed", keys: top100, xp: 35 },
      ],
    },
  ];

  // 완료 여부와 현재 추천 노드(active) 계산 — 단, 듀오링고보다 유연하게 모든 노드를 자유롭게 클릭 가능하되 다음 목표 노드에 '시작!' 말풍선 표시
  let foundCurrent = false;
  for (const unit of units) {
    for (const node of unit.nodes) {
      node.done = isNodeDone(node.id, lang);
      if (!node.done && !foundCurrent) {
        node.current = true;
        foundCurrent = true;
      } else {
        node.current = false;
      }
    }
  }
  if (!foundCurrent && units[0]?.nodes[0]) units[0].nodes[0].current = true;
  return units;
}

/* ---------- 2. 오늘의 실제 MLB 경기 코스 (선택한 1경기 → 5유닛 S자 학습 경로) ---------- */
export function buildGamePath(g, lang) {
  if (!g || !g.plays.length) return [];
  const pk = g.pk;

  // 이닝 번호별로 반 이닝(초/말)을 묶는다 (1회 -> 1T, 1B)
  const byInning = new Map();
  for (const h of g.halves) {
    const arr = byInning.get(h.inning) || [];
    arr.push(h);
    byInning.set(h.inning, arr);
  }
  const inningNums = [...byInning.keys()].sort((a, b) => a - b);

  const inningNode = inn => {
    const halves = byInning.get(inn) || [];
    const totalPlays = halves.reduce((s, h) => s + h.plays.length, 0);
    const totalRuns = halves.reduce((s, h) => s + h.plays.reduce((rs, p) => rs + p.runs, 0), 0);
    const allRead = halves.length > 0 && halves.every(h => state.read.has(h.key));
    const someRead = halves.some(h => state.read.has(h.key));
    const firstUnread = halves.find(h => !state.read.has(h.key)) || halves[0];
    return {
      id: `game:${pk}:inn:${inn}`,
      title: `${inn}회 중계 읽기`,
      sub: `${totalPlays}타석${totalRuns ? ` · ${totalRuns}득점` : " · 무득점"}`,
      kind: "inning",
      icon: totalRuns ? "fire" : "read",
      halfKey: firstUnread.key,
      inning: inn,
      halves,
      done: allRead,
      partial: !allRead && someRead,
      xp: 15,
    };
  };

  const early = inningNums.filter(n => n <= 3).map(inningNode);
  const mid = inningNums.filter(n => n >= 4 && n <= 6).map(inningNode);
  const late = inningNums.filter(n => n >= 7).map(inningNode);

  const units = [
    {
      id: "game-u1",
      unitNum: 1,
      title: "경기 전 워밍업",
      subtitle: "이 경기에 자주 나오는 낯선 말과 문장 틀 미리 익히기",
      color: "green",
      badge: "PRE-GAME",
      nodes: [
        {
          id: `game:${pk}:prep`,
          title: "핵심 표현 워밍업",
          sub: "낯선 표현 10개 플래시 스프린트",
          kind: "prep",
          icon: "spark",
          done: isNodeDone(`game:${pk}:prep`, lang),
          xp: 20,
        },
        {
          id: `game:${pk}:patterns`,
          title: "중계 문형 살펴보기",
          sub: "이 경기 기록 문장의 반복 틀 익히기",
          kind: "patterns",
          icon: "book",
          done: isNodeDone(`game:${pk}:patterns`, lang),
          xp: 15,
        },
      ],
    },
  ];

  if (early.length) {
    units.push({
      id: "game-u2",
      unitNum: 2,
      title: "초반전 실전 읽기 (1~3회)",
      subtitle: "실제 타석 기록과 하이라이트 캡션을 누르며 읽기",
      color: "blue",
      badge: "1-3 INN",
      nodes: early,
    });
  }

  if (mid.length) {
    units.push({
      id: "game-u3",
      unitNum: 3,
      title: "중반전과 중간 체크 (4~6회)",
      subtitle: "경기 중반 승부처 읽기 + 5문제 빠른 복습",
      color: "teal",
      badge: "4-6 INN",
      nodes: [
        ...mid,
        {
          id: `game:${pk}:midquiz`,
          title: "중반 체크포인트 퀴즈",
          sub: "지금까지 나온 표현 5문제 확인",
          kind: "midquiz",
          icon: "target",
          done: isNodeDone(`game:${pk}:midquiz`, lang),
          xp: 25,
        },
      ],
    });
  }

  if (late.length) {
    units.push({
      id: "game-u4",
      unitNum: 4,
      title: "후반전과 실전 드릴 (7~9회+)",
      subtitle: "클러치 이닝 완독 후 이 경기 문장으로 10문제 도전",
      color: "orange",
      badge: "7-9 INN",
      nodes: [
        ...late,
        {
          id: `game:${pk}:quiz`,
          title: "경기 총정리 실전 드릴",
          sub: "빈칸·뜻·어순 조립·짝 맞추기 종합",
          kind: "quiz",
          icon: "trophy",
          done: isNodeDone(`game:${pk}:quiz`, lang),
          xp: 35,
        },
      ],
    });
  }

  units.push({
    id: "game-u5",
    unitNum: 5,
    title: "경기 후 리캡 스토리",
    subtitle: "MLB.com 공식 기사에서 익힌 표현 다시 만나기",
    color: "purple",
    badge: "STORY",
    nodes: [
      {
        id: `game:${pk}:recap`,
        title: "공식 리캡 기사 읽기",
        sub: g.recap[lang] ? "익힌 표현 이해율 확인하기" : "이 경기의 기사 확인",
        kind: "recap",
        icon: "crown",
        done: isNodeDone(`game:${pk}:recap`, lang),
        xp: 25,
      },
    ],
  });

  let foundCurrent = false;
  for (const unit of units) {
    for (const node of unit.nodes) {
      if (!node.done && !foundCurrent) {
        node.current = true;
        foundCurrent = true;
      } else {
        node.current = false;
      }
    }
  }
  if (!foundCurrent && units[0]?.nodes[0]) units[0].nodes[0].current = true;
  return units;
}
