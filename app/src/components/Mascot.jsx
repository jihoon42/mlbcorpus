import { motion } from "motion/react";
import { tr } from "../lib/motion.js";

/* Play-by-Word 오리지널 야구 마스코트 ("볼리").
   표정(mood): idle | happy | cheer | oops | thinking | streak | coach
   순수 벡터 SVG라 어떤 해상도에서도 선명하고 정답/오답/스트릭에 즉각 반응한다. */
export default function Mascot({ mood = "idle", size = 84, className = "" }) {
  const bounce =
    mood === "cheer"
      ? { y: [0, -9, 0], rotate: [0, -5, 5, 0] }
      : mood === "happy"
      ? { y: [0, -5, 0], scale: [1, 1.04, 1] }
      : mood === "oops"
      ? { x: [0, -5, 5, -3, 0] }
      : mood === "streak"
      ? { y: [0, -4, 0] }
      : { y: [0, -2.5, 0] };

  const transition =
    mood === "cheer"
      ? tr({ duration: 0.7, repeat: 2, ease: "easeInOut" })
      : mood === "oops"
      ? tr({ duration: 0.42, ease: "easeInOut" })
      : tr({ duration: 2.6, repeat: Infinity, ease: "easeInOut" });

  const capColor = mood === "oops" ? "#FF4B4B" : mood === "streak" ? "#FF9600" : "#58CC02";
  const capDark = mood === "oops" ? "#EA2B2B" : mood === "streak" ? "#DD7A00" : "#46A302";

  return (
    <motion.svg
      width={size}
      height={size}
      viewBox="0 0 120 120"
      fill="none"
      className={className}
      aria-hidden="true"
      animate={bounce}
      transition={transition}
      style={{ flexShrink: 0, overflow: "visible" }}
    >
      {/* 바닥 그림자 */}
      <ellipse cx="60" cy="110" rx="30" ry="6" fill="#E5E5E5" />

      {/* 반짝이 효과 (cheer / streak) */}
      {(mood === "cheer" || mood === "streak") && (
        <g>
          <path d="M16 32 L19 25 L22 32 L29 35 L22 38 L19 45 L16 38 L9 35 Z" fill="#FFC800" />
          <path d="M101 24 L103 19 L105 24 L110 26 L105 28 L103 33 L101 28 L96 26 Z" fill="#1CB0F6" />
          <circle cx="105" cy="54" r="3.5" fill="#FF9600" />
        </g>
      )}

      {/* 야구공 몸체 */}
      <circle cx="60" cy="66" r="38" fill="#FFFFFF" stroke="#1F2937" strokeWidth="4" />
      <path d="M32 82 C42 97, 78 97, 88 82" fill="#F1F5F9" opacity="0.65" />

      {/* 빨간 야구공 실밥 (좌/우) */}
      <path d="M29 45 C36 55, 36 77, 29 87" stroke="#FF4B4B" strokeWidth="3.2" strokeLinecap="round" fill="none" />
      <path d="M28 53 L35 51 M31 62 L38 62 M31 71 L38 71 M28 79 L35 81" stroke="#FF4B4B" strokeWidth="2.4" strokeLinecap="round" />

      <path d="M91 45 C84 55, 84 77, 91 87" stroke="#FF4B4B" strokeWidth="3.2" strokeLinecap="round" fill="none" />
      <path d="M92 53 L85 51 M89 62 L82 62 M89 71 L82 71 M92 79 L85 81" stroke="#FF4B4B" strokeWidth="2.4" strokeLinecap="round" />

      {/* 야구 모자 */}
      <path d="M26 44 C28 21, 92 21, 94 44 Z" fill={capColor} stroke="#1F2937" strokeWidth="3.8" strokeLinejoin="round" />
      <path d="M26 44 C32 39, 88 39, 94 44 L106 48 C100 52, 86 52, 74 49 C60 47, 42 47, 26 46 Z" fill={capDark} stroke="#1F2937" strokeWidth="3.5" strokeLinejoin="round" />
      <circle cx="60" cy="24" r="4.5" fill="#FFC800" stroke="#1F2937" strokeWidth="2.6" />
      {/* 모자 앞 미니 배지 */}
      <rect x="52" y="31" width="16" height="8" rx="4" fill="#FFFFFF" opacity="0.92" />

      {/* 볼터치 */}
      <ellipse cx="42" cy="74" rx="5.5" ry="3.2" fill="#FFB5B5" opacity="0.8" />
      <ellipse cx="78" cy="74" rx="5.5" ry="3.2" fill="#FFB5B5" opacity="0.8" />

      {/* 눈 표정 */}
      {mood === "happy" || mood === "cheer" ? (
        <g stroke="#1F2937" strokeWidth="3.6" strokeLinecap="round" fill="none">
          <path d="M43 65 C45 59, 51 59, 53 65" />
          <path d="M67 65 C69 59, 75 59, 77 65" />
        </g>
      ) : mood === "oops" ? (
        <g stroke="#1F2937" strokeWidth="3.4" strokeLinecap="round">
          <path d="M44 60 L51 67 M51 60 L44 67" />
          <path d="M69 60 L76 67 M76 60 L69 67" />
        </g>
      ) : mood === "thinking" ? (
        <g>
          <circle cx="48" cy="63" r="4.8" fill="#1F2937" />
          <circle cx="49.8" cy="61.2" r="1.7" fill="#FFFFFF" />
          <circle cx="72" cy="61" r="4.8" fill="#1F2937" />
          <circle cx="73.8" cy="59.2" r="1.7" fill="#FFFFFF" />
          <path d="M42 54 L53 55" stroke="#1F2937" strokeWidth="2.8" strokeLinecap="round" />
          <path d="M67 52 L78 50" stroke="#1F2937" strokeWidth="2.8" strokeLinecap="round" />
        </g>
      ) : (
        <g>
          <circle cx="48" cy="64" r="5" fill="#1F2937" />
          <circle cx="49.7" cy="62.2" r="1.8" fill="#FFFFFF" />
          <circle cx="72" cy="64" r="5" fill="#1F2937" />
          <circle cx="73.7" cy="62.2" r="1.8" fill="#FFFFFF" />
        </g>
      )}

      {/* 입 표정 */}
      {mood === "cheer" ? (
        <path d="M49 74 C52 86, 68 86, 71 74 Z" fill="#FF4B4B" stroke="#1F2937" strokeWidth="3.2" strokeLinejoin="round" />
      ) : mood === "happy" || mood === "streak" ? (
        <path d="M51 75 C55 82, 65 82, 69 75" stroke="#1F2937" strokeWidth="3.4" strokeLinecap="round" fill="none" />
      ) : mood === "oops" ? (
        <path d="M53 80 C56 75, 64 75, 67 80" stroke="#1F2937" strokeWidth="3.4" strokeLinecap="round" fill="none" />
      ) : mood === "thinking" ? (
        <circle cx="62" cy="77" r="3.4" fill="#1F2937" />
      ) : (
        <path d="M52 75 C56 80, 64 80, 68 75" stroke="#1F2937" strokeWidth="3.2" strokeLinecap="round" fill="none" />
      )}
    </motion.svg>
  );
}
