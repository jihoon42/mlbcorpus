/* 첫 화면의 글과 그림. 글은 발표 자료에서 옮겼고(gemini-deck/copy.md의 03 dict, 08 three, 25 again, docs/talk-1214/notes.md 1절),
   숫자와 낱말의 꼴은 사전에서 읽는다. 여기서 숫자를 적지 않는다 */
import LEX from "./lexicon.js";
import dictLayout from "../assets/img/dict-layout.png";
import dictFans from "../assets/img/dict-fans.png";
import dictSwipes from "../assets/img/dict-swipes.png";
import dictLaces from "../assets/img/dict-laces.png";
import againLayout from "../assets/img/again-layout.png";
import againFans from "../assets/img/again-fans.png";
import againSwipes from "../assets/img/again-swipes.png";
import againLaces from "../assets/img/again-laces.png";
import three1 from "../assets/img/three-1.png";
import three2 from "../assets/img/three-2.png";
import three3 from "../assets/img/three-3.png";

const U = LEX.en.units, pct = p => Math.round(p * 100);

export const ONE_SENTENCE = "사전을 찾아도 원문이 안 읽히는 까닭이 ‘뜻’이 아니라 ‘쓰임’에 있다고 보고, 말의 쓰임을 네트워크로 뽑아 사전에 채워 넣어 실제 경기 글을 읽을 수 있게 했습니다.";

/* 그날의 네 말. dict는 사전의 뜻, wrong은 그 뜻으로 잘못 읽은 말, use는 야구 글에서의 쓰임이다.
   num은 뒷면의 숫자 한 줄이고 사전의 칸에서 만든다. 칸이 없으면 줄을 비운다 */
const FOUR_SRC = [
  { key: "lay out|V", dict: "펼쳐 놓다, 배치하다", wrong: "바우어스가 레이아웃을 했다?", use: "몸을 던지다", front: dictLayout, back: againLayout,
    num: u => (u.ev[0] ? `${u.ev[0][0] === "field_out" ? "야수가 잡아낸 아웃" : LEX.events[u.ev[0][0]]} ${pct(u.ev[0][1])}%` : "") },
  { key: "fan|V", dict: "팬, 부채", wrong: "미시오로스키의 팬들?", use: "삼진으로 돌려세우다", front: dictFans, back: againFans,
    num: u => (u.ev[0] ? `${LEX.events[u.ev[0][0]]} ${pct(u.ev[0][1])}%` : "") },
  { key: "swipe|V", dict: "밀다, 긁다", wrong: "2루를 스와이프했다?", use: "베이스를 훔치다", front: dictSwipes, back: againSwipes,
    num: u => { const k = u.co.find(x => x.startsWith("steal|")); return k ? `${U[k].u}과 같이 쓰는 말` : ""; } },
  { key: "lace|V", dict: "끈, 레이스", wrong: "2루타에 끈을 맸다?", use: "날카로운 라인드라이브를 치다", front: dictLaces, back: againLaces,
    num: u => (u.num && u.num.double ? `${LEX.events.double} 평균 시속 ${u.num.double[1]}마일` : "") },
];
export const FOUR = FOUR_SRC.filter(w => U[w.key]).map(w => ({ ...w, word: U[w.key].fm[0] || U[w.key].u, num: w.num(U[w.key]) }));

/* 쓰임 세 가지 */
export const THREE = [
  { n: 1, name: "바꿔 쓸 말", ask: "이 말 대신 무슨 말을 쓰나", tag: "계열 관계", img: three1 },
  { n: 2, name: "같이 쓰는 말", ask: "무슨 말과 함께 다니나", tag: "통합 관계", img: three2 },
  { n: 3, name: "쓰이는 장면", ask: "어떤 장면에서 쓰나", tag: "말이 가리키는 것", img: three3 },
];
