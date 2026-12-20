import { store } from "./state.js";

/* Web Audio API로 합성하는 경쾌한 학습 효과음. 외부 오디오 파일 없이 즉시 반응하며 음소거 설정을 따른다. */
let ctx = null;

function getCtx() {
  if (!store.sound || typeof window === "undefined") return null;
  const AC = window.AudioContext || window.webkitAudioContext;
  if (!AC) return null;
  if (!ctx) {
    try { ctx = new AC(); } catch (e) { return null; }
  }
  if (ctx.state === "suspended") ctx.resume().catch(() => {});
  return ctx;
}

function tone(c, freq, start, dur, type = "sine", gainVal = 0.12) {
  const osc = c.createOscillator();
  const gain = c.createGain();
  osc.type = type;
  osc.frequency.setValueAtTime(freq, start);
  gain.gain.setValueAtTime(0.001, start);
  gain.gain.exponentialRampToValueAtTime(gainVal, start + 0.015);
  gain.gain.exponentialRampToValueAtTime(0.001, start + dur);
  osc.connect(gain);
  gain.connect(c.destination);
  osc.start(start);
  osc.stop(start + dur + 0.02);
}

export function playSound(kind) {
  const c = getCtx();
  if (!c) return;
  const now = c.currentTime;
  if (kind === "tap") {
    tone(c, 520, now, 0.055, "triangle", 0.07);
  } else if (kind === "flip") {
    tone(c, 420, now, 0.06, "sine", 0.07);
    tone(c, 620, now + 0.04, 0.07, "sine", 0.07);
  } else if (kind === "correct") {
    tone(c, 523.25, now, 0.12, "triangle", 0.14);       // C5
    tone(c, 659.25, now + 0.08, 0.14, "triangle", 0.14); // E5
    tone(c, 783.99, now + 0.16, 0.24, "sine", 0.13);     // G5
  } else if (kind === "combo") {
    tone(c, 587.33, now, 0.1, "triangle", 0.14);         // D5
    tone(c, 739.99, now + 0.07, 0.12, "triangle", 0.14); // F#5
    tone(c, 880.0, now + 0.14, 0.16, "triangle", 0.14);  // A5
    tone(c, 1174.66, now + 0.21, 0.28, "sine", 0.12);    // D6
  } else if (kind === "wrong") {
    tone(c, 310, now, 0.14, "triangle", 0.11);
    tone(c, 240, now + 0.11, 0.2, "triangle", 0.1);
  } else if (kind === "complete") {
    const notes = [523.25, 659.25, 783.99, 1046.5];
    notes.forEach((f, i) => tone(c, f, now + i * 0.09, i === 3 ? 0.42 : 0.16, "triangle", 0.14));
  }
}
