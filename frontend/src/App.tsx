import { Suspense, lazy, useCallback, useEffect, useState } from "react";
import {
  api,
  ApiError,
  login,
  type AnswerResult,
  type BoardRow,
  type DuelAnswerResult,
  type DuelView,
  type Lang,
  type Me,
  type PublicConfig,
  logout,
  type Question,
  type Result,
  type SessionView,
  type Subject,
} from "./api";
import { DictionarySection } from "./DictionarySection";
import { subjectName, t, type AppLang, type Key } from "./i18n";
import { AdSlot } from "./AdSlot";
import { ConfigContext, useConfig } from "./AppConfig";
import { InstallCard } from "./Install";
import { LoginGate } from "./LoginGate";
import { PremiumScreen } from "./Premium";
import { u } from "./ui";

const Admin = lazy(() => import("./admin/Admin"));

type Screen =
  | "boot"
  | "login"
  | "premium"
  | "lang_gate"
  | "onboarding"
  | "home"
  | "setup"
  | "quiz"
  | "result"
  | "board"
  | "profile"
  | "dictionary"
  | "duel_lobby"
  | "duel_play"
  | "duel_result";

const LANG_STORAGE_KEY = "aqllar_lang";
const LANG_CHOSEN_KEY = "aqllar_lang_chosen";
const MASCOT_SRC = "/brain-bulb-mascot.png";

const ALL_LANGS: Array<{ code: AppLang; label: string; flag: string }> = [
  { code: "uz", label: "O'zbekcha", flag: "🇺🇿" },
  { code: "ru", label: "Русский", flag: "🇷🇺" },
  { code: "en", label: "English", flag: "🇬🇧" },
  { code: "ko", label: "한국어", flag: "🇰🇷" },
];

const AVATARS: Record<string, string> = {
  owl: "🦉",
  fox: "🦊",
  rocket: "🚀",
  star: "⭐",
  book: "📘",
  bolt: "⚡",
};

interface SubjectTheme {
  key: string;
  glow: string;
  glowSoft: string;
  badgeBg: string;
  sticker: string;
  animClass: string;
}

const SUBJECT_THEMES: Record<string, SubjectTheme> = {
  math: {
    key: "math",
    glow: "#3b82f6",
    glowSoft: "rgba(59, 130, 246, 0.28)",
    badgeBg: "rgba(59, 130, 246, 0.14)",
    sticker: "🧮",
    animClass: "anim-pulse-glow",
  },
  physics: {
    key: "physics",
    glow: "#8b5cf6",
    glowSoft: "rgba(139, 92, 246, 0.30)",
    badgeBg: "rgba(139, 92, 246, 0.14)",
    sticker: "⚛️",
    animClass: "anim-spin-slow",
  },
  globe: {
    key: "geography",
    glow: "#10b981",
    glowSoft: "rgba(16, 185, 129, 0.28)",
    badgeBg: "rgba(16, 185, 129, 0.14)",
    sticker: "🌍",
    animClass: "anim-float-gentle",
  },
  geography: {
    key: "geography",
    glow: "#10b981",
    glowSoft: "rgba(16, 185, 129, 0.28)",
    badgeBg: "rgba(16, 185, 129, 0.14)",
    sticker: "🧭",
    animClass: "anim-float-gentle",
  },
  history: {
    key: "history",
    glow: "#f59e0b",
    glowSoft: "rgba(245, 158, 11, 0.30)",
    badgeBg: "rgba(245, 158, 11, 0.14)",
    sticker: "🏛️",
    animClass: "anim-bob-soft",
  },
  chemistry: {
    key: "chemistry",
    glow: "#06b6d4",
    glowSoft: "rgba(6, 182, 212, 0.30)",
    badgeBg: "rgba(6, 182, 212, 0.14)",
    sticker: "🧪",
    animClass: "anim-tilt-fizz",
  },
  english: {
    key: "english",
    glow: "#6366f1",
    glowSoft: "rgba(99, 102, 241, 0.28)",
    badgeBg: "rgba(99, 102, 241, 0.14)",
    sticker: "🅰️",
    animClass: "anim-pop-beat",
  },
  russian: {
    key: "russian",
    glow: "#f43f5e",
    glowSoft: "rgba(244, 63, 94, 0.28)",
    badgeBg: "rgba(244, 63, 94, 0.14)",
    sticker: "✍️",
    animClass: "anim-bob-soft",
  },
};

function getSubjectTheme(s: Subject): SubjectTheme {
  const byCode = SUBJECT_THEMES[s.code.toLowerCase()];
  if (byCode) return byCode;
  const byIcon = SUBJECT_THEMES[s.icon.toLowerCase()];
  if (byIcon) return byIcon;
  return {
    key: "default",
    glow: "#38bdf8",
    glowSoft: "rgba(56, 189, 248, 0.25)",
    badgeBg: "rgba(56, 189, 248, 0.14)",
    sticker: s.icon || "✨",
    animClass: "anim-float-gentle",
  };
}

const GARLAND_BULBS = [
  { color: "#ff595e", delay: "0s" },
  { color: "#ffca3a", delay: "0.25s" },
  { color: "#8ac926", delay: "0.5s" },
  { color: "#1982c4", delay: "0.75s" },
  { color: "#ff924c", delay: "1s" },
  { color: "#c77dff", delay: "1.25s" },
  { color: "#4cc9f0", delay: "1.5s" },
  { color: "#ff595e", delay: "1.75s" },
  { color: "#ffca3a", delay: "2s" },
  { color: "#8ac926", delay: "2.25s" },
];

const SNOWFLAKES = [
  { left: "6%", size: "12px", duration: "7.5s", delay: "0s", kind: "❄️" },
  { left: "16%", size: "15px", duration: "9s", delay: "1.4s", kind: "⚪" },
  { left: "28%", size: "11px", duration: "6.8s", delay: "2.6s", kind: "❄️" },
  { left: "41%", size: "16px", duration: "8.6s", delay: "0.8s", kind: "❄️" },
  { left: "54%", size: "12px", duration: "7.2s", delay: "3.1s", kind: "⚪" },
  { left: "67%", size: "15px", duration: "9.4s", delay: "1.9s", kind: "❄️" },
  { left: "79%", size: "11px", duration: "6.6s", delay: "0.4s", kind: "❄️" },
  { left: "90%", size: "14px", duration: "8.2s", delay: "2.2s", kind: "⚪" },
];

function trByLang(lang: AppLang, map: Record<AppLang, string>): string {
  return map[lang] ?? map.uz;
}

function errText(lang: AppLang, e: unknown): string {
  if (e instanceof ApiError) {
    if (e.status === 0) return t(lang, "offline");
    if (e.code === "no_questions") return t(lang, "noQuestions");
    if (e.code === "not_in_telegram") return t(lang, "openInTelegram");
    if (e.code === "session_expired") return t(lang, "sessionExpired");
    if (e.code === "duel_not_found") {
      return trByLang(lang, {
        uz: "Duel kodi topilmadi",
        ru: "Дуэль с таким кодом не найдена",
        en: "Duel code not found",
        ko: "듀얼 코드를 찾을 수 없습니다",
      });
    }
    if (e.code === "duel_full") {
      return trByLang(lang, {
        uz: "Bu duelda raqib allaqachon bor",
        ru: "В этой дуэли уже есть соперник",
        en: "This duel already has an opponent",
        ko: "이미 상대가 참가한 듀얼입니다",
      });
    }
  }
  return t(lang, "error");
}

