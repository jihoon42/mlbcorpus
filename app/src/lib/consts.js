/* 표와 이름. web/app.js의 것을 그대로 옮겼다 */
export const split = id => [id.slice(0, 2), id.slice(3)];
export const narrow = () => matchMedia("(max-width:900px)").matches;
export const CLS = { V: "동사", N: "명사", M: "꾸미는 말" };
export const LANG = { en: "영어", es: "스페인어" };
export const other = l => (l === "en" ? "es" : "en");
export const TIER = { 1: "가장 자주 쓰는 100개에 드는 말", 2: "자주 쓰는 300개에 드는 말", 3: "자주 쓰는 700개에 드는 말", 4: "가끔 쓰는 말" };
export const GAME_STATUS = { "Scheduled": "예정", "Pre-Game": "경기 전", "Warmup": "경기 전", "In Progress": "진행 중", "Postponed": "연기", "Suspended": "중단", "Cancelled": "취소" };
/* 사건의 갈래. 문제의 보기를 고를 때 같은 갈래의 말은 뺀다 */
export const KIND = { single: "bat", double: "bat", triple: "bat", home_run: "bat", sac_fly: "bat", sac_bunt: "bat", walk: "walk", intent_walk: "walk",
  hit_by_pitch: "walk", strikeout: "pitch", strikeout_double_play: "pitch", field_out: "field", force_out: "field",
  grounded_into_double_play: "field", double_play: "field", field_error: "field", fielders_choice: "field", fielders_choice_out: "field" };
/* 사전의 사건 이름에 없는 것들. 타석이 주루 플레이로 끝났을 때 나온다 */
export const EVENT_KO = { stolen_base_2b: "2루 도루", stolen_base_3b: "3루 도루", stolen_base_home: "홈 도루", caught_stealing_3b: "3루 도루 실패", caught_stealing_home: "홈 도루 실패",
  pickoff_2b: "2루 견제사", pickoff_3b: "3루 견제사", pickoff_caught_stealing_2b: "견제에 걸린 2루 도루 실패", pickoff_caught_stealing_3b: "견제에 걸린 3루 도루 실패",
  pickoff_caught_stealing_home: "견제에 걸린 홈 도루 실패", wild_pitch: "폭투", passed_ball: "포일", balk: "보크", other_out: "주루사", runner_double_play: "주루 병살", game_advisory: "경기 알림" };
export const PBF = "allPlays,result,type,event,eventType,description,about,atBatIndex,inning,halfInning,isTopInning";
export const STEPS = [0.25, 0.5, 0.7, 0.8, 0.9, 0.95];
/* 맞대결에서 바로 고르는 선수 다섯 */
export const QUICK = ["660271", "592450", "669373", "673490", "808982"];
/* 맞대결의 동사를 스페인어로 공부할 때 보여 줄 꼴. 스페인어 캡션이 쓰는 말이다 */
export const ES_REL = { "strike out": "poncha a", k: "poncha a", fan: "abanica a", freeze: "congela a", whiff: "abanica a", "punch out": "poncha a", "sit down": "poncha a",
  ring: "poncha a", get: "domina a", retire: "retira a", induce: "domina a", coax: "domina a", "set down": "retira a", nab: "pesca a", "throw out": "saca a",
  catch: "atrapa a", "pick off": "sorprende a", "cut down": "saca a", "gun down": "saca a", nail: "saca a", rob: "le roba a", plate: "remolca a", score: "impulsa a" };
/* 스페인어 입문자를 위한 기초 낱말. 표현 사전은 야구 표현만 담으므로 관사, 전치사, 서수 같은 말은 여기서 푼다 */
export const BASIC_ES = {
  el: "그 (남성 단수 명사 앞)", la: "그 (여성 단수 명사 앞)", los: "그 (남성 복수 명사 앞)", las: "그 (여성 복수 명사 앞)", un: "하나의 (남성)", una: "하나의 (여성)",
  al: "a + el. ~에게, ~쪽으로", del: "de + el. ~의, ~에서", a: "~에게, ~쪽으로. 사람이 목적어일 때도 앞에 붙는다", de: "~의, ~에서", en: "~에서, ~에", con: "~으로, ~와 함께",
  por: "~으로, ~쪽으로", para: "~을 위해, ~쪽으로", entre: "~사이로", sin: "~없이", tras: "~뒤에", ante: "~을 상대로", contra: "~에 맞서", hacia: "~쪽으로",
  hasta: "~까지", desde: "~에서부터", sobre: "~위로", durante: "~동안", y: "그리고", e: "그리고 (i 소리 앞)", o: "또는", pero: "그러나", que: "~하는, ~라는", mientras: "~하는 동안",
  cuando: "~할 때", como: "~로서, ~처럼", si: "만약", su: "그의", sus: "그의 (복수 명사 앞)", se: "동사 앞에 붙어 '스스로 ~되다'", le: "그에게", lo: "그것을", les: "그들에게",
  "más": "더", muy: "매우", no: "아니다", ya: "이미", luego: "그 뒤에", "también": "또한", "después": "뒤에", antes: "앞서", ahora: "이제", "aquí": "여기", "así": "이렇게",
  es: "~이다", fue: "~이었다", son: "~이다 (복수)", era: "~이었다", hay: "~이 있다", ha: "~했다 (완료형을 만든다)", han: "~했다 (복수, 완료형을 만든다)",
  este: "이 (남성)", esta: "이 (여성)", ese: "그 (남성)", esa: "그 (여성)", otro: "다른 (남성)", otra: "다른 (여성)", todo: "모든", todos: "모든 (복수)", cada: "각",
  uno: "하나", dos: "둘", tres: "셋", cuatro: "넷", cinco: "다섯", seis: "여섯", siete: "일곱", ocho: "여덟", nueve: "아홉", diez: "열",
  "1ra": "primera. 첫째 (1회, 1루)", "2da": "segunda. 둘째 (2회, 2루)", "3ra": "tercera. 셋째 (3회, 3루)", "4ta": "cuarta. 넷째", "5ta": "quinta. 다섯째",
  "6ta": "sexta. 여섯째", "7ma": "séptima. 일곱째", "8va": "octava. 여덟째", "9na": "novena. 아홉째", "10ma": "décima. 열째",
  "1ro": "primero. 첫째", "1er": "primer. 첫", "2do": "segundo. 둘째", "3ro": "tercero. 셋째", "3er": "tercer. 셋째", "4to": "cuarto. 넷째", "5to": "quinto. 다섯째",
  "6to": "sexto. 여섯째", "7mo": "séptimo. 일곱째", "8vo": "octavo. 여덟째", "9no": "noveno. 아홉째", "10mo": "décimo. 열째",
};
