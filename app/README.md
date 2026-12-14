# Play-by-Word (React로 옮기는 중)

`web/`의 화면을 React로 옮기는 중인 새 앱이다. 예전 화면(`web/index.html`)은 그대로 두었다. 사전은 `../web/lexicon.json`을 그 자리에서 읽고, 문장은 MLB Stats API에서 그때그때 받아 화면에만 쓴다.

## 여는 법

1. 이 폴더에서 `npm install`을 한 번 실행한다.
2. `npm run dev`를 실행하고 터미널에 나오는 주소(기본 `http://localhost:5173`)를 브라우저로 연다.
3. 묶은 결과를 보려면 `npm run build` 뒤에 `npm run preview`를 실행한다.

## 옮긴 것

첫 화면, 읽기, 사전 카드, 기사, 예습, 문제, 맞대결을 옮겼다. 어디까지 옮겼는지는 `src/lib/screens.js`에 적고, 첫 화면의 점검표와 탭이 그것을 읽는다.

- `src/lib/`: `web/app.js`의 계산을 옮긴 것이다. 경기 불러오기(`game.js`), 문장에서 표현 찾기(`tag.js`), 공부 기록(`state.js`), 카드에 들어갈 내용(`card.js`), 진도(`progress.js`), 누르는 일(`actions.js`), 기사의 표현 세기(`recap.js`), 예습할 말 고르기(`prep.js`), 문형 찾기(`patterns.js`), 문제 만들기(`quiz.js`), 맞대결(`rel.js`). 맞대결 자료는 `../web/relations.js`를 그 자리에서 읽되 맞대결 화면을 처음 열 때만 읽는다(묶을 때는 따로 묶인다). 화면을 직접 고치지 않고 `bump()`로 바뀌었다고 알리면 컴포넌트가 다시 그린다.
- `src/screens/`, `src/components/`: 화면이다. 경기를 여는 화면들은 `Game.jsx`가 틀(경기 고르기, 경기 머리, 탭, 사전 카드)을 그리고 가운데만 바꾼다. 움직임은 `motion`으로 붙였고, 움직임을 줄이라는 설정은 `src/lib/motion.js`가 따른다.
- `src/styles/`: 색과 글꼴은 `tokens.css`에 변수로 있다. 나중에 옮긴 화면의 모양(`recap.css`, `prep.css`, `quiz.css`, `rel.css`)은 그 화면이 불러온다.
- `tools/compare.py`: 예전 화면과 새 화면을 같은 경기로 열어 문장, 표현의 표시, 카드, 부르는 주소가 같은지 견준다. MLB Stats API를 부르니 필요할 때만 돌린다. 쓰는 법은 파일 머리에 있다.

공부 기록은 localStorage의 `pbw3`에 둔다(예전 화면은 `pbw2`). 주소에 붙이는 `?date=`, `?lang=`, `?both=`, `?tab=`, `?api=`, `?player=`, `?rel=`은 예전 화면과 같다.
