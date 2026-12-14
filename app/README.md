# Play-by-Word (React로 옮기는 중)

`web/`의 화면을 React로 옮기는 중인 새 앱이다. 예전 화면(`web/index.html`)은 그대로 두었다. 사전은 `../web/lexicon.json`을 그 자리에서 읽고, 문장은 MLB Stats API에서 그때그때 받아 화면에만 쓴다.

## 여는 법

1. 이 폴더에서 `npm install`을 한 번 실행한다.
2. `npm run dev`를 실행하고 터미널에 나오는 주소(기본 `http://localhost:5173`)를 브라우저로 연다.
3. 묶은 결과를 보려면 `npm run build` 뒤에 `npm run preview`를 실행한다.
