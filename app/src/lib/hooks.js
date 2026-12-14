import { useSyncExternalStore } from "react";
import { subscribe, version } from "./state.js";

/* useVersion은 상태가 바뀔 때마다 다시 그린다. useSnap은 고른 값(글자나 숫자)이 바뀔 때만 다시 그린다.
   읽기 화면에는 표현이 천 개쯤 있어서, 표현 하나하나는 useSnap으로 제 상태만 본다 */
export const useVersion = () => useSyncExternalStore(subscribe, version);
export const useSnap = get => useSyncExternalStore(subscribe, get);
