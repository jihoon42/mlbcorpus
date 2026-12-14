/* 옮긴 화면의 점검표. 화면을 옮기면 여기의 done을 고친다. 첫 화면과 남은 화면의 안내가 같이 읽는다.
   한 줄 설명은 발표 자료(24번 장)와 web/README.md에서 옮겼다 */
export const SCREENS = [
  { id: "read", name: "읽기", note: "1회초부터 마지막 타석까지. 모르는 말만 누른다", done: false },
  { id: "card", name: "사전 카드", note: "뜻, 쓰이는 장면, 바꿔 쓸 말과 같이 쓰는 말", done: false },
  { id: "prep", name: "예습", note: "그 경기에 나올 낯선 말 열 개", done: false },
  { id: "quiz", name: "문제", note: "그 경기 문장으로 열 문제", done: false },
  { id: "recap", name: "기사", note: "익힌 말을 다시 만난다", done: false },
  { id: "rel", name: "맞대결", note: "캡션에서 선수와 선수를 동사로 잇는다", done: false },
];
export const OLD_SCREEN = "지금은 예전 화면(web/index.html)에서 됩니다.";