function WinterTopDecor() {
  return (
    <div className="winter-decor" aria-hidden="true">
      <div className="garland-wire" />
      <div className="garland-row">
        {GARLAND_BULBS.map((b, idx) => (
          <span
            key={idx}
            className="garland-bulb"
            style={
              {
                "--bulb-color": b.color,
                animationDelay: b.delay,
              } as React.CSSProperties
            }
          />
        ))}
      </div>
      <div className="snow-layer">
        {SNOWFLAKES.map((s, idx) => (
          <span
            key={idx}
            className="snowflake"
            style={
              {
                left: s.left,
                fontSize: s.size,
                animationDuration: s.duration,
                animationDelay: s.delay,
              } as React.CSSProperties
            }
          >
            {s.kind}
          </span>
        ))}
      </div>
    </div>
  );
}

function AnimatedSticker({
  glyph,
  variant = "float",
  size = "md",
}: {
  glyph: string;
  variant?: "float" | "pulse" | "spin" | "pop" | "bob";
  size?: "sm" | "md" | "lg";
}) {
  const animMap = {
    float: "anim-float-gentle",
    pulse: "anim-pulse-glow",
    spin: "anim-spin-slow",
    pop: "anim-pop-beat",
    bob: "anim-bob-soft",
  };
  return (
    <span className={`anim-sticker size-${size} ${animMap[variant]}`} aria-hidden="true">
      {glyph}
    </span>
  );
}

