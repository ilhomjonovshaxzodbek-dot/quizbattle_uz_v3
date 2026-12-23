// Fasllar: sanaga qarab avtomatik (yoki admin paneldan majburiy) almashadi. Emojisiz, faqat CSS/SVG.
import type React from "react";
import { useConfig } from "./AppConfig";
import type { AppLang } from "./i18n";

export type Season = "winter" | "spring" | "summer" | "autumn" | "none";

export function seasonByDate(d: Date = new Date()): Exclude<Season, "none"> {
  const m = d.getMonth() + 1; // 1..12
  if (m === 12 || m <= 2) return "winter";
  if (m <= 5) return "spring";
  if (m <= 8) return "summer";
  return "autumn";
}

export function resolveSeason(mode: string | undefined, d: Date = new Date()): Season {
  if (mode === "winter" || mode === "spring" || mode === "summer" || mode === "autumn" || mode === "none") return mode;
  return seasonByDate(d); // "auto" yoki noma'lum qiymat
}

export function useSeason(): Season {
  const cfg = useConfig();
  return resolveSeason(cfg?.settings.season_mode);
}

type L = Record<AppLang, string>;
export const SEASON_TEXT: Record<Exclude<Season, "none">, { banner: L; tag: L }> = {
  winter: {
    banner: { uz: "Qishki Aqllar Jangi", ru: "Зимний турнир", en: "Winter Quiz Battle", ko: "윈터 퀴즈 배틀" },
    tag: { uz: "Qishki mavsum", ru: "Зимний сезон", en: "Winter season", ko: "윈터 시즌" },
  },
  spring: {
    banner: { uz: "Bahorgi Aqllar Jangi", ru: "Весенний турнир", en: "Spring Quiz Battle", ko: "스프링 퀴즈 배틀" },
    tag: { uz: "Bahor mavsumi", ru: "Весенний сезон", en: "Spring season", ko: "스프링 시즌" },
  },
  summer: {
    banner: { uz: "Yozgi Aqllar Jangi", ru: "Летний турнир", en: "Summer Quiz Battle", ko: "서머 퀴즈 배틀" },
    tag: { uz: "Yoz mavsumi", ru: "Летний сезон", en: "Summer season", ko: "서머 시즌" },
  },
  autumn: {
    banner: { uz: "Kuzgi Aqllar Jangi", ru: "Осенний турнир", en: "Autumn Quiz Battle", ko: "어텀 퀴즈 배틀" },
    tag: { uz: "Kuz mavsumi", ru: "Осенний сезон", en: "Autumn season", ko: "어텀 시즌" },
  },
};

export function seasonText(season: Season, kind: "banner" | "tag", lang: AppLang): string {
  const s: Exclude<Season, "none"> = season === "none" ? "winter" : season;
  const m = SEASON_TEXT[s][kind];
  return m[lang] ?? m.uz;
}

/** Faslga mos kichik SVG belgi (rangi currentColor / faslning rangi). */
export function SeasonIcon({ season, size = 28 }: { season: Season; size?: number }) {
  const common = { width: size, height: size, viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: 1.8, strokeLinecap: "round" as const, strokeLinejoin: "round" as const, "aria-hidden": true };
  switch (season === "none" ? "winter" : season) {
    case "spring":
      return (
        <svg {...common}>
          <circle cx="12" cy="12" r="2.2" />
          {[0, 72, 144, 216, 288].map((a) => (
            <ellipse key={a} cx="12" cy="6" rx="2.6" ry="3.6" transform={`rotate(${a} 12 12)`} />
          ))}
        </svg>
      );
    case "summer":
      return (
        <svg {...common}>
          <circle cx="12" cy="12" r="4.2" />
          {[0, 45, 90, 135, 180, 225, 270, 315].map((a) => (
            <line key={a} x1="12" y1="2.5" x2="12" y2="5" transform={`rotate(${a} 12 12)`} />
          ))}
        </svg>
      );
    case "autumn":
      return (
        <svg {...common}>
          <path d="M5 19c0-8 5-14 14-14 0 9-6 14-14 14Z" />
          <path d="M5 19 14 10" />
        </svg>
      );
    default:
      return (
        <svg {...common}>
          <line x1="12" y1="2.5" x2="12" y2="21.5" />
          <line x1="3.8" y1="7.2" x2="20.2" y2="16.8" />
          <line x1="3.8" y1="16.8" x2="20.2" y2="7.2" />
          <path d="M9.5 4.5 12 7l2.5-2.5M9.5 19.5 12 17l2.5 2.5" />
        </svg>
      );
  }
}

