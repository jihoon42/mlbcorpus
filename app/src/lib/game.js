import LEX from "./lexicon.js";
import { API } from "./params.js";
import { GAME_STATUS, PBF } from "./consts.js";
import { state, store, bump } from "./state.js";
import { tagged, TAGC } from "./tag.js";

/* 부르는 주소, 인자, 횟수는 예전 화면(web/app.js)과 같다. 날짜 하나에 목록 한 번, 경기 하나에 네 번이다.
   받은 문장은 화면에만 쓰고 어디에도 저장하지 않는다 */
export async function getJSON(path) {
  const r = await fetch(API + path);
  if (!r.ok) throw new Error("HTTP " + r.status);
  return r.json();
}
function fail(what, e) { state.msg = { what, detail: String(e.message || e) }; }

/* ---------- 경기 목록 ---------- */
export async function loadDate() {
  state.sched = { status: "loading", games: [] };
  state.msg = null;
  bump();
  const day = state.date;
  try {
    const d = await getJSON(`/v1/schedule?sportId=1&date=${encodeURIComponent(day)}`);
    if (state.date !== day) return;   // 그사이 다른 날짜를 골랐으면 버린다
    const games = (d.dates || []).flatMap(x => x.games || []);
    if (!games.length) { state.sched = { status: "empty", games: [] }; bump(); return; }
    state.sched = { status: "ok", games: games.map(g => {
      const a = g.teams.away, h = g.teams.home, fin = /Final|Completed|Game Over/.test(g.status.detailedState);
      return { pk: g.gamePk, label: `${a.team.name} ${fin ? `${a.score ?? ""} : ${h.score ?? ""}` : "vs"} ${h.team.name}`, note: fin ? "종료" : GAME_STATUS[g.status.detailedState] || g.status.detailedState };
    }) };
    const first = games.find(g => /Final|Completed/.test(g.status.detailedState));
    if (first) loadGame(first.gamePk); else bump();
  } catch (e) { state.sched = { status: "error", games: [] }; fail("경기 목록을 받지 못했습니다", e); bump(); }
}
/* 읽기 화면에 처음 들어올 때 한 번만 부른다. 첫 화면에서는 부르지 않고, 화면을 오가도 다시 부르지 않는다 */
export function ensureDate() { if (state.sched.status === "idle") loadDate(); }