function FirstLaunchLanguageGate({
  currentLang,
  onConfirm,
}: {
  currentLang: AppLang;
  onConfirm: (selected: AppLang) => Promise<void> | void;
}) {
  const [selected, setSelected] = useState<AppLang>(currentLang);
  const [saving, setSaving] = useState(false);

  const handleContinue = async () => {
    if (saving) return;
    setSaving(true);
    try {
      await onConfirm(selected);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="stack lang-gate">
      <div className="card center-text winter-glow">
        <img
          src={MASCOT_SRC}
          alt="Quiz Battle Game!"
          style={{ width: 136, height: 136, objectFit: "contain", margin: "0 auto 8px" }}
          onError={(e) => {
            (e.currentTarget as HTMLImageElement).style.display = "none";
          }}
        />
        <h2>Quiz Battle Game!</h2>
        <p className="muted">
          {trByLang(selected, {
            uz: "Bilimingizni sinang va do'stlar bilan bellashing!",
            ru: "Проверяй знания и сражайся с друзьями!",
            en: "Test your knowledge and battle with friends!",
            ko: "지식을 겨루고 친구들과 배틀해 보세요! 스피드 보너스 도전!",
          })}
        </p>
      </div>

      <div className="card stack">
        <b>🌐 {t(selected, "pickLang")}</b>
        {ALL_LANGS.map((item) => {
          const active = item.code === selected;
          return (
            <button
              key={item.code}
              type="button"
              className={"opt" + (active ? " on" : "")}
              onClick={() => setSelected(item.code)}
            >
              <span>
                {item.flag} <b>{item.label}</b>
              </span>
              <span>›</span>
            </button>
          );
        })}

        <button
          type="button"
          className="btn winter-btn"
          disabled={saving}
          onClick={() => void handleContinue()}
        >
          {t(selected, "go")} ›
        </button>
      </div>
    </div>
  );
}

export default function App() {
  const [cfg, setCfg] = useState<PublicConfig | null>(null);
  return (
    <ConfigContext.Provider value={cfg}>
      <AppCore onConfig={setCfg} />
    </ConfigContext.Provider>
  );
}

function AppCore({ onConfig }: { onConfig: (c: PublicConfig) => void }) {
  const cfg = useConfig();
  const [adminMode, setAdminMode] = useState(window.location.hash.startsWith("#/admin"));
  const savedLang = (localStorage.getItem(LANG_STORAGE_KEY) as AppLang | null) || "uz";

  const [me, setMe] = useState<Me | null>(null);
  const [screen, setScreen] = useState<Screen>("boot");
  const [lang, setLang] = useState<AppLang>(savedLang);
  const [error, setError] = useState<string | null>(null);
  const [subject, setSubject] = useState<Subject | null>(null);
  const [session, setSession] = useState<SessionView | null>(null);
  const [result, setResult] = useState<Result | null>(null);
  const [activeDuel, setActiveDuel] = useState<DuelView | null>(null);

  const tr = (k: Key) => t(lang, k);

  const boot = useCallback(async () => {
    setError(null);
    setScreen("boot");
    try {
      const tg = (window as any).Telegram?.WebApp;
      tg?.ready?.();
      tg?.expand?.();

      const chosenNow = localStorage.getItem(LANG_CHOSEN_KEY) === "1";
      const localLang = (localStorage.getItem(LANG_STORAGE_KEY) as AppLang | null) || "uz";

      const user = await login();
      const fresh = await api.me().catch(() => user);
      setMe(fresh);
      api.config().then(onConfig).catch(() => undefined);

      if (!chosenNow) {
        setLang(localLang || (fresh.language as AppLang) || "uz");
        setScreen("lang_gate");
        return;
      }

      const effectiveLang =
        (localStorage.getItem(LANG_STORAGE_KEY) as AppLang | null) ||
        (fresh.language as AppLang) ||
        "uz";
      setLang(effectiveLang);

      const hasRealName = Boolean(fresh.display_name && fresh.display_name.trim().length >= 2);
      setScreen(fresh.onboarded && hasRealName ? "home" : "onboarding");
    } catch (e) {
      if (e instanceof ApiError && e.code === "not_in_telegram") {
        setScreen("login");
        return;
      }
      setError(errText(lang, e));
    }
  }, [lang]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    void boot();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const refreshMe = async () => {
    try {
      setMe(await api.me());
    } catch {
      /* оставляем прежние данные */
    }
  };

  const handleFirstLanguageConfirm = async (selected: AppLang) => {
    localStorage.setItem(LANG_STORAGE_KEY, selected);
    localStorage.setItem(LANG_CHOSEN_KEY, "1");
    setLang(selected);

    if (me) {
      try {
        const updated = await api.settings({ language: selected as Lang });
        setMe(updated);
      } catch {
        /* если бэкенд ещё не обновил валидацию en/ko, локально язык всё равно сохранён */
      }
      const hasRealName = Boolean(me.display_name && me.display_name.trim().length >= 2);
      setScreen(me.onboarded && hasRealName ? "home" : "onboarding");
    } else {
      setScreen("onboarding");
    }
  };

  if (screen === "login") {
    return (
      <Shell>
        <LoginGate lang={lang} onDone={() => void boot()} />
      </Shell>
    );
  }

  if (adminMode && me?.role === "admin") {
    return (
      <Suspense fallback={<p className="muted">{t(lang, "loading")}</p>}>
        <Admin
          onExit={() => {
            window.location.hash = "";
            setAdminMode(false);
          }}
        />
      </Suspense>
    );
  }

  if (cfg?.settings.maintenance && me?.role !== "admin" && screen !== "boot") {
    return (
      <Shell>
        <Center>
          <h2>{u(lang, "maintenance")}</h2>
          <p className="muted">{cfg.settings.maintenance_text}</p>
        </Center>
      </Shell>
    );
  }

  if (error) {
    return (
      <Shell>
        <Center>
          <AnimatedSticker glyph="❄️" variant="float" size="lg" />
          <p>{error}</p>
          <button className="btn" onClick={boot}>
            {tr("retry")}
          </button>
        </Center>
      </Shell>
    );
  }

  if (screen === "lang_gate") {
    return (
      <Shell>
        <FirstLaunchLanguageGate currentLang={lang} onConfirm={handleFirstLanguageConfirm} />
      </Shell>
    );
  }

  if (screen === "boot" || !me) {
    return (
      <Shell>
        <Center>
          <AnimatedSticker glyph="🎄" variant="pulse" size="lg" />
          <div className="spinner" />
          <p>{tr("loading")}</p>
        </Center>
      </Shell>
    );
  }

  const nav = (
    <nav className="nav">
      <button
        className={screen === "home" ? "on" : ""}
        onClick={() => {
          void refreshMe();
          setScreen("home");
        }}
      >
        <AnimatedSticker glyph="🏠" variant={screen === "home" ? "pop" : "bob"} size="sm" />
        <span>{tr("home")}</span>
      </button>
      <button
        className={screen === "dictionary" ? "on" : ""}
        onClick={() => setScreen("dictionary")}
      >
        <AnimatedSticker glyph="📖" variant={screen === "dictionary" ? "pop" : "bob"} size="sm" />
        <span>
          {trByLang(lang, {
            uz: "Lug'at",
            ru: "Словарь",
            en: "Dictionary",
            ko: "사전",
          })}
        </span>
      </button>
      <button className={screen === "board" ? "on" : ""} onClick={() => setScreen("board")}>
        <AnimatedSticker glyph="🏆" variant={screen === "board" ? "pop" : "bob"} size="sm" />
        <span>{tr("rating")}</span>
      </button>
      <button className={screen === "profile" ? "on" : ""} onClick={() => setScreen("profile")}>
        <AnimatedSticker glyph="👤" variant={screen === "profile" ? "pop" : "bob"} size="sm" />
        <span>{tr("profile")}</span>
      </button>
    </nav>
  );

  switch (screen) {
    case "onboarding":
      return (
        <Shell>
          <Onboarding
            me={me}
            lang={lang}
            onDone={async (fullName, grade, avatar) => {
              try {
                const updated = await api.settings({
                  language: lang as Lang,
                  grade,
                  avatar,
                  display_name: fullName,
                } as Parameters<typeof api.settings>[0]);
                setMe({ ...updated, display_name: updated.display_name || fullName });
                setScreen("home");
              } catch (e) {
                setError(errText(lang, e));
              }
            }}
          />
        </Shell>
      );
    case "setup":
      return (
        <Shell>
          <Setup
            lang={lang}
            subject={subject!}
            onBack={() => setScreen("home")}
            onStart={async (difficulty, count) => {
              try {
                setSession(await api.startSession(subject!.code, difficulty, count));
                setScreen("quiz");
              } catch (e) {
                if (e instanceof ApiError && e.code === "free_limit") {
                  setScreen("premium");
                  return;
                }
                throw e;
              }
            }}
          />
        </Shell>
      );
    case "quiz":
      return (
        <Shell>
          <Quiz
            lang={lang}
            initial={session!}
            onFinished={(r) => {
              setResult(r);
              void refreshMe();
              setScreen("result");
            }}
          />
        </Shell>
      );
    case "result":
      return (
        <Shell>
          <ResultScreen
            lang={lang}
            r={result!}
            onAgain={() => setScreen("setup")}
            onSubjects={() => setScreen("home")}
          />
        </Shell>
      );
    case "dictionary":
      return (
        <Shell nav={nav}>
          <div className="stack">
            <button type="button" className="link" onClick={() => setScreen("home")}>
              ← {t(lang, "back")}
            </button>
            <DictionarySection initialLang={lang} />
          </div>
        </Shell>
      );
    case "duel_lobby":
      return (
        <Shell nav={nav}>
          <DuelLobby
            me={me}
            lang={lang}
            onBack={() => setScreen("home")}
            onEnterDuel={(duel) => {
              setActiveDuel(duel);
              setScreen(duel.status === "finished" ? "duel_result" : "duel_play");
            }}
          />
        </Shell>
      );
    case "duel_play":
      return (
        <Shell>
          <DuelPlay
            me={me}
            lang={lang}
            initialDuel={activeDuel!}
            onFinished={(finishedDuel) => {
              setActiveDuel(finishedDuel);
              void refreshMe();
              setScreen("duel_result");
            }}
            onExit={() => setScreen("home")}
          />
        </Shell>
      );
    case "duel_result":
      return (
        <Shell nav={nav}>
          <DuelResultScreen
            me={me}
            lang={lang}
            duel={activeDuel!}
            onRematch={() => setScreen("duel_lobby")}
            onHome={() => {
              void refreshMe();
              setScreen("home");
            }}
          />
        </Shell>
      );
    case "premium":
      return (
        <Shell nav={nav}>
          <PremiumScreen me={me} lang={lang} onBack={() => setScreen("home")} onRefresh={refreshMe} />
        </Shell>
      );
    case "board":
      return (
        <Shell nav={nav}>
          <Board lang={lang} meId={me.public_id} />
        </Shell>
      );
    case "profile":
      return (
        <Shell nav={nav}>
          <Profile
            me={me}
            lang={lang}
            onOpenPremium={() => setScreen("premium")}
            onOpenAdmin={() => {
              window.location.hash = "#/admin";
              setAdminMode(true);
            }}
            onLogout={() => {
              logout();
              setMe(null);
              setScreen("login");
            }}
            onChange={async (p) => {
              if (p.language) {
                localStorage.setItem(LANG_STORAGE_KEY, p.language);
                localStorage.setItem(LANG_CHOSEN_KEY, "1");
                setLang(p.language as AppLang);
              }
              try {
                const m = await api.settings(p);
                setMe(m);
                if (m.language) setLang(m.language as AppLang);
              } catch {
                if (p.language) {
                  setMe((prev) => (prev ? { ...prev, language: p.language! } : prev));
                }
              }
            }}
          />
        </Shell>
      );
    default:
      return (
        <Shell nav={nav}>
          <Home
            me={me}
            lang={lang}
            onPick={(s) => {
              setSubject(s);
              setScreen("setup");
            }}
            onOpenDuel={() => setScreen("duel_lobby")}
            onOpenDictionary={() => setScreen("dictionary")}
            onOpenPremium={() => setScreen("premium")}
          />
        </Shell>
      );
  }
}

function Shell({ children, nav }: { children: React.ReactNode; nav?: React.ReactNode }) {
  return (
    <div className="app winter-theme">
      <WinterTopDecor />
      <main className="main">{children}</main>
      {nav}
    </div>
  );
}

function Center({ children }: { children: React.ReactNode }) {
  return <div className="center">{children}</div>;
}

function Onboarding({
  me,
  lang,
  onDone,
}: {
  me: Me;
  lang: AppLang;
  onDone: (fullName: string, grade: number, avatar: string) => void;
}) {
  const initialName = me.display_name && !me.display_name.startsWith("@") ? me.display_name : "";
  const [fullName, setFullName] = useState(initialName);
  const [grade, setGrade] = useState<number | null>(me.grade ?? null);
  const [avatar, setAvatar] = useState(me.avatar || "owl");

  const trimmedName = fullName.trim();
  const isValid = trimmedName.length >= 2 && grade !== null;

  return (
    <div className="stack onboarding-card">
      <div className="hero-banner winter-glow">
        <AnimatedSticker glyph="🎄" variant="pop" size="lg" />
        <div>
          <span className="winter-pill">
            ❄️{" "}
            {trByLang(lang, {
              uz: "Qishki Aqllar Jangi",
              ru: "Зимний турнир",
              en: "Winter Quiz Battle",
              ko: "윈터 퀴즈 배틀",
            })}
          </span>
          <h1>Aqllar Jangi</h1>
          <p className="muted">
            {trByLang(lang, {
              uz: "Reytingda ismingiz koʻrinishi uchun ma'lumotlarni toʻldiring",
              ru: "Укажите реальное имя и класс, чтобы в рейтинге был порядок",
              en: "Enter your real name and grade for the leaderboard",
              ko: "랭킹에 표시될 이름과 학년을 입력해 주세요",
            })}
          </p>
        </div>
      </div>

      <h3>
        {trByLang(lang, {
          uz: "Ism va familiyangiz (majburiy)",
          ru: "Ваше реальное имя (обязательно)",
          en: "Your real name (required)",
          ko: "실명 입력 (필수)",
        })}
      </h3>
      <input
        className="input"
        type="text"
        maxLength={60}
        placeholder={trByLang(lang, {
          uz: "Masalan: Azizbek Karimov",
          ru: "Например: Азизбек Каримов",
          en: "Example: Azizbek Karimov",
          ko: "예시: 김민준",
        })}
        value={fullName}
        onChange={(e) => setFullName(e.target.value)}
      />

      <h3>{t(lang, "pickGrade")}</h3>
      <div className="grid4">
        {[5, 6, 7, 8, 9, 10, 11].map((g) => (
          <button
            key={g}
            type="button"
            className={"chip" + (grade === g ? " on" : "")}
            onClick={() => setGrade(g)}
          >
            {g}
          </button>
        ))}
      </div>

      <h3>{t(lang, "pickAvatar")}</h3>
      <div className="grid4">
        {Object.entries(AVATARS).map(([k, e]) => (
          <button
            key={k}
            type="button"
            className={"chip big" + (avatar === k ? " on" : "")}
            onClick={() => setAvatar(k)}
          >
            <AnimatedSticker glyph={e} variant={avatar === k ? "pop" : "bob"} size="sm" />
          </button>
        ))}
      </div>

      <button
        className="btn winter-btn"
        disabled={!isValid}
        onClick={() => grade && onDone(trimmedName, grade, avatar)}
      >
        {t(lang, "go")} ✨
      </button>
    </div>
  );
}

function Home({
  me,
  lang,
  onPick,
  onOpenDuel,
  onOpenDictionary,
  onOpenPremium,
}: {
  me: Me;
  lang: AppLang;
  onPick: (s: Subject) => void;
  onOpenDuel: () => void;
  onOpenDictionary: () => void;
  onOpenPremium: () => void;
}) {
  const cfg = useConfig();
  const [subjects, setSubjects] = useState<Subject[] | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    api
      .subjects(me.grade!)
      .then(setSubjects)
      .catch((e) => setErr(errText(lang, e)));
  }, [me.grade, lang]);

  const span = Math.max(me.level_xp_next - me.level_xp_start, 1);
  const pct = Math.min(100, Math.round(((me.xp - me.level_xp_start) / span) * 100));
  const first = subjects?.find((s) => s.question_count > 0);

  return (
    <div className="stack">
      <div className="card profile-hero winter-glow">
        <div className="row between">
          <div className="row gap-sm">
            <AnimatedSticker glyph={AVATARS[me.avatar] ?? "🦉"} variant="float" size="md" />
            <div>
              <b>
                {t(lang, "hello")}, {me.display_name}!
              </b>
              <div className="winter-tag">
                ❄️{" "}
                {trByLang(lang, {
                  uz: "Qishki mavsum",
                  ru: "Зимний сезон",
                  en: "Winter season",
                  ko: "윈터 시즌",
                })}
              </div>
            </div>
          </div>
          <span className="pill-badge">
            {me.grade} {t(lang, "grade")}
          </span>
        </div>

        <div className="row between muted">
          <span>
            {t(lang, "level")} {me.level}
          </span>
          <span>{me.xp} XP</span>
        </div>
        <div className="bar">
          <div style={{ width: `${pct}%` }} />
        </div>
        <div className="row between muted">
          {me.streak_days > 0 ? (
            <span>
              <AnimatedSticker glyph="🔥" variant="pop" size="sm" /> {me.streak_days} {t(lang, "streak")}
            </span>
          ) : (
            <span />
          )}
          {me.rank ? (
            <span>
              {t(lang, "rankLabel")}: #{me.rank}
            </span>
          ) : null}
        </div>
      </div>

      <InstallCard lang={lang} />

      {cfg?.settings.premium_enabled && !me.is_premium ? (
        <button type="button" className="btn ghost" onClick={onOpenPremium}>
          {u(lang, "premium")}: {u(lang, "premiumHero")}
        </button>
      ) : null}

      <button className="btn winter-btn" disabled={!first} onClick={() => first && onPick(first)}>
        <AnimatedSticker glyph="❄️" variant="spin" size="sm" />
        <span>{t(lang, "start")}</span>
      </button>

      <button className="btn ghost" onClick={onOpenDuel}>
        <AnimatedSticker glyph="⚔️" variant="pop" size="sm" />
        <span>
          {t(lang, "duel")} (
          {trByLang(lang, {
            uz: "Kod yoki tezkor qidiruv",
            ru: "Код или быстрый поиск",
            en: "Code or quick match",
            ko: "코드 또는 빠른 매칭",
          })}
          )
        </span>
      </button>

      <button type="button" className="btn ghost" onClick={onOpenDictionary}>
        <AnimatedSticker glyph="📖" variant="bob" size="sm" />
        <span>
          {trByLang(lang, {
            uz: "Lug'atlar (UZ · RU · EN · KO)",
            ru: "Словари языков (UZ · RU · EN · KO)",
            en: "Language Dictionaries (UZ · RU · EN · KO)",
            ko: "언어별 사전 (UZ · RU · EN · KO)",
          })}
        </span>
      </button>

      {cfg?.announcements.slice(0, 1).map((a) => (
        <div key={a.id} className="card">
          <b>{lang === "ru" ? a.title_ru || a.title_uz : a.title_uz}</b>
          <div className="muted">{lang === "ru" ? a.body_ru || a.body_uz : a.body_uz}</div>
        </div>
      ))}

      <h3>{t(lang, "subjects")}</h3>
      {err && <p className="err">{err}</p>}
      {!subjects && !err && <p className="muted">{t(lang, "loading")}</p>}

      <div className="grid2">
        {subjects?.map((s) => {
          const theme = getSubjectTheme(s);
          const disabled = s.question_count === 0;
          return (
            <button
              key={s.code}
              type="button"
              className={`card subject subject-glow subject-${theme.key}`}
              style={
                {
                  "--glow-color": theme.glow,
                  "--glow-soft": theme.glowSoft,
                  "--badge-bg": theme.badgeBg,
                } as React.CSSProperties
              }
              disabled={disabled}
              onClick={() => onPick(s)}
            >
              <span className={`subject-icon-wrap ${theme.animClass}`} aria-hidden="true">
                {theme.sticker}
              </span>
              <b>{subjectName(lang, s)}</b>
              <span className="muted">
                {s.question_count > 0
                  ? `${s.question_count} ${t(lang, "questionsAvail")}`
                  : t(lang, "noQuestions")}
              </span>
            </button>
          );
        })}
      </div>
      <AdSlot placement="home_banner" lang={lang} />
    </div>
  );
}