export function SeasonSticker({ season, variant = "float", size = "lg" }: { season: Season; variant?: "float" | "pulse" | "spin" | "pop"; size?: "sm" | "md" | "lg" }) {
  const anim = { float: "anim-float-gentle", pulse: "anim-pulse-glow", spin: "anim-spin-slow", pop: "anim-pop-beat" }[variant];
  const px = size === "sm" ? 20 : size === "md" ? 28 : 42;
  return (
    <span className={`anim-sticker size-${size} ${anim} season-ink`} aria-hidden="true">
      <SeasonIcon season={season} size={px} />
    </span>
  );
}

interface P { left: string; size: number; duration: string; delay: string; color: string }
const PETALS: P[] = [
  { left: "5%", size: 9, duration: "8s", delay: "0s", color: "#f9a8d4" },
  { left: "15%", size: 11, duration: "9.5s", delay: "1.2s", color: "#fbcfe8" },
  { left: "27%", size: 8, duration: "7.4s", delay: "2.4s", color: "#f472b6" },
  { left: "39%", size: 12, duration: "9s", delay: "0.7s", color: "#fbcfe8" },
  { left: "52%", size: 9, duration: "8.2s", delay: "3s", color: "#f9a8d4" },
  { left: "64%", size: 11, duration: "9.8s", delay: "1.8s", color: "#bbf7d0" },
  { left: "76%", size: 8, duration: "7.2s", delay: "0.3s", color: "#f472b6" },
  { left: "88%", size: 10, duration: "8.6s", delay: "2.1s", color: "#fbcfe8" },
];
const LEAVES: P[] = [
  { left: "6%", size: 12, duration: "8.5s", delay: "0s", color: "#f97316" },
  { left: "17%", size: 14, duration: "10s", delay: "1.3s", color: "#eab308" },
  { left: "29%", size: 11, duration: "7.8s", delay: "2.5s", color: "#b45309" },
  { left: "42%", size: 15, duration: "9.2s", delay: "0.6s", color: "#ea580c" },
  { left: "55%", size: 12, duration: "8.1s", delay: "3.2s", color: "#f59e0b" },
  { left: "67%", size: 14, duration: "10.2s", delay: "1.7s", color: "#c2410c" },
  { left: "79%", size: 11, duration: "7.5s", delay: "0.4s", color: "#eab308" },
  { left: "90%", size: 13, duration: "9s", delay: "2.3s", color: "#f97316" },
];
const GLOWS: P[] = [
  { left: "10%", size: 8, duration: "9s", delay: "0s", color: "#fde68a" },
  { left: "24%", size: 6, duration: "8s", delay: "1.5s", color: "#a5f3fc" },
  { left: "38%", size: 9, duration: "10s", delay: "2.8s", color: "#fde68a" },
  { left: "52%", size: 6, duration: "7.6s", delay: "0.9s", color: "#fed7aa" },
  { left: "66%", size: 8, duration: "9.4s", delay: "2s", color: "#a5f3fc" },
  { left: "80%", size: 7, duration: "8.4s", delay: "0.4s", color: "#fde68a" },
];

function Particles({ items, kind }: { items: P[]; kind: "petal" | "leaf" | "glow" }) {
  return (
    <div className="snow-layer">
      {items.map((p, i) => (
        <span
          key={i}
          className={`particle ${kind}`}
          style={{ left: p.left, "--s": `${p.size}px`, "--p-color": p.color, animationDuration: p.duration, animationDelay: p.delay } as React.CSSProperties}
        />
      ))}
    </div>
  );
}

/** Winter dekori App.tsx dagi WinterTopDecor da qoladi; bu yerda faqat boshqa fasllar. */
export function SeasonDecor({ season }: { season: Exclude<Season, "winter" | "none"> }) {
  return (
    <div className="winter-decor" aria-hidden="true">
      {season === "summer" ? <div className="sun" /> : null}
      <Particles items={season === "spring" ? PETALS : season === "autumn" ? LEAVES : GLOWS} kind={season === "spring" ? "petal" : season === "autumn" ? "leaf" : "glow"} />
    </div>
  );
}
