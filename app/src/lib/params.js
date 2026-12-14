/* 주소 뒤에 붙이는 말. 예전 화면과 같다: ?date=, ?lang=, ?both=, ?tab=, ?api=
   ?api=는 API 주소를 바꾼다. 받아 둔 응답을 돌려주는 임시 서버로 점검할 때 쓴다 */
export const P = new URLSearchParams(location.search);
export const API = P.get("api") || "https://statsapi.mlb.com/api";