function Setup({
  lang,
  subject,
  onBack,
  onStart,
}: {
  lang: AppLang;
  subject: Subject;
  onBack: () => void;
  onStart: (difficulty: string, count: number) => Promise<void>;
}) {
  const [difficulty, setDifficulty] = useState<string>("any");
  const [count, setCount] = useState<number>(5);
  const [busy, setBusy] = useState(false);

  const diffs = [
    { key: "any", label: t(lang, "any") },
    { key: "easy", label: t(lang, "easy") },
    { key: "medium", label: t(lang, "medium") },
    { key: "hard", label: t(lang, "hard") },
  ];

  return (
    <div className="stack">
      <button className="link" onClick={onBack}>
        ← {t(lang, "back")}
      </button>
      <h2>{subjectName(lang, subject)}</h2>

      <h3>{t(lang, "difficulty")}</h3>
      <div className="grid2">
        {diffs.map((d) => (
          <button
            key={d.key}
            type="button"
            className={"chip" + (difficulty === d.key ? " on" : "")}
            onClick={() => setDifficulty(d.key)}
          >
            {d.label}
          </button>
        ))}
      </div>

      <h3>{t(lang, "questions")}</h3>
      <div className="row">
        {[5, 10].map((n) => (
          <button
            key={n}
            type="button"
            className={"chip" + (count === n ? " on" : "")}
            onClick={() => setCount(n)}
          >
            {n}
          </button>
        ))}
      </div>

      <button
        className="btn winter-btn"
        disabled={busy}
        onClick={async () => {
          setBusy(true);
          try {
            await onStart(difficulty, count);
          } finally {
            setBusy(false);
          }
        }}
      >
        {t(lang, "begin")}
      </button>
    </div>
  );
}

