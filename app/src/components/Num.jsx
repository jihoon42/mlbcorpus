import { useEffect, useRef } from "react";

/* 숫자 하나. 값이 바뀌면 잠깐 커졌다 돌아온다. 처음 그릴 때는 움직이지 않는다 */
export default function Num({ v }) {
  const first = useRef(true);
  useEffect(() => { first.current = false; }, []);
  return <span key={v} className={first.current ? "num" : "num pop"}>{v}</span>;
}
