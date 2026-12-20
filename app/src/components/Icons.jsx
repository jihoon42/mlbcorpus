/* 듀오링고 감성의 두툼하고 경쾌한 컬러 벡터 아이콘 모음 */
export function IconBaseball({ size = 28 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" fill="none" aria-hidden="true">
      <circle cx="16" cy="16" r="13.5" fill="#fff" stroke="#58CC02" strokeWidth="3" />
      <path d="M8.5 7.5 C12.5 12, 12.5 20, 8.5 24.5" stroke="#FF4B4B" strokeWidth="2.4" strokeLinecap="round" />
      <path d="M23.5 7.5 C19.5 12, 19.5 20, 23.5 24.5" stroke="#FF4B4B" strokeWidth="2.4" strokeLinecap="round" />
    </svg>
  );
}

export function IconLearn({ size = 26, active }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" fill="none" aria-hidden="true">
      <rect x="4" y="13" width="24" height="14" rx="4" fill={active ? "#58CC02" : "#A5E86A"} stroke="#3E8E00" strokeWidth="2.2" />
      <path d="M3 14 L16 5 L29 14" fill="#FF9600" stroke="#C26200" strokeWidth="2.2" strokeLinejoin="round" />
      <rect x="13" y="18" width="6" height="9" rx="2" fill="#FFF7D1" stroke="#3E8E00" strokeWidth="1.8" />
    </svg>
  );
}

export function IconGames({ size = 26, active }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" fill="none" aria-hidden="true">
      <rect x="4" y="6" width="24" height="20" rx="5" fill={active ? "#1CB0F6" : "#8EDBFF"} stroke="#0F7BB8" strokeWidth="2.2" />
      <path d="M4 13 H28" stroke="#0F7BB8" strokeWidth="2" />
      <circle cx="10.5" cy="19.5" r="2.5" fill="#fff" />
      <rect x="16" y="17.5" width="7.5" height="4" rx="2" fill="#FFC800" />
    </svg>
  );
}

export function IconWords({ size = 26, active }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" fill="none" aria-hidden="true">
      <rect x="6" y="5" width="20" height="22" rx="4" fill={active ? "#FF9600" : "#FFC86B"} stroke="#C26200" strokeWidth="2.2" />
      <path d="M11 11 H21 M11 16 H21 M11 21 H17" stroke="#fff" strokeWidth="2.5" strokeLinecap="round" />
    </svg>
  );
}

export function IconMatchups({ size = 26, active }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" fill="none" aria-hidden="true">
      <circle cx="8.5" cy="16" r="4.5" fill={active ? "#CE82FF" : "#DFB4FF"} stroke="#7B35BF" strokeWidth="2.2" />
      <circle cx="23.5" cy="10" r="4" fill="#FFC800" stroke="#A16F00" strokeWidth="2.2" />
      <circle cx="23.5" cy="22" r="4" fill="#1CB0F6" stroke="#0F7BB8" strokeWidth="2.2" />
      <path d="M13 14.5 L19.5 11.5 M13 17.5 L19.5 20.5" stroke="#7B35BF" strokeWidth="2.4" strokeLinecap="round" />
    </svg>
  );
}

export function IconGuide({ size = 26, active }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" fill="none" aria-hidden="true">
      <circle cx="16" cy="16" r="11.5" fill={active ? "#FFC800" : "#FFE47A"} stroke="#A16F00" strokeWidth="2.2" />
      <circle cx="16" cy="11" r="1.8" fill="#A16F00" />
      <path d="M16 15.5 V22" stroke="#A16F00" strokeWidth="2.8" strokeLinecap="round" />
    </svg>
  );
}

export function IconFlame({ size = 20 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path d="M12.7 2.5 C12.7 2.5 18 7 18 13 C18 16.9 15.3 20 12 20 C8.7 20 6 16.9 6 13 C6 10.6 7.2 8.5 8.6 7.1 C8.6 9 9.7 10 10.4 10 C10 7.4 11.3 4.3 12.7 2.5 Z" fill="#FF9600" stroke="#DD7A00" strokeWidth="1.6" strokeLinejoin="round" />
      <path d="M12 12.2 C13.5 13.7 14.2 15 14.2 16.3 C14.2 17.7 13.2 18.8 12 18.8 C10.8 18.8 9.8 17.7 9.8 16.3 C9.8 15 10.5 13.7 12 12.2 Z" fill="#FFC800" />
    </svg>
  );
}

export function IconBolt({ size = 20 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path d="M13.5 2 L5 13.5 H11.5 L10.5 22 L19 10.5 H12.5 L13.5 2 Z" fill="#FFC800" stroke="#C78A00" strokeWidth="1.6" strokeLinejoin="round" />
    </svg>
  );
}

export function IconSound({ on = true, size = 19 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.3" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5" fill="currentColor" opacity="0.16" />
      <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5" />
      {on ? (
        <>
          <path d="M15.5 8.5 C16.8 9.8 16.8 14.2 15.5 15.5" />
          <path d="M18.8 5.8 C21.2 8.2 21.2 15.8 18.8 18.2" />
        </>
      ) : (
        <path d="M16 9 L22 15 M22 9 L16 15" />
      )}
    </svg>
  );
}