function Quiz({
  lang,
  initial,
  onFinished,
}: {
  lang: AppLang;
  initial: SessionView;
  onFinished: (r: Result) => void;
}) {
  const [sessionView, setSessionView] = useState<SessionView>(initial);
  const [picked, setPicked] = useState<number | null>(null);
  const [text, setText] = useState("");
  const [fb, setFb] = useState<AnswerResult | null>(null);
  const [busy, setBusy] = useState(false);

  const q: Question | null = sessionView.current_question;
  const canSubmit = q ? (q.type === "single" ? picked !== null : text.trim() !== "") : false;
  const currentStep = Math.min(sessionView.answered + (fb ? 0 : 1), Math.max(sessionView.total, 1));
  const progressPct =
    sessionView.total > 0
      ? Math.min(100, Math.round(((sessionView.answered) / sessionView.total) * 100))
      : 0;

  const handleCheck = async () => {
    if (!q || busy) return;
    setBusy(true);
    try {
      const res = await api.answer(
        sessionView.session_id,
        q.id,
        q.type === "single" ? picked! : text
      );
      setFb(res);
    } finally {
      setBusy(false);
    }
  };

  const handleNext = async () => {
    if (busy) return;
    setBusy(true);
    try {
      if (fb?.has_next) {
        const nextView = await api.session(sessionView.session_id);
        setSessionView(nextView);
        setFb(null);
        setPicked(null);
        setText("");
      } else {
        const res = await api.finish(sessionView.session_id);
        onFinished(res);
      }
    } finally {
      setBusy(false);
    }
  };

  if (!q) {
    return (
      <Center>
        <AnimatedSticker glyph="⏳" variant="pulse" size="lg" />
        <p className="muted">{t(lang, "loading")}</p>
        <button
          className="btn winter-btn"
          disabled={busy}
          onClick={async () => {
            setBusy(true);
            try {
              const res = await api.finish(sessionView.session_id);
              onFinished(res);
            } finally {
              setBusy(false);
            }
          }}
        >
          {t(lang, "finish")}
        </button>
      </Center>
    );
  }

  return (
    <div className="stack">
      <div className="row between muted">
        <span>
          {t(lang, "question")} {currentStep} {t(lang, "of")} {sessionView.total}
        </span>
      </div>
      <div className="bar">
        <div style={{ width: `${progressPct}%` }} />
      </div>

      <h2 className="statement">{q.statement}</h2>

      {q.type === "single" ? (
        <div className="stack">
          {(q.options ?? []).map((o, i) => {
            let cls = "opt";
            if (fb) {
              if (i === fb.correct_option) cls += " right";
              else if (i === picked) cls += " bad";
            } else if (i === picked) {
              cls += " on";
            }
            return (
              <button
                key={i}
                className={cls}
                disabled={!!fb || busy}
                onClick={() => setPicked(i)}
              >
                {o}
              </button>
            );
          })}
        </div>
      ) : (
        <input
          className="input"
          inputMode="decimal"
          placeholder={t(lang, "numberHint")}
          value={text}
          disabled={!!fb || busy}
          onChange={(e) => setText(e.target.value)}
        />
      )}

      {fb && (
        <div className={"card " + (fb.is_correct ? "ok" : "no")}>
          <b>{fb.is_correct ? t(lang, "correct") : t(lang, "wrong")}</b>
          {!fb.is_correct && (
            <div>
              {t(lang, "rightIs")}: <b>{fb.correct_answer}</b>
            </div>
          )}
          {fb.explanation && <div>{fb.explanation}</div>}
        </div>
      )}

      {!fb ? (
        <button className="btn winter-btn" disabled={!canSubmit || busy} onClick={handleCheck}>
          {t(lang, "check")}
        </button>
      ) : (
        <button className="btn winter-btn" disabled={busy} onClick={handleNext}>
          {fb.has_next ? t(lang, "next") : t(lang, "finish")}
        </button>
      )}
    </div>
  );
}

