import { useRef } from "react";

/* 숫자 하나. 값이 바뀌면 잠깐 커졌다 돌아온다. 처음 그릴 때와 값이 그대로일 때는 움직이지 않는다 */
export default function Num({ v }) {
  const first = useRef(v), moved = useRef(false);
  if (v !== first.current) moved.current = true;   // 한 번이라도 바뀐 뒤로는 바뀔 때마다 key가 바뀌어 다시 튄다
  return <span key={v} className={moved.current ? "num pop" : "num"}>{v}</span>;
}