export function FlagIcon({ lang = "en", size = 22 }) {
  if (lang === "es") {
    return (
      <svg width={size} height={Math.round(size * 0.72)} viewBox="0 0 28 20" fill="none" aria-hidden="true" style={{ borderRadius: 4, flexShrink: 0, border: "1px solid rgba(0,0,0,0.12)" }}>
        <rect width="28" height="20" fill="#AA151B" />
        <rect y="5" width="28" height="10" fill="#F1BF00" />
      </svg>
    );
  }
  return (
    <svg width={size} height={Math.round(size * 0.72)} viewBox="0 0 28 20" fill="none" aria-hidden="true" style={{ borderRadius: 4, flexShrink: 0, border: "1px solid rgba(0,0,0,0.12)" }}>
      <rect width="28" height="20" fill="#FFFFFF" />
      <rect y="0" width="28" height="2.8" fill="#D92D20" />
      <rect y="5.6" width="28" height="2.8" fill="#D92D20" />
      <rect y="11.2" width="28" height="2.8" fill="#D92D20" />
      <rect y="16.8" width="28" height="3.2" fill="#D92D20" />
      <rect width="13" height="11.2" fill="#1D4ED8" />
      <circle cx="3.5" cy="3.5" r="1" fill="#fff" /><circle cx="7" cy="3.5" r="1" fill="#fff" /><circle cx="10.2" cy="3.5" r="1" fill="#fff" />
      <circle cx="5.2" cy="6.2" r="1" fill="#fff" /><circle cx="8.6" cy="6.2" r="1" fill="#fff" />
      <circle cx="3.5" cy="8.8" r="1" fill="#fff" /><circle cx="7" cy="8.8" r="1" fill="#fff" /><circle cx="10.2" cy="8.8" r="1" fill="#fff" />
    </svg>
  );
}

/* S자 경로 스테이지 노드 내부 아이콘 */
export function NodeIcon({ kind = "star", size = 30 }) {
  const s = { width: size, height: size, viewBox: "0 0 32 32", fill: "none", "aria-hidden": true };
  if (kind === "check") {
    return (
      <svg {...s}>
        <path d="M7 16.5 L13.2 22.5 L25 10" stroke="currentColor" strokeWidth="4.2" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    );
  }
  if (kind === "trophy") {
    return (
      <svg {...s}>
        <path d="M10 7 H22 V14 C22 17.5 19.3 20 16 20 C12.7 20 10 17.5 10 14 V7 Z" fill="currentColor" opacity="0.95" />
        <path d="M10 9 H6.5 C6.5 13 8 15 10.5 15 M22 9 H25.5 C25.5 13 24 15 21.5 15" stroke="currentColor" strokeWidth="2.8" strokeLinecap="round" />
        <path d="M16 20 V25 M11.5 25 H20.5" stroke="currentColor" strokeWidth="3.2" strokeLinecap="round" />
      </svg>
    );
  }
  if (kind === "crown") {
    return (
      <svg {...s}>
        <path d="M5 23 L7.5 10 L13 15 L16 8 L19 15 L24.5 10 L27 23 Z" fill="currentColor" stroke="currentColor" strokeWidth="2" strokeLinejoin="round" />
      </svg>
    );
  }
  if (kind === "book" || kind === "read") {
    return (
      <svg {...s}>
        <path d="M6 8 C10 8 13.5 9 16 11 C18.5 9 22 8 26 8 V23 C22 23 18.5 24 16 26 C13.5 24 10 23 6 23 Z" fill="currentColor" opacity="0.22" stroke="currentColor" strokeWidth="2.8" strokeLinejoin="round" />
        <path d="M16 11 V26" stroke="currentColor" strokeWidth="2.5" />
      </svg>
    );
  }
  if (kind === "spark" || kind === "fire" || kind === "flame") {
    return (
      <svg {...s}>
        <path d="M16 5 L18.8 12.8 L26.5 15.5 L18.8 18.2 L16 26 L13.2 18.2 L5.5 15.5 L13.2 12.8 Z" fill="currentColor" />
      </svg>
    );
  }
  if (kind === "target" || kind === "pitch") {
    return (
      <svg {...s}>
        <circle cx="16" cy="16" r="10" stroke="currentColor" strokeWidth="2.8" />
        <circle cx="16" cy="16" r="5.5" stroke="currentColor" strokeWidth="2.5" />
        <circle cx="16" cy="16" r="2.2" fill="currentColor" />
      </svg>
    );
  }
  if (kind === "bat" || kind === "glove" || kind === "shoe") {
    return (
      <svg {...s}>
        <circle cx="16" cy="16" r="10.5" stroke="currentColor" strokeWidth="2.8" />
        <path d="M10.5 9.5 C13.8 13.2 13.8 18.8 10.5 22.5 M21.5 9.5 C18.2 13.2 18.2 18.8 21.5 22.5" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" />
      </svg>
    );
  }
  return (
    <svg {...s}>
      <path d="M16 5 L19.4 12 L27 13 L21.4 18.2 L22.8 25.8 L16 22.2 L9.2 25.8 L10.6 18.2 L5 13 L12.6 12 Z" fill="currentColor" />
    </svg>
  );
}