function DuelLobby({
  me,
  lang,
  onBack,
  onEnterDuel,
}: {
  me: Me;
  lang: AppLang;
  onBack: () => void;
  onEnterDuel: (duel: DuelView) => void;
}) {
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [selectedSubject, setSelectedSubject] = useState<string>("math");
  const [count, setCount] = useState<number>(5);
  const [joinCode, setJoinCode] = useState<string>("");
  const [waitingDuel, setWaitingDuel] = useState<DuelView | null>(null);
  const [copied, setCopied] = useState<boolean>(false);
  const [busy, setBusy] = useState<boolean>(false);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    if (!me.grade) return;
    api
      .subjects(me.grade)
      .then((list) => {
        setSubjects(list);
        const avail = list.find((s) => s.question_count > 0);
        if (avail) setSelectedSubject(avail.code);
      })
      .catch(() => {});
  }, [me.grade]);

  useEffect(() => {
    if (!waitingDuel || waitingDuel.status !== "waiting") return;
    const timer = window.setInterval(() => {
      api
        .getDuel(waitingDuel.duel_id)
        .then((d) => {
          setWaitingDuel(d);
          if (d.status === "active" && d.opponent) {
            onEnterDuel(d);
          }
        })
        .catch(() => {});
    }, 2000);
    return () => window.clearInterval(timer);
  }, [waitingDuel, onEnterDuel]);

  const handleCreateInvite = async () => {
    setBusy(true);
    setErr(null);
    setCopied(false);
    try {
      const created = await api.createDuel({
        subject: selectedSubject,
        grade: me.grade,
        count,
        language: lang as Lang,
      });
      setWaitingDuel(created);
    } catch (e) {
      setErr(errText(lang, e));
    } finally {
      setBusy(false);
    }
  };

  const handleMatchmaking = async () => {
    setBusy(true);
    setErr(null);
    try {
      const matched = await api.matchmakingDuel({
        subject: selectedSubject,
        grade: me.grade,
        count,
        language: lang as Lang,
      });
      if (matched.status === "active" && matched.opponent) {
        onEnterDuel(matched);
      } else {
        setWaitingDuel(matched);
      }
    } catch (e) {
      setErr(errText(lang, e));
    } finally {
      setBusy(false);
    }
  };

  const handleJoin = async () => {
    if (joinCode.trim().length < 4) return;
    setBusy(true);
    setErr(null);
    try {
      const joined = await api.joinDuel(joinCode);
      onEnterDuel(joined);
    } catch (e) {
      setErr(errText(lang, e));
    } finally {
      setBusy(false);
    }
  };

  const copyCode = async (code: string) => {
    try {
      await navigator.clipboard?.writeText(code);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    } catch {
      /* игнорируем при запрете буфера */
    }
  };

  return (
    <div className="stack">
      <button className="link" onClick={onBack}>
        ← {t(lang, "back")}
      </button>

      <div className="card winter-glow">
        <div className="row gap-sm">
          <AnimatedSticker glyph="⚔️" variant="pop" size="lg" />
          <div>
            <h2>{t(lang, "duel")}</h2>
            <p className="muted">
              {trByLang(lang, {
                uz: "Doʻstingizni kod bilan chaqiring yoki raqibni tez toping",
                ru: "Позовите друга по коду или найдите соперника быстро",
                en: "Invite a friend by code or find an opponent quickly",
                ko: "코드로 친구를 초대하거나 빠르게 상대를 찾아보세요",
              })}
            </p>
          </div>
        </div>
      </div>

      <h3>
        {trByLang(lang, {
          uz: "Kodni kiriting",
          ru: "Вступить по коду друга",
          en: "Join with invite code",
          ko: "초대 코드로 입장",
        })}
      </h3>
      <div className="row">
        <input
          className="input"
          type="text"
          maxLength={8}
          placeholder={trByLang(lang, {
            uz: "Masalan: A7K9P2",
            ru: "Например: A7K9P2",
            en: "Example: A7K9P2",
            ko: "예시: A7K9P2",
          })}
          value={joinCode}
          onChange={(e) => setJoinCode(e.target.value.toUpperCase())}
        />
        <button className="btn winter-btn" disabled={busy || joinCode.trim().length < 4} onClick={handleJoin}>
          {trByLang(lang, { uz: "Kirish", ru: "Войти", en: "Join", ko: "입장" })}
        </button>
      </div>

      <h3>{t(lang, "subjects")}</h3>
      <div className="grid2">
        {subjects.map((s) => {
          const disabled = s.question_count === 0;
          const active = selectedSubject === s.code;
          return (
            <button
              key={s.code}
              type="button"
              className={"chip" + (active ? " on" : "")}
              disabled={disabled}
              onClick={() => setSelectedSubject(s.code)}
            >
              {subjectName(lang, s)}
            </button>
          );
        })}
      </div>

      <h3>{t(lang, "questions")}</h3>
      <div className="row">
        {[5, 10].map((n) => (
          <button
            key={n}
            type="button"
            className={"chip" + (count === n ? " on" : "")}
            onClick={() => setCount(n)}
          >
            {n}
          </button>
        ))}
      </div>

      {err && <p className="err">{err}</p>}

      <div className="stack">
        <button className="btn winter-btn" disabled={busy} onClick={handleMatchmaking}>
          ⚡{" "}
          {trByLang(lang, {
            uz: "Raqibni tez topish",
            ru: "Быстрый поиск соперника",
            en: "Quick Match",
            ko: "빠른 상대 찾기",
          })}
        </button>
        <button className="btn ghost" disabled={busy} onClick={handleCreateInvite}>
          🎟️{" "}
          {trByLang(lang, {
            uz: "Kod bilan duel yaratish",
            ru: "Создать дуэль по коду",
            en: "Create Duel with Code",
            ko: "코드로 듀얼 만들기",
          })}
        </button>
      </div>

      {waitingDuel && waitingDuel.status === "waiting" && (
        <div className="card center-text winter-glow">
          <AnimatedSticker glyph="⏳" variant="pulse" size="md" />
          <div>
            <b>
              {trByLang(lang, {
                uz: "Duel kodi:",
                ru: "Код дуэли:",
                en: "Duel code:",
                ko: "듀얼 코드:",
              })}
            </b>{" "}
            <span className="pill-badge">{waitingDuel.code}</span>
          </div>
          <p className="muted">
            {trByLang(lang, {
              uz: "Raqib ulanishini kutyapmiz...",
              ru: "Ожидаем подключения второго игрока...",
              en: "Waiting for opponent to join...",
              ko: "상대방이 접속하기를 기다리는 중...",
            })}
          </p>
          <div className="row">
            <button className="btn ghost" type="button" onClick={() => void copyCode(waitingDuel.code)}>
              {copied
                ? trByLang(lang, {
                    uz: "Nusxalandi ✓",
                    ru: "Скопировано ✓",
                    en: "Copied ✓",
                    ko: "복사됨 ✓",
                  })
                : trByLang(lang, {
                    uz: "Kodni nusxalash",
                    ru: "Скопировать код",
                    en: "Copy code",
                    ko: "코드 복사",
                  })}
            </button>
            <button
              className="btn winter-btn"
              type="button"
              onClick={() => {
                void api.getDuel(waitingDuel.duel_id).then((d) => {
                  setWaitingDuel(d);
                  if (d.status === "active" && d.opponent) onEnterDuel(d);
                });
              }}
            >
              {trByLang(lang, {
                uz: "Tekshirish",
                ru: "Проверить",
                en: "Check",
                ko: "확인",
              })}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

function DuelPlay({
  me,
  lang,
  initialDuel,
  onFinished,
  onExit,
}: {
  me: Me;
  lang: AppLang;
  initialDuel: DuelView;
  onFinished: (duel: DuelView) => void;
  onExit: () => void;
}) {
  const [duel, setDuel] = useState<DuelView>(initialDuel);
  const [index, setIndex] = useState<number>(() => {
    const firstUnanswered = initialDuel.questions.findIndex((q) => !q.answered);
    return firstUnanswered >= 0 ? firstUnanswered : 0;
  });
  const [picked, setPicked] = useState<number | null>(null);
  const [text, setText] = useState<string>("");
  const [fb, setFb] = useState<DuelAnswerResult | null>(null);
  const [busy, setBusy] = useState<boolean>(false);
  const [err, setErr] = useState<string | null>(null);
  const [elapsedSec, setElapsedSec] = useState<number>(0);

  useEffect(() => {
    const timer = window.setInterval(() => {
      setElapsedSec((prev) => prev + 1);
    }, 1000);
    return () => window.clearInterval(timer);
  }, []);

  const q: Question | undefined = duel.questions[index];
  const fallbackOpponent = trByLang(lang, {
    uz: "Raqib",
    ru: "Соперник",
    en: "Opponent",
    ko: "상대방",
  });
  const opponentName =
    duel.creator?.public_id === me.public_id
      ? duel.opponent?.display_name || fallbackOpponent
      : duel.creator?.display_name || fallbackOpponent;

  const finishRound = async () => {
    setBusy(true);
    setErr(null);
    try {
      const updated = await api.finishDuel(duel.duel_id, elapsedSec);
      onFinished(updated);
    } catch (e) {
      setErr(errText(lang, e));
      setBusy(false);
    }
  };

  const handleAnswer = async () => {
    if (!q || busy) return;
    setBusy(true);
    setErr(null);
    try {
      const res = await api.answerDuel(duel.duel_id, q.id, q.type === "single" ? picked! : text);
      setFb(res);
      const refreshed = await api.getDuel(duel.duel_id).catch(() => duel);
      setDuel(refreshed);
    } catch (e) {
      setErr(errText(lang, e));
    } finally {
      setBusy(false);
    }
  };

  const handleNext = async () => {
    setFb(null);
    setPicked(null);
    setText("");
    if (index + 1 < duel.questions.length) {
      setIndex(index + 1);
    } else {
      await finishRound();
    }
  };

  if (!q) {
    return (
      <Center>
        <AnimatedSticker glyph="⚔️" variant="pulse" size="lg" />
        <p className="muted">
          {trByLang(lang, {
            uz: "Savollar tayyorlanmoqda...",
            ru: "Подготовка вопросов...",
            en: "Preparing questions...",
            ko: "문제를 준비하는 중...",
          })}
        </p>
        <button className="btn ghost" onClick={onExit}>
          {t(lang, "back")}
        </button>
      </Center>
    );
  }

  const canSubmit = q.type === "single" ? picked !== null : text.trim() !== "";

  return (
    <div className="stack">
      <div className="card row between">
        <span>
          ⚔️ <b>{me.display_name}</b> vs <b>{opponentName}</b>
        </span>
        <span className="pill-badge">⏱ {elapsedSec}s</span>
      </div>

      <div className="row between muted">
        <span>
          {t(lang, "question")} {index + 1} {t(lang, "of")} {duel.questions.length}
        </span>
        <span>
          {trByLang(lang, { uz: "Kod", ru: "Код", en: "Code", ko: "코드" })}: <b>{duel.code}</b>
        </span>
      </div>

      <div className="bar">
        <div style={{ width: `${((index + (fb ? 1 : 0)) / duel.questions.length) * 100}%` }} />
      </div>

      <h2 className="statement">{q.statement}</h2>

      {q.type === "single" ? (
        <div className="stack">
          {q.options!.map((o, i) => {
            let cls = "opt";
            if (fb) {
              if (i === fb.correct_option) cls += " right";
              else if (i === picked) cls += " bad";
            } else if (i === picked) {
              cls += " on";
            }
            return (
              <button
                key={i}
                className={cls}
                disabled={!!fb || busy}
                onClick={() => setPicked(i)}
              >
                {o}
              </button>
            );
          })}
        </div>
      ) : (
        <input
          className="input"
          inputMode="decimal"
          placeholder={t(lang, "numberHint")}
          value={text}
          disabled={!!fb || busy}
          onChange={(e) => setText(e.target.value)}
        />
      )}

      {err && <p className="err">{err}</p>}

      {fb && (
        <div className={"card " + (fb.is_correct ? "ok" : "no")}>
          <b>{fb.is_correct ? t(lang, "correct") : t(lang, "wrong")}</b>
          {!fb.is_correct && (
            <div>
              {t(lang, "rightIs")}: <b>{fb.correct_answer}</b>
            </div>
          )}
          {fb.explanation && <div>{fb.explanation}</div>}
        </div>
      )}

      {!fb ? (
        <button className="btn winter-btn" disabled={!canSubmit || busy} onClick={handleAnswer}>
          {t(lang, "check")}
        </button>
      ) : (
        <button className="btn winter-btn" disabled={busy} onClick={handleNext}>
          {index + 1 < duel.questions.length ? t(lang, "next") : t(lang, "finish")}
        </button>
      )}
    </div>
  );
}

function DuelResultScreen({
  me,
  lang,
  duel: initialDuel,
  onRematch,
  onHome,
}: {
  me: Me;
  lang: AppLang;
  duel: DuelView;
  onRematch: () => void;
  onHome: () => void;
}) {
  const [duel, setDuel] = useState<DuelView>(initialDuel);

  useEffect(() => {
    if (duel.status === "finished") return;
    const timer = window.setInterval(() => {
      api
        .getDuel(duel.duel_id)
        .then(setDuel)
        .catch(() => {});
    }, 2500);
    return () => window.clearInterval(timer);
  }, [duel.duel_id, duel.status]);

  const isCreator = duel.creator?.public_id === me.public_id;
  const myProg = isCreator ? duel.creator_progress : duel.opponent_progress;
  const oppProg = isCreator ? duel.opponent_progress : duel.creator_progress;
  const oppBrief = isCreator ? duel.opponent : duel.creator;

  const myUserId = myProg?.user_id;
  const won =
    duel.status === "finished" &&
    !duel.is_draw &&
    myUserId !== undefined &&
    duel.winner_id === myUserId;
  const lost =
    duel.status === "finished" &&
    !duel.is_draw &&
    duel.winner_id !== null &&
    myUserId !== undefined &&
    duel.winner_id !== myUserId;

  const headline =
    duel.status !== "finished"
      ? trByLang(lang, {
          uz: "Raqib natijasi kutilmoqda...",
          ru: "Ожидаем завершение соперника...",
          en: "Waiting for opponent to finish...",
          ko: "상대방의 결과를 기다리는 중...",
        })
      : duel.is_draw
        ? trByLang(lang, {
            uz: "Durang! 🤝",
            ru: "Ничья! 🤝",
            en: "Draw! 🤝",
            ko: "무승부! 🤝",
          })
        : won
          ? trByLang(lang, {
              uz: "Gʻalaba! 🏆",
              ru: "Победа! 🏆",
              en: "Victory! 🏆",
              ko: "승리! 🏆",
            })
          : lost
            ? trByLang(lang, {
                uz: "Bu safar raqib kuchliroq",
                ru: "Соперник оказался точнее",
                en: "Opponent took the win",
                ko: "이번 라운드는 상대가 앞섰어요",
              })
            : trByLang(lang, {
                uz: "Yakunlandi",
                ru: "Завершено",
                en: "Finished",
                ko: "완료됨",
              });

  return (
    <div className="stack">
      <div className="card center-text winter-glow">
        <AnimatedSticker
          glyph={won ? "🏆" : duel.is_draw ? "🤝" : "❄️"}
          variant="pop"
          size="lg"
        />
        <h2>{headline}</h2>
        {duel.status !== "finished" && (
          <p className="muted">
            {trByLang(lang, {
              uz: "Raqib tugatishi bilan XP hisoblanadi",
              ru: "XP начислится сразу после завершения соперника",
              en: "XP will be awarded once the opponent finishes",
              ko: "상대방이 완료하면 XP가 정산됩니다",
            })}
          </p>
        )}
      </div>

      <div className="card stack">
        <div className="row between">
          <b>
            {me.display_name} (
            {trByLang(lang, { uz: "Siz", ru: "Вы", en: "You", ko: "나" })})
          </b>
          <span>
            ✅ {myProg?.correct ?? 0}/{duel.num_questions} · ⏱ {myProg?.duration_seconds ?? 0}s
            {myProg?.xp_awarded ? ` · +${myProg.xp_awarded} XP` : ""}
          </span>
        </div>
        <div className="row between">
          <b>
            {oppBrief?.display_name ||
              trByLang(lang, {
                uz: "Raqib",
                ru: "Соперник",
                en: "Opponent",
                ko: "상대방",
              })}
          </b>
          <span>
            {oppProg?.finished
              ? `✅ ${oppProg.correct}/${duel.num_questions} · ⏱ ${oppProg.duration_seconds}s`
              : trByLang(lang, {
                  uz: "Oʻynamoqda...",
                  ru: "Ещё отвечает...",
                  en: "Still playing...",
                  ko: "진행 중...",
                })}
          </span>
        </div>
      </div>

      <button className="btn winter-btn" onClick={onRematch}>
        ⚔️{" "}
        {trByLang(lang, {
          uz: "Yangi duel",
          ru: "Новая дуэль",
          en: "New Duel",
          ko: "새 듀얼",
        })}
      </button>
      <button className="btn ghost" onClick={onHome}>
        {t(lang, "home")}
      </button>
    </div>
  );
}

function ResultScreen({
  lang,
  r,
  onAgain,
  onSubjects,
}: {
  lang: AppLang;
  r: Result;
  onAgain: () => void;
  onSubjects: () => void;
}) {
  const mm = Math.floor(r.duration_seconds / 60);
  const ss = r.duration_seconds % 60;
  return (
    <div className="stack">
      <div className="row gap-sm">
        <AnimatedSticker glyph={r.percent >= 70 ? "🏆" : "✨"} variant="pop" size="md" />
        <h2>{t(lang, "result")}</h2>
      </div>
      <div className="card center-text winter-glow">
        <div className="big">{r.percent}%</div>
        <div>
          ✅ {r.correct} &nbsp; ❌ {r.wrong}
        </div>
        <div className="muted">
          {t(lang, "xpEarned")}: +{r.xp_awarded} XP · {t(lang, "time")}: {mm}:
          {String(ss).padStart(2, "0")}
        </div>
      </div>
      {r.topics_to_review.length > 0 && (
        <div className="card">
          <b>{t(lang, "review")}</b>
          <div>{r.topics_to_review.join(", ")}</div>
        </div>
      )}
      {r.review.map((x, i) => (
        <div key={i} className="card no">
          <div>{x.statement}</div>
          <div className="muted">
            {t(lang, "yourAnswer")}: {x.answered ? x.your_answer : "—"}
          </div>
          <div>
            {t(lang, "rightIs")}: <b>{x.correct_answer}</b>
          </div>
          <div className="muted">{x.explanation}</div>
        </div>
      ))}
      <AdSlot placement="result_banner" lang={lang} />
      <button className="btn winter-btn" onClick={onAgain}>
        {t(lang, "again")}
      </button>
      <button className="btn ghost" onClick={onSubjects}>
        {t(lang, "otherSubject")} / {t(lang, "home")}
      </button>
    </div>
  );
}

function Board({ lang, meId }: { lang: AppLang; meId: string }) {
  const [rows, setRows] = useState<BoardRow[] | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    api
      .leaderboard()
      .then(setRows)
      .catch((e) => setErr(errText(lang, e)));
  }, [lang]);

  return (
    <div className="stack">
      <div className="row gap-sm">
        <AnimatedSticker glyph="🏆" variant="float" size="md" />
        <h2>{t(lang, "rating")}</h2>
      </div>
      {err && <p className="err">{err}</p>}
      {!rows && !err && <p className="muted">{t(lang, "loading")}</p>}
      {rows && rows.length === 0 && <p className="muted">{t(lang, "empty")}</p>}
      {rows?.map((r) => (
        <div
          key={r.public_id}
          className={"card row between" + (r.public_id === meId ? " me" : "")}
        >
          <span>
            #{r.rank} {AVATARS[r.avatar] ?? "🙂"} <b>{r.display_name}</b>
          </span>
          <b>{r.xp} XP</b>
        </div>
      ))}
    </div>
  );
}

function Profile({
  me,
  lang,
  onChange,
  onOpenPremium,
  onOpenAdmin,
  onLogout,
}: {
  me: Me;
  lang: AppLang;
  onChange: (p: Parameters<typeof api.settings>[0]) => Promise<void>;
  onOpenPremium: () => void;
  onOpenAdmin: () => void;
  onLogout: () => void;
}) {
  return (
    <div className="stack">
      <div className="row gap-sm">
        <AnimatedSticker glyph={AVATARS[me.avatar] ?? "🦉"} variant="float" size="lg" />
        <div>
          <h2>{me.display_name}</h2>
          <div className="muted">
            {t(lang, "level")} {me.level} · {me.xp} XP
          </div>
        </div>
      </div>

      <h3>{t(lang, "lang")}</h3>
      <div className="grid2">
        {ALL_LANGS.map((item) => (
          <button
            key={item.code}
            type="button"
            className={"chip" + (lang === item.code ? " on" : "")}
            onClick={() => void onChange({ language: item.code as Lang })}
          >
            {item.flag} {item.label}
          </button>
        ))}
      </div>

      <h3>{t(lang, "pickGrade")}</h3>
      <div className="grid4">
        {[5, 6, 7, 8, 9, 10, 11].map((g) => (
          <button
            key={g}
            className={"chip" + (me.grade === g ? " on" : "")}
            onClick={() => void onChange({ grade: g })}
          >
            {g}
          </button>
        ))}
      </div>

      <label className="row">
        <input
          type="checkbox"
          checked={me.hidden_from_leaderboard}
          onChange={(e) => void onChange({ hidden_from_leaderboard: e.target.checked })}
        />{" "}
        {t(lang, "hide")}
      </label>

      {me.is_premium ? <span className="badge-premium">{u(lang, "premiumActive")}</span> : null}
      <button className="btn ghost" onClick={onOpenPremium}>
        {u(lang, "premium")}
      </button>
      <InstallCard lang={lang} force />
      {me.role === "admin" ? (
        <button className="btn ghost" onClick={onOpenAdmin}>
          {u(lang, "admin")}
        </button>
      ) : null}
      <button className="btn ghost" onClick={onLogout}>
        {u(lang, "logout")}
      </button>
      <AdSlot placement="profile_banner" lang={lang} />
    </div>
  );
}