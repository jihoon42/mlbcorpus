import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

/* 사전은 ../web/lexicon.json을 그 자리에서 읽는다. 옮기거나 복사하지 않는다.
   그래서 개발 서버가 app/ 바깥(저장소 뿌리)의 파일을 읽을 수 있게 server.fs.allow에 ".."를 넣는다.
   base를 "./"로 두어 묶은 결과(dist/)를 어느 폴더에 두어도 열리게 한다. 화면 전환은 주소의 hash로 한다. */
export default defineConfig({
  plugins: [react()],
  base: "./",
  server: { fs: { allow: [".."] } },
  build: { chunkSizeWarningLimit: 1200 },   // 사전(620KB)이 한 묶음에 같이 들어간다
});