/* ---------- 경기 하나: 전 타석의 기록 문장(영어, 스페인어), 하이라이트 캡션, 기사 ---------- */
export async function loadGame(pk) {
  state.pk = pk; state.g = null; state.prep = null; state.quiz = null; state.sel = null; state.sheet = false;
  state.gl = {}; state.checked = new Set(); state.looked = {}; state.rv = {};
  state.read = new Set((store.read.find(x => x[0] === pk) || [0, []])[1]);
  state.prepSeen = { en: new Set(), es: new Set() };
  state.base = { en: store.known.en.size, es: store.known.es.size };
  state.msg = null;
  bump();
  try {
    const [feed, pbpEs, cEn, cEs] = await Promise.all([
      getJSON(`/v1.1/game/${pk}/feed/live`),
      getJSON(`/v1/game/${pk}/playByPlay?language=es&fields=${PBF}`).catch(() => ({ allPlays: [] })),
      getJSON(`/v1/game/${pk}/content`),
      getJSON(`/v1/game/${pk}/content?language=es`).catch(() => ({})),
    ]);
    if (state.pk !== pk) return;
    build(feed, pbpEs, cEn, cEs);
    bump();
  } catch (e) { state.pk = null; fail("경기 자료를 받지 못했습니다", e); bump(); }
}
export function addNames(s) { String(s || "").toLowerCase().split(/[\s\-]+/).forEach(x => { x = x.replace(/[.,']/g, ""); if (x.length > 1 && !["de", "la", "del", "los", "las", "van", "von", "jr", "sr", "ii", "iii", "st"].includes(x)) state.nameTok.add(x); }); }
export function paragraphs(body) {   // 리캡 본문은 HTML 일 때도 있고 마크다운일 때도 있다. 글자만 남긴다
  const doc = new DOMParser().parseFromString(body, "text/html");
  doc.querySelectorAll("script,iframe,blockquote,style,figure,video").forEach(n => n.remove());
  doc.body.querySelectorAll("p,div,li,br,h1,h2,h3,h4").forEach(n => n.after("\n\n"));
  const md = t => t.replace(/!\[[^\]]*\]\([^)]*\)/g, "").replace(/\[([^\]]+)\]\((?:[^()]|\([^()]*\))*\)/g, "$1")
    .replace(/(\*\*|__)(.+?)\1/g, "$2").replace(/^\s*#{1,6}\s+/, "").replace(/^\s*[-*]\s+/, "").replace(/\s+/g, " ").trim();
  return doc.body.textContent.split(/\n{2,}/).map(md).filter(t => t && !/^https?:\S+$/.test(t));
}
export function build(feed, pbpEs, cEn, cEs) {
  const gd = feed.gameData, ld = feed.liveData;
  state.nameTok = new Set(); TAGC.clear();
  Object.values(gd.players || {}).forEach(p => [p.fullName, p.useName, p.lastName, p.firstName, p.boxscoreName].forEach(addNames));
  ["away", "home"].forEach(s => { const t = gd.teams[s]; [t.name, t.teamName, t.clubName, t.locationName, t.shortName].forEach(addNames); });
  addNames((gd.venue || {}).name);
  const all = ld.plays.allPlays, byPid = {}, esBy = {};
  all.forEach(p => (p.playEvents || []).forEach(e => { if (e.playId) byPid[e.playId] = p.about.atBatIndex; }));
  (pbpEs.allPlays || []).forEach(p => { esBy[p.atBatIndex ?? (p.about || {}).atBatIndex] = p.result || {}; });
  const items = c => (((c.highlights || {}).highlights || {}).items) || [];
  const esItem = {}; items(cEs).forEach(x => { esItem[x.id] = x; });
  const caps = {};
  items(cEn).forEach(x => {
    const abi = byPid[x.guid];
    if (abi === undefined) return;
    const y = esItem[x.id] || {}, cur = caps[abi];
    const c = { tEn: (x.title || "").trim(), dEn: (x.description || "").trim(), tEs: (y.title || "").trim(), dEs: (y.description || "").trim() };
    if (c.tEs === c.tEn) c.tEs = ""; if (c.dEs === c.dEn) c.dEs = "";
    if (!cur || (!cur.dEn && c.dEn)) caps[abi] = c;
  });
  const team = s => ({ name: gd.teams[s].name, abbr: gd.teams[s].abbreviation });
  const ls = ld.linescore || {};
  const g = { pk: state.pk, away: team("away"), home: team("home"), date: (gd.datetime || {}).officialDate || state.date,
    lines: (ls.innings || []).map(i => ({ n: i.num, a: (i.away || {}).runs, h: (i.home || {}).runs })),
    R: { a: ((ls.teams || {}).away || {}).runs, h: ((ls.teams || {}).home || {}).runs }, plays: [], halves: [], recap: {}, gu: {}, pt: {}, pn: {} };
  let pa = 0, ps = 0, no = 0;
  for (const p of all) {
    const r = p.result || {};
    if (!r.description) continue;
    const es = esBy[p.about.atBatIndex] || {}, a = r.awayScore ?? pa, h = r.homeScore ?? ps;
    const play = { abi: p.about.atBatIndex, no: ++no, inning: p.about.inning, top: p.about.isTopInning, half: p.about.inning + (p.about.isTopInning ? "T" : "B"),
      type: r.eventType, event: r.event, en: r.description, es: es.description || "", cap: caps[p.about.atBatIndex] || {}, away: a, home: h, runs: (a - pa) + (h - ps),
      bid: (p.matchup.batter || {}).id, pid: (p.matchup.pitcher || {}).id };
    g.plays.push(play);
    let hv = g.halves[g.halves.length - 1];
    if (!hv || hv.key !== play.half) { hv = { key: play.half, inning: play.inning, top: play.top, plays: [] }; g.halves.push(hv); }
    hv.plays.push(play);
    pa = a; ps = h;
  }
  if (g.R.a === undefined) { g.R.a = pa; g.R.h = ps; }
  for (const [lang, c] of [["en", cEn], ["es", cEs]]) {
    const r = (((c.editorial || {}).recap || {}).mlb) || {};
    if (r.body) g.recap[lang] = { headline: r.headline || "", by: (r.contributors || []).map(x => x.name).join(", "), ps: paragraphs(r.body) };
  }
  state.g = g;
}
export const capText = (p, l) => (l === "en" ? p.cap.dEn || p.cap.tEn : p.cap.dEs || p.cap.tEs) || "";
export function gameUnits(l) {   // 이 경기의 기록 문장과 캡션에 나오는 표현: 횟수, 나온 자리, 예문
  const g = state.g, U = LEX[l].units;
  if (g.gu[l]) return g.gu[l];
  const m = new Map();
  for (const p of g.plays) for (const [kind, text] of [["기록 문장", p[l]], ["캡션", capText(p, l)]]) {
    if (!text) continue;
    const segs = tagged(text, l);
    segs.forEach((s, i) => { if (!s.key) return; const e = m.get(s.key) || { n: 0, occ: [] }; e.n++; e.occ.push({ p, kind, text, segs, i }); m.set(s.key, e); });
  }
  // 예문과 문제는 그 말이 주로 쓰이는 사건의 타석에서 고른다. 한국어 뜻이 그 쓰임을 기준으로 적혀 있어서다 (slam 은 홈런 장면의 뜻으로 풀었는데 '담장에 부딪히다'로도 쓰인다)
  for (const [k, e] of m) { const ev = U[k].ev.map(x => x[0]); e.fit = ev.length ? e.occ.filter(o => ev.includes(o.p.type)) : e.occ; e.ex = (e.fit[0] || e.occ[0]).text; }
  return (g.gu[l] = m);
}
